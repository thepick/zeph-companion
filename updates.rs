use super::*;
use std::cell::RefCell;
use std::os::windows::fs::OpenOptionsExt;
use std::process::Child;
use std::time::Instant;

const PUBLIC: &[u8] = include_bytes!("update-key.blob");
const VERSION: &str = env!("ZEPH_VERSION");
const ROOT: &str = "/thepick/zeph-companion/releases";
const SIGNATURE: usize = 384;
const LIMIT: usize = 32 * 1024 * 1024;
const STAGE: &str = "ZephUpdate.exe";
const RETRY: Duration = Duration::from_secs(3600);
const DAY: Duration = Duration::from_secs(86400);
const NETWORK: &str = "Couldn’t reach GitHub. Check your connection and try again.";
const INVALID: &str = "Update verification failed. Nothing was installed.";
const FAILED: &str = "Couldn’t start the update. Try again or install the latest release manually.";
type Check<T> = Result<T, &'static str>;

extern "C" {
    fn release_get(path: W, out: *mut u8, max: u32) -> u32;
    fn release_hash(data: *const u8, len: u32, result: *mut u8) -> i32;
    fn release_verify(
        key: *const u8,
        len: u32,
        body: *const u8,
        size: u32,
        sig: *const u8,
        n: u32,
    ) -> i32;
    fn update_status(text: W, checking: i32, available: i32);
    fn update_enabled() -> i32;
}

fn get(path: &str, cap: usize) -> Check<Vec<u8>> {
    let mut buf = vec![0; cap + 1];
    let n =
        unsafe { release_get(wide(path).as_ptr(), buf.as_mut_ptr(), buf.len() as u32) } as usize;
    if n == 0 || n > cap {
        return Err(NETWORK);
    }
    buf.truncate(n);
    Ok(buf)
}
fn digest(bytes: &[u8]) -> Check<String> {
    let mut hash = [0u8; 32];
    if bytes.is_empty()
        || bytes.len() > LIMIT
        || unsafe { release_hash(bytes.as_ptr(), bytes.len() as u32, hash.as_mut_ptr()) } == 0
    {
        return Err(INVALID);
    }
    Ok(hash.iter().map(|n| format!("{n:02X}")).collect())
}
pub fn valid(v: &str) -> bool {
    if v.len() != 15
        || !v.bytes().enumerate().all(|(i, c)| {
            if matches!(i, 4 | 7 | 10) {
                c == b'.'
            } else {
                c.is_ascii_digit()
            }
        })
    {
        return false;
    }
    let year = v[..4].parse::<u32>().unwrap();
    let leap = year % 4 == 0 && (year % 100 != 0 || year % 400 == 0);
    let days = match &v[5..7] {
        "01" | "03" | "05" | "07" | "08" | "10" | "12" => 31,
        "04" | "06" | "09" | "11" => 30,
        "02" => {
            if leap {
                29
            } else {
                28
            }
        }
        _ => return false,
    };
    (1..=days).contains(&v[8..10].parse::<u32>().unwrap()) && &v[11..13] < "24" && &v[13..] < "60"
}
struct Package {
    version: String,
    hash: String,
    bytes: Vec<u8>,
}
fn manifest(raw: &[u8]) -> Check<(&str, &str)> {
    if raw.len() <= SIGNATURE || raw.len() > 1024 {
        return Err(INVALID);
    }
    let (body, sig) = raw.split_at(raw.len() - SIGNATURE);
    if unsafe {
        release_verify(
            PUBLIC.as_ptr(),
            PUBLIC.len() as u32,
            body.as_ptr(),
            body.len() as u32,
            sig.as_ptr(),
            sig.len() as u32,
        )
    } == 0
    {
        return Err(INVALID);
    }
    let fields = std::str::from_utf8(body)
        .map_err(|_| INVALID)?
        .strip_prefix("ZephCompanion-v1 ")
        .ok_or(INVALID)?;
    let (version, hash) = fields.split_once(' ').ok_or(INVALID)?;
    if !valid(version) || hash.len() != 64 || !hash.bytes().all(|c| c.is_ascii_hexdigit()) {
        return Err(INVALID);
    }
    Ok((version, hash))
}
// The manual check can verify the offer without downloading the program.
fn offer(
    current: &str,
    download: impl Fn(&str, usize) -> Check<Vec<u8>>,
) -> Check<Option<(String, String)>> {
    let raw = download(&format!("{ROOT}/latest/download/zeph-update-v1.bin"), 1024)?;
    let (version, hash) = manifest(&raw)?;
    Ok((version > current).then(|| (version.to_owned(), hash.to_owned())))
}
fn fetch(
    current: &str,
    download: impl Fn(&str, usize) -> Check<Vec<u8>>,
) -> Check<Option<Package>> {
    let Some((version, hash)) = offer(current, &download)? else {
        return Ok(None);
    };
    package(version, hash, download).map(Some)
}
fn package(version: String, hash: String, download: impl Fn(&str, usize) -> Check<Vec<u8>>) -> Check<Package> {
    let stamp = format!(
        "{}_{}-{}",
        version[..10].replace('.', "-"),
        &version[11..13],
        &version[13..]
    );
    let url = format!("{ROOT}/download/v{version}/Zeph-Companion-Setup-{stamp}.exe");
    let bytes = download(&url, LIMIT)?;
    if digest(&bytes)? != hash {
        return Err(INVALID);
    }
    Ok(Package { version, hash, bytes })
}

// Only clean up our own staged copy. A preexisting, unrelated file must block staging.
fn remove_matching(file: &Path, expected: &[u8]) {
    if fs::metadata(file).is_ok_and(|m| m.len() == expected.len() as u64)
        && fs::read(file).is_ok_and(|data| data == expected)
    {
        let _ = fs::remove_file(file);
    }
}
const FAILED_STAGE: &str = "failed-update";
pub fn record_failure(bytes: &[u8]) {
    if let Ok(hash) = digest(bytes) {
        let _ = install::save(&location().join(FAILED_STAGE), hash.as_bytes());
    }
}
pub fn cleanup_pending() {
    let marker = location().join(FAILED_STAGE);
    if marker.is_file() {
        let file = stage();
        if let Ok(hash) = fs::read_to_string(&marker) {
            if fs::metadata(&file).is_ok_and(|m| m.len() <= LIMIT as u64)
                && fs::read(&file).is_ok_and(|b| digest(&b).ok().as_ref() == Some(&hash))
            {
                if fs::remove_file(&file).is_err() {
                    return;
                }
            }
        }
        let _ = fs::remove_file(marker);
    }
    let file = stage();
    if file.is_file() {
        if let Ok(bytes) = fs::read(exe()) {
            remove_matching(&file, &bytes);
        }
    }
}
pub fn stage() -> PathBuf {
    location().join(STAGE)
}
fn launch(p: &Package) -> io::Result<Child> {
    let file = stage();
    remove_matching(&file, &p.bytes);
    let mut out = fs::OpenOptions::new()
        .create_new(true)
        .write(true)
        .share_mode(0)
        .open(&file)?;
    let run = || {
        out.write_all(&p.bytes)?;
        out.sync_all()?;
        drop(out);
        // Hold a read-only lock across the final disk check and process creation.
        let mut lock = fs::OpenOptions::new()
            .read(true)
            .share_mode(1)
            .open(&file)?;
        let mut bytes = Vec::new();
        (&mut lock)
            .take((LIMIT + 1) as u64)
            .read_to_end(&mut bytes)?;
        if digest(&bytes).ok().as_ref() != Some(&p.hash) {
            return Err(io::Error::other(INVALID));
        }
        Command::new(file)
            .arg("--auto-update")
            .arg(VERSION)
            .current_dir(location())
            .spawn()
    };
    let result = run();
    if result.is_err() {
        let _ = fs::remove_file(stage());
    }
    result
}
enum State {
    Idle(Instant),
    Checking(thread::JoinHandle<Check<Option<Package>>>),
    Ready(Package, Instant),
    Downloading(thread::JoinHandle<Check<Package>>),
    Installing { child: Child, requested: bool },
}
thread_local! {
    static TASK: RefCell<State> = RefCell::new(State::Idle(Instant::now()+Duration::from_secs(45)));
}
fn status(s: &str, checking: bool) {
    unsafe { update_status(wide(s).as_ptr(), checking as i32, 0) }
}
fn available(s: &str) {
    unsafe { update_status(wide(s).as_ptr(), 0, 1) }
}
fn install(state: &mut State, pkg: Package, requested: bool) {
    match launch(&pkg) {
        Ok(child) => {
            *state = State::Installing { child, requested };
            status("Installing the update and restarting Zeph…", true);
        }
        Err(_) => {
            *state = State::Idle(Instant::now()+RETRY);
            status(FAILED, false);
        }
    }
}
fn blocked() {
    available("Zeph is busy. Finish any draft or transfer, or wait a moment and try again. Settings can stay open.");
}
pub fn install_now(safe: bool) {
    TASK.with_borrow_mut(|state| {
        if !matches!(state, State::Ready(_, _)) { return; }
        if !safe { blocked(); return; }
        let State::Ready(pkg, _) = std::mem::replace(state, State::Idle(Instant::now()+RETRY)) else { unreachable!() };
        if !pkg.bytes.is_empty() {
            install(state, pkg, true);
            return;
        }
        // A check with automatic updates off downloaded only signed metadata.
        // Install exactly the version offered, without changing the preference.
        match thread::Builder::new().spawn(move || package(pkg.version, pkg.hash, get)) {
            Ok(job) => {
                *state = State::Downloading(job);
                status("Downloading and verifying the update…", true);
            }
            Err(_) => status(FAILED, false),
        }
    })
}
fn start(state: &mut State) {
    if !matches!(state, State::Idle(_)) {
        return;
    }
    let automatic = unsafe { update_enabled() != 0 };
    match thread::Builder::new().spawn(move || {
        if automatic {
            fetch(VERSION, get)
        } else {
            offer(VERSION, get).map(|v| {
                v.map(|(version, hash)| Package {
                    version,
                    hash,
                    bytes: Vec::new(),
                })
            })
        }
    }) {
        Ok(job) => {
            *state = State::Checking(job);
            status("Checking GitHub for a newer version…", true)
        }
        Err(_) => {
            *state = State::Idle(Instant::now() + RETRY);
            status(FAILED, false)
        }
    }
}
pub fn manual() {
    if !cfg!(qa) {
        TASK.with_borrow_mut(start)
    }
}
pub fn changed(enabled: bool) {
    TASK.with_borrow_mut(|state| {
        if !matches!(state, State::Installing { .. } | State::Downloading(_)) {
            *state = State::Idle(Instant::now());
            status(
                if enabled {
                    "Automatic updates enabled."
                } else {
                    "Automatic updates are off. You can still check manually."
                },
                false,
            );
        }
    })
}
// Only the exact staged child can authorize shutdown. A background install
// must still meet the original tray-only rules at the moment of handoff.
pub fn requested_by(pid: usize) -> Option<bool> {
    TASK.with(|task| {
        let state = task.try_borrow().ok()?;
        match &*state {
            State::Installing { child, requested } if child.id() as usize == pid => Some(*requested),
            _ => None,
        }
    })
}
pub fn tick(quiet: bool, safe: bool) {
    if cfg!(qa) {
        return;
    }
    TASK.with_borrow_mut(|state|{
        let now=Instant::now();
        match state {
            State::Idle(due)=>{
                // A previous updater exits after displaying its confirmation.
                if location().join(FAILED_STAGE).exists(){
                    *due=now+RETRY;
                    cleanup_pending();
                    status("Update postponed. Zeph will retry in an hour.",false);
                    return;
                }
                if stage().exists(){cleanup_pending();}
                if now>=*due && unsafe{update_enabled()!=0}{ start(state) }
            },
            State::Checking(job) if job.is_finished()=>{
                let State::Checking(job)=std::mem::replace(state,State::Idle(now+RETRY)) else{unreachable!()};
                match job.join().unwrap_or(Err(NETWORK)) {
                    Err(e)=>status(e,false),
                    Ok(None)=>{*state=State::Idle(now+DAY);status("You’re up to date.",false)},
                    Ok(Some(pkg))=>{
                        available(&format!("Version {} is available. Zeph will close Settings and restart for you.",pkg.version));
                        *state=State::Ready(pkg,now+DAY);
                    }
                }
            },
            // A manual-only offer must not indefinitely replace Check for updates.
            State::Ready(_,expires) if now>=*expires=>{
                *state=State::Idle(now);
                status("Check again for the latest version.",false);
            }
            State::Ready(pkg,_) if quiet && !pkg.bytes.is_empty() && unsafe{update_enabled()!=0}=>{
                let State::Ready(pkg, _)=std::mem::replace(state,State::Idle(now+RETRY)) else{unreachable!()};
                install(state,pkg,false);
            },
            State::Downloading(job) if job.is_finished()=>{
                let State::Downloading(job)=std::mem::replace(state,State::Idle(now+RETRY)) else{unreachable!()};
                match job.join().unwrap_or(Err(NETWORK)) {
                    Ok(pkg) if safe=>install(state,pkg,true),
                    Ok(pkg)=>{*state=State::Ready(pkg,now+DAY);blocked()},
                    Err(e)=>status(e,false),
                }
            },
            State::Installing {child,..}=>{
                if matches!(child.try_wait(),Ok(None)){return;}
                *state=State::Idle(now+RETRY);
                let _=fs::remove_file(stage());
                status("Update postponed. Check again when Zeph is idle.",false)
            },
            _=>{}
        }
    });
}
