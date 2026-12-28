use super::*;
use std::cell::RefCell;
use std::io::{Seek, SeekFrom};
use std::os::windows::fs::{MetadataExt, OpenOptionsExt};
use std::os::windows::ffi::OsStrExt;
use std::process::Child;
use std::time::{SystemTime, UNIX_EPOCH};

const PUBLIC: &[u8] = include_bytes!("update-key.blob");
const VERSION: &str = env!("ZEPH_VERSION");
const ROOT: &str = "/thepick/zeph-companion/releases";
const SIGNATURE: usize = 384;
const LIMIT: usize = 32 * 1024 * 1024;
const STAGE: &str = "ZephUpdate.exe";
const BLOCKED: &str = r"Update blocked. Exit Zeph. In %LOCALAPPDATA%\Programs\Zeph Companion Desktop, move ZephUpdate.exe to a backup folder without opening it. Reopen Zeph and check again.";
extern "system" {
    fn MoveFileW(from: W, to: W) -> i32;
}
const RETRY: u64 = 3600;
const DAY: u64 = 24 * RETRY;
pub const CHECK_FILE: &str = "update-check";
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
    fn update_status(text: W, checking: i32, available: i32, notes: W);
    fn update_enabled() -> i32;
    fn update_weekly() -> i32;
    fn update_timing(checked: u64, due: u64, retry: i32, unsaved: i32);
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
    notes: String,
}
fn verified_text(raw: &[u8]) -> Check<&str> {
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
    std::str::from_utf8(body).map_err(|_| INVALID)
}
fn notes(raw: &[u8], version: &str, hash: &str) -> Check<String> {
    let text = verified_text(raw)?
        .strip_prefix(&format!("ZephNotes-v1 {version} {hash}\n"))
        .ok_or(INVALID)?;
    if !(1..=3).contains(&text.split('\n').count())
        || text.split('\n').any(|line| {
            line.trim().is_empty() || line.len() > 160 || line.chars().any(char::is_control)
        })
    {
        return Err(INVALID);
    }
    Ok(text.to_owned())
}
fn manifest(raw: &[u8]) -> Check<(&str, &str)> {
    let fields = verified_text(raw)?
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
    automatic: bool,
    download: impl Fn(&str, usize) -> Check<Vec<u8>>,
) -> Check<Option<Package>> {
    let Some((version, hash)) = offer(current, &download)? else {
        return Ok(None);
    };
    // Keep the original manifest readable by older clients. A missing or
    // invalid summary must never prevent an otherwise valid update.
    let notes = download(&format!("{ROOT}/download/v{version}/zeph-notes-v1.bin"), 1024)
        .and_then(|raw| notes(&raw, &version, &hash))
        .unwrap_or_default();
    let pkg = Package { version, hash, notes, bytes: Vec::new() };
    if automatic { package(pkg, download).map(Some) } else { Ok(Some(pkg)) }
}
fn package(mut pkg: Package, download: impl Fn(&str, usize) -> Check<Vec<u8>>) -> Check<Package> {
    let version = &pkg.version;
    let stamp = format!(
        "{}_{}-{}",
        version[..10].replace('.', "-"),
        &version[11..13],
        &version[13..]
    );
    let url = format!("{ROOT}/download/v{version}/Zeph-Companion-Setup-{stamp}.exe");
    let bytes = download(&url, LIMIT)?;
    if digest(&bytes)? != pkg.hash {
        return Err(INVALID);
    }
    pkg.bytes = bytes;
    Ok(pkg)
}

// Leave unfamiliar files and redirected paths alone, even after a failed launch.
fn regular(file: &Path) -> bool {
    fs::symlink_metadata(file).is_ok_and(|m| m.is_file() && m.file_attributes() & 0x400 == 0)
}
fn remove_matching(file: &Path, hash: &str) -> bool {
    if regular(file) && fs::metadata(file).is_ok_and(|m| m.len() <= LIMIT as u64)
        && fs::read(file).is_ok_and(|bytes| digest(&bytes).ok().as_deref() == Some(hash))
    {
        return fs::remove_file(file).is_ok();
    }
    true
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
            if !remove_matching(&file, &hash) {
                return;
            }
        }
        let _ = fs::remove_file(marker);
    }
    let file = stage();
    if let (Ok(staged), Ok(installed)) = (fs::symlink_metadata(&file), fs::metadata(exe())) {
        if staged.len() == installed.len() && regular(&file) {
            if let Ok(bytes) = fs::read(exe()) {
                if let Ok(hash) = digest(&bytes) {
                    remove_matching(&file, &hash);
                }
            }
        }
    }
}
pub fn stage() -> PathBuf {
    location().join(STAGE)
}
fn verify_disk(file: &mut fs::File, hash: &str) -> Check<()> {
    let mut bytes = Vec::new();
    file.take((LIMIT + 1) as u64).read_to_end(&mut bytes).map_err(|_| FAILED)?;
    if digest(&bytes)? != hash { return Err(INVALID); }
    Ok(())
}
fn publish(p: &Package, file: &Path) -> Check<()> {
    let stamp = SystemTime::now().duration_since(UNIX_EPOCH).map_err(|_| FAILED)?.as_nanos();
    let tmp = file.with_extension(format!("{}-{stamp}.tmp", std::process::id()));
    let mut out = fs::OpenOptions::new().create_new(true).read(true).write(true)
        .share_mode(0).open(&tmp).map_err(|_| FAILED)?;
    let write = || {
        out.write_all(&p.bytes).and_then(|_| out.sync_all())
            .and_then(|_| out.seek(SeekFrom::Start(0))).map_err(|_| FAILED)?;
        verify_disk(&mut out, &p.hash)?;
        drop(out);
        // Same directory, no replacement even if another file appeared during the write.
        let wide_path = |path: &Path| path.as_os_str().encode_wide().chain(Some(0)).collect::<Vec<_>>();
        if unsafe { MoveFileW(wide_path(&tmp).as_ptr(), wide_path(file).as_ptr()) } == 0 {
            return Err(if fs::symlink_metadata(file).is_ok() { BLOCKED } else { FAILED });
        }
        Ok(())
    };
    let result = write();
    if result.is_err() { let _ = fs::remove_file(tmp); }
    result
}
fn prepare(p: &Package) -> Check<fs::File> {
    let file = stage();
    if matches!(fs::symlink_metadata(&file), Err(e) if e.kind()==io::ErrorKind::NotFound) {
        publish(p, &file)?;
    }
    // A crash after publication may have left the exact package ready to reuse.
    if !regular(&file) { return Err(BLOCKED); }
    let mut lock = fs::OpenOptions::new().read(true).share_mode(1).open(&file).map_err(|_| FAILED)?;
    verify_disk(&mut lock, &p.hash).map_err(|error| if error == INVALID { BLOCKED } else { error })?;
    Ok(lock)
}
fn launch(p: &Package) -> Check<Child> {
    // Keep the verified file locked against writes and replacement through process creation.
    let _lock = prepare(p)?;
    Command::new(stage()).arg("--auto-update").arg(VERSION)
        .current_dir(location()).spawn().map_err(|_| FAILED)
}
fn clock() -> u64 {
    SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default().as_secs()
}
fn interval(weekly: bool) -> u64 {
    if weekly { 7 * DAY } else { DAY }
}
// Wall-clock seconds survive shutdown and sleep. Ignore corrupt records,
// future timestamps after clock corrections, and records from older builds.
fn schedule(record: &str, now: u64, weekly: bool, startup: bool) -> (u64, u64, bool) {
    let earliest = now + if startup { 45 } else { 0 };
    let mut parts = record.split(' ');
    if let (Some(VERSION), Some(result @ ("ok" | "retry")), Some(time), None) =
        (parts.next(), parts.next(), parts.next(), parts.next())
    {
        if let Ok(at) = time.parse::<u64>() {
            if at > 0 && at <= now {
                let retry = result == "retry";
                let delay = if retry { RETRY } else { interval(weekly) };
                return (at, earliest.max(at + delay), retry);
            }
        }
    }
    (0, earliest, false)
}
thread_local! {
    // Preference changes must not resurrect an older disk record after a failed write.
    static UNSAVED: RefCell<Option<String>> = const { RefCell::new(None) };
}
fn forget_check() {
    let failed = matches!(fs::remove_file(location().join(CHECK_FILE)),
        Err(e) if e.kind() != io::ErrorKind::NotFound);
    UNSAVED.set(failed.then(String::new));
    unsafe { update_timing(0, 0, 0, failed as i32) };
}
fn next_check(startup: bool, result: Option<bool>) -> u64 {
    let file = location().join(CHECK_FILE);
    let now = clock();
    let record = match result {
        Some(success) => {
            let tag = if success { "ok" } else { "retry" };
            let record = format!("{VERSION} {tag} {now}");
            let failed = install::save(&file, record.as_bytes()).is_err();
            UNSAVED.set(failed.then(|| record.clone()));
            record
        }
        None => UNSAVED.with_borrow(Clone::clone)
            .unwrap_or_else(|| fs::read_to_string(file).unwrap_or_default()),
    };
    let (at, due, retry) = schedule(&record, now, unsafe { update_weekly() != 0 }, startup);
    let unsaved = UNSAVED.with_borrow(Option::is_some);
    unsafe { update_timing(at, due, retry as i32, unsaved as i32) };
    due
}
fn retry(state: &mut State, message: &str) {
    *state = State::Idle(next_check(false, Some(false)));
    status(message, false);
}
enum State {
    Idle(u64),
    Checking(thread::JoinHandle<Check<Option<Package>>>),
    Ready(Package, u64),
    Downloading(thread::JoinHandle<Check<Package>>),
    Installing { child: Child, requested: bool, hash: String },
}
thread_local! {
    static TASK: RefCell<State> = RefCell::new(State::Idle(next_check(true, None)));
}
// Prime the timing fields before Settings can request its first snapshot.
pub fn initialize() {
    TASK.with(|_| {});
}
fn status(s: &str, checking: bool) {
    unsafe { update_status(wide(s).as_ptr(), checking as i32, 0, wide("").as_ptr()) }
}
fn available(s: &str, pkg: &Package) {
    unsafe { update_status(wide(s).as_ptr(), 0, 1, wide(&pkg.notes).as_ptr()) }
}
fn install(state: &mut State, pkg: Package, requested: bool) {
    match launch(&pkg) {
        Ok(child) => {
            *state = State::Installing { child, requested, hash: pkg.hash };
            status("Installing the update and restarting Zeph…", true);
        }
        Err(message) => retry(state, message),
    }
}
fn blocked(pkg: &Package) {
    available(&format!("Version {} is available. Finish any draft or transfer and try again. Settings can stay open.", pkg.version), pkg);
}
pub fn install_now(safe: bool) {
    TASK.with_borrow_mut(|state| {
        let State::Ready(pkg, _) = state else { return; };
        if !safe { blocked(pkg); return; }
        let State::Ready(pkg, _) = std::mem::replace(state, State::Idle(0)) else { unreachable!() };
        if !pkg.bytes.is_empty() {
            install(state, pkg, true);
            return;
        }
        // A check with automatic updates off downloaded only signed metadata.
        // Install exactly the version offered, without changing the preference.
        match thread::Builder::new().spawn(move || package(pkg, get)) {
            Ok(job) => {
                *state = State::Downloading(job);
                status("Downloading and verifying the update…", true);
            }
            Err(_) => retry(state, FAILED),
        }
    })
}
fn start(state: &mut State) {
    if !matches!(state, State::Idle(_)) {
        return;
    }
    let automatic = unsafe { update_enabled() != 0 };
    match thread::Builder::new().spawn(move || fetch(VERSION, automatic, get)) {
        Ok(job) => {
            *state = State::Checking(job);
            status("Checking GitHub for a newer version…", true)
        }
        Err(_) => retry(state, FAILED),
    }
}
pub fn manual() {
    if !cfg!(qa) {
        TASK.with_borrow_mut(start)
    }
}
pub fn frequency_changed() {
    TASK.with_borrow_mut(|state| {
        if let State::Idle(due) = state {
            *due = next_check(false, None);
        }
    })
}
pub fn changed(enabled: bool) {
    TASK.with_borrow_mut(|state| {
        if !matches!(state, State::Installing { .. } | State::Downloading(_)) {
            *state = State::Idle(next_check(false, None));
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
            State::Installing { child, requested, .. } if child.id() as usize == pid => Some(*requested),
            _ => None,
        }
    })
}
pub fn tick(quiet: bool, safe: bool) {
    if cfg!(qa) {
        return;
    }
    TASK.with_borrow_mut(|state|{
        let now=clock();
        match state {
            State::Idle(due)=>{
                // A previous updater exits after displaying its confirmation.
                if location().join(FAILED_STAGE).exists(){
                    *due=next_check(false,Some(false));
                    cleanup_pending();
                    status("Update postponed. Zeph will retry in an hour.",false);
                    return;
                }
                if stage().exists(){cleanup_pending();}
                if now>=*due && unsafe{update_enabled()!=0}{ start(state) }
            },
            State::Checking(job) if job.is_finished()=>{
                let State::Checking(job)=std::mem::replace(state,State::Idle(0)) else{unreachable!()};
                match job.join().unwrap_or(Err(NETWORK)) {
                    Err(e)=>retry(state,e),
                    Ok(None)=>{*state=State::Idle(next_check(false,Some(true)));status("You’re up to date.",false)},
                    Ok(Some(pkg))=>{
                        // The installer lives in memory only. Redetect it on restart.
                        forget_check();
                        available(&format!("Version {} is available. Zeph will restart for you.",pkg.version), &pkg);
                        *state=State::Ready(pkg,now);
                    }
                }
            },
            // A manual-only offer must not indefinitely replace Check for updates.
            State::Ready(_,at) if now.saturating_sub(*at)>=interval(unsafe{update_enabled()!=0 && update_weekly()!=0})=>{
                *state=State::Idle(now);
                status("Check again for the latest version.",false);
            }
            State::Ready(pkg,_) if quiet && !pkg.bytes.is_empty() && unsafe{update_enabled()!=0}=>{
                let State::Ready(pkg, _)=std::mem::replace(state,State::Idle(0)) else{unreachable!()};
                install(state,pkg,false);
            },
            State::Downloading(job) if job.is_finished()=>{
                let State::Downloading(job)=std::mem::replace(state,State::Idle(0)) else{unreachable!()};
                match job.join().unwrap_or(Err(NETWORK)) {
                    Ok(pkg) if safe=>install(state,pkg,true),
                    Ok(pkg)=>{blocked(&pkg);*state=State::Ready(pkg,now)},
                    Err(e)=>retry(state,e),
                }
            },
            State::Installing {child,hash,..}=>{
                if matches!(child.try_wait(),Ok(None)){return;}
                remove_matching(&stage(),hash);
                retry(state,"Update postponed. Check again when Zeph is idle.")
            },
            _=>{}
        }
    });
}
