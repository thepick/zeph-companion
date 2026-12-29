#![windows_subsystem = "windows"]
mod desktop;
mod install;
mod menu;
mod transfer;
mod updates;
use std::{
    env, fs,
    io::{self, Read, Write},
    path::{Path, PathBuf},
    process::Command,
    ptr::null,
    thread,
    time::Duration,
};
type Res<T> = Result<T, String>;
type W = *const u16;
fn wide(s: &str) -> Vec<u16> {
    s.encode_utf16().chain(Some(0)).collect()
}
fn path(s: &Path) -> String {
    s.to_string_lossy().into_owned()
}
fn sleep(ms: u64) {
    thread::sleep(Duration::from_millis(ms))
}
const NAME: &str = "Zeph Companion Desktop";
const CLASS: &str = if cfg!(qa) {
    "ZephCompanion.QA2"
} else {
    "ZephCompanion.Desktop.2"
};
const EXT: &str = "zeph-companion@thepick.local";
const OPEN: u32 = 0x8003;
const AUTO_QUIT: u32 = 0x8007;
const QUIT: u32 = 0x8004;
const SETUP_STATUS: u32 = 0x8006;
extern "system" {
    fn CoInitializeEx(p: usize, mode: u32) -> i32;
    fn CoUninitialize();
    fn MessageBoxW(h: usize, s: W, title: W, flags: u32) -> i32;
    fn FindWindowW(class: W, title: W) -> usize;
    fn PostMessageW(h: usize, msg: u32, a: usize, b: isize) -> i32;
    fn CreateMutexW(a: usize, own: i32, name: W) -> usize;
    fn GetLastError() -> u32;
    fn CloseHandle(h: usize) -> i32;
    fn SetDefaultDllDirectories(flags: u32) -> i32;
    fn open_target(file: W, args: W);
    fn desktop_launch(exe: W, args: W) -> i32;
    fn forward_inbox(h: usize, message: u32) -> i32;
    fn forward_file(h: usize, file: W, len: u32, draft:i32) -> i32;
    fn take_selection(buf: *mut u16, cap: u32) -> i32;
}
fn dialog(msg: &str, flags: u32) -> i32 {
    unsafe { MessageBoxW(0, wide(msg).as_ptr(), wide(NAME).as_ptr(), flags | 0x10000) }
}
fn open(url: &str) {
    unsafe { open_target(wide(url).as_ptr(), null()) }
}
fn instance() -> usize {
    unsafe { FindWindowW(wide(CLASS).as_ptr(), null()) }
}
fn post(h: usize, id: u32) {
    unsafe {
        PostMessageW(h, id, 0, 0);
    }
}
struct Gate(usize);
impl Drop for Gate {
    fn drop(&mut self) {
        unsafe {
            CloseHandle(self.0);
        }
    }
}
fn lock(kind: &str) -> Option<Gate> {
    let s = wide(&format!("Local\\{CLASS}.{kind}"));
    unsafe {
        let h = CreateMutexW(0, 0, s.as_ptr());
        let last = GetLastError();
        if h == 0 {
            return None;
        }
        let guard = Gate(h);
        if last == 183 {
            None
        } else {
            Some(guard)
        }
    }
}
fn location() -> PathBuf {
    #[cfg(qa)]
    {
        let parent = env::current_exe().unwrap().parent().unwrap().to_owned();
        if parent.ends_with("Trial") {
            return parent;
        }
        return parent.join("Trial");
    }
    #[cfg(not(qa))]
    {
        PathBuf::from(env::var_os("LOCALAPPDATA").unwrap())
            .join("Programs")
            .join(NAME)
    }
}
fn exe() -> PathBuf {
    location().join("Zeph.exe")
}
const INSTALLED: &[u8] = b"Zeph Companion Desktop v2";
const PENDING_OPT_OUT: &[u8] = b"Zeph Companion Desktop v2\npending updates=0";
fn own() -> bool {
    fs::read(location().join("installed")).is_ok_and(|m| m == INSTALLED || m == PENDING_OPT_OUT)
}
fn local() -> bool {
    env::current_exe().ok().as_ref() == Some(&exe())
}
fn pending() -> PathBuf {
    location().join("new-file")
}
fn file_count() -> u32 {
    match fs::read_to_string(pending()) {
        Ok(s) => s.trim().parse().unwrap_or(1), // v2.1 used an empty flag file
        Err(_) => 0,
    }
}
// The optional add-on sends one JSON string per request. Its payload is
// encodeURIComponent output. Never interpret a browser draft as a file path.
fn draft_value(bytes:&[u8])->Option<String>{
    let mut src=bytes.strip_prefix(b"\"draft:")?.strip_suffix(b"\"")?.iter();
    let mut out=Vec::new();
    while let Some(&c)=src.next(){
        let byte=match c {
            b'%'=>{
                let a=(*src.next()? as char).to_digit(16)?;
                let b=(*src.next()? as char).to_digit(16)?;
                (16*a+b) as u8
            }
            b'a'..=b'z'|b'A'..=b'Z'|b'0'..=b'9'|b'-'|b'_'|b'.'|b'!'|b'~'|b'*'|b'\''|b'('|b')'=>c,
            _=>return None,
        };
        if byte==0 || out.len()>=32768 {return None}
        out.push(byte);
    }
    let value=String::from_utf8(out).ok()?;
    (!value.trim().is_empty()).then_some(value)
}
fn handoff(draft:Option<&str>)->bool{
    if location().join("stop").exists(){return false}
    if instance()==0 && (draft.is_none() || !cfg!(qa)){
        // Firefox ends its native messaging job after the reply. The inbox must outlive it.
        use std::os::windows::process::CommandExt;
        use std::process::Stdio;
        const CREATE_BREAKAWAY_FROM_JOB:u32=0x01000000;
        if Command::new(exe()).arg("--open").creation_flags(CREATE_BREAKAWAY_FROM_JOB)
            .stdin(Stdio::null()).stdout(Stdio::null()).stderr(Stdio::null()).spawn().is_err(){
            return false;
        }
    }
    for _ in 0..60 {
        if location().join("stop").exists(){break}
        let h=instance();
        if h!=0 {
            let Some(text)=draft else {
                return unsafe{forward_inbox(h,OPEN)!=0};
            };
            let buf=wide(text);
            return unsafe{forward_file(h,buf.as_ptr(),(buf.len()-1) as u32,1)!=0}
        }
        sleep(100)
    }
    false
}
const CHROME_ORIGINS: [&str; 2] = [
    "chrome-extension://caanicidjjicigejjcomidplfmdgclmg/", // Unpacked preview
    "chrome-extension://ejiepohheonokemckhoggofjoifdhlpp/", // Chrome Web Store
];
fn native(args: &[String]) -> io::Result<()> {
    // Chrome starts the host from a service worker, without a parent window.
    let valid = match args {
        [origin, window] if CHROME_ORIGINS.contains(&origin.as_str()) && window == "--parent-window=0" =>
            install::chrome_enabled(),
        [manifest, id] => id == EXT && Path::new(manifest) == location().join("status.json"),
        _ => false,
    };
    if !valid || !local() || !own() {
        return Err(io::ErrorKind::PermissionDenied.into());
    }
    let mut len=[0;4];
    io::stdin().read_exact(&mut len)?;
    let size=u32::from_le_bytes(len) as usize;
    let chrome = CHROME_ORIGINS.contains(&args[0].as_str());
    let envelope = if chrome { b"{\"command\":}".len() } else { 0 };
    if size==0||size>3*32768+8+envelope{return Err(io::ErrorKind::InvalidData.into())}
    let mut buf=vec![0;size];
    io::stdin().read_exact(&mut buf)?;
    // Chrome's one-shot API requires an object. Only accept our exact single
    // property envelope. The contents are ASCII tokens or URI-encoded bytes.
    let buf = if chrome {
        buf.strip_prefix(b"{\"command\":").and_then(|x| x.strip_suffix(b"}"))
            .ok_or(io::ErrorKind::InvalidData)?
    } else { buf.as_slice() };
    let legacy=!chrome && buf==b"\"watch\"";
    if !legacy && buf!=b"\"badge\"" {
        let accepted=if buf==b"\"open-inbox\"" {
            handoff(None)
        }else{
            draft_value(buf).is_some_and(|s|handoff(Some(&s)))
        };
        let reply:&[u8]=if accepted{b"true"}else{b"false"};
        let mut o=io::stdout().lock();
        o.write_all(&(reply.len() as u32).to_le_bytes())?;
        o.write_all(reply)?;
        return o.flush()
    }
    let (tx, rx) = std::sync::mpsc::channel();
    thread::spawn(move || {
        let _ = io::stdin().read(&mut [0]);
        let _ = tx.send(());
    });
    let mut prev = None;
    while own() && !location().join("stop").exists() {
        if chrome && !location().join("chrome-host.json").is_file() {
            break;
        }
        let now = file_count();
        if prev != Some(now) {
            // 0.2.0 ignores non-booleans; 0.2.1 prefers counts.
            let bytes: &[u8] = if now > 0 { b"true" } else { b"false" };
            let mut o = io::stdout().lock();
            if legacy {
                o.write_all(&(bytes.len() as u32).to_le_bytes())?;
                o.write_all(bytes)?;
            }
            let count = now.to_string();
            o.write_all(&(count.len() as u32).to_le_bytes())?;
            o.write_all(count.as_bytes())?;
            o.flush()?;
            prev = Some(now);
        }
        if rx.recv_timeout(Duration::from_millis(500)).is_ok() {
            break;
        }
    }
    Ok(())
}
const CAP: usize = 5 * 32768;
fn valid_batch(s: &str) -> bool {
    s.split('\0').count() <= 5 && s.encode_utf16().count() <= CAP && s.split('\0').all(valid_file)
}
fn valid_file(s: &str) -> bool {
    let p = Path::new(s);
    !s.contains('\0')
        && p.is_absolute()
        && !s.starts_with(r"\\.\")
        && !s.starts_with(r"\\?\")
        && !s.chars().skip(2).any(|c| c == ':')
        && p.is_file()
}
fn launch_from_desktop(mode: &str) -> Res<bool> {
    match unsafe { desktop_launch(wide(&path(&exe())).as_ptr(), wide(mode).as_ptr()) } {
        0 => Ok(false),
        1 => Ok(true),
        _ => Err("Open Zeph Companion Desktop normally from the Windows Start menu.".into()),
    }
}
fn app(args: &[String]) -> Res<()> {
    let mode = args.first().map(String::as_str).unwrap_or("");
    #[cfg(qa)]
    match mode {
        "--trial-install" => return install::install(true).map(|_| ()),
        "--trial-remove" => return install::remove(false),
        "--trial-link" => return install::register(),
        "--trial-setup" => {
            install::ask()?;
            return Ok(());
        }
        _ => {}
    }
    if mode == "--uninstall" && local() && own() {
        return install::uninstall();
    }
    if mode == "--finish-remove" && own() && install::remover() {
        let _setup = lock("Setup").ok_or("Close setup and retry uninstall.")?;
        return install::confirm_remove();
    }
    if !local() {
        let automatic = mode=="--auto-update";
        if automatic {
            if args.len()!=2 || !updates::valid(&args[1]) || args[1].as_str()>=env!("ZEPH_VERSION") ||
                !own() || env::current_exe().ok()!=Some(updates::stage()) || instance()==0 {
                return Ok(());
            }
        } else if !args.is_empty() {
            return Err("Run the setup file directly to install or update Zeph Companion.".into());
        }
        let Some(_setup) = lock("Setup") else {
            if automatic {return Ok(())}
            // A second double-click should not add a modal warning on top of the notice.
            if unsafe { FindWindowW(wide(&format!("{CLASS}.Feedback")).as_ptr(), null()) } != 0 {
                return Ok(());
            }
            return Err("Setup is already open.".into());
        };
        if automatic && !install::matches_version(&args[1]) {return Ok(())}
        let Some(setup) = install::ask()? else {
            return Ok(());
        };
        return install::with_feedback(setup,automatic);
    }
    if !own() || location().join("stop").exists() {
        return Err("Please run the original setup file to repair Zeph Companion.".into());
    }
    if args.len() == 1 && matches!(mode, "--enable-chrome" | "--disable-chrome") {
        let _setup = lock("Setup").ok_or("Close setup and try again.")?;
        return install::set_chrome(mode == "--enable-chrome");
    }
    let quiet = mode == "--tray" || (mode == "--startup" && !install::open_at_sign_in());
    if !cfg!(qa) && matches!(mode, "" | "--open" | "--startup" | "--tray")
        && launch_from_desktop(if quiet { "--tray" } else { "--open" })? {
        return Ok(());
    }
    let selected = if mode == "--drop" || (cfg!(qa) && mode == "--share") {
        let batch = if mode == "--drop" {
            let mut buf = vec![0u16; CAP];
            let n = unsafe { take_selection(buf.as_mut_ptr(), CAP as u32) };
            match n {
                0 => return Ok(()),
                -2 => return Err(
                    "Zeph accepts up to five files per transfer. Select fewer files and try again."
                        .into(),
                ),
                n if n < 0 => {
                    return Err("Select downloaded files in File Explorer and try again.".into())
                }
                _ => {
                    String::from_utf16(&buf[..n as usize]).map_err(|_| "Unsupported file name.")?
                }
            }
        } else {
            if args.len() > 6 {
                return Err("Zeph accepts up to five files per transfer.".into());
            }
            args[1..].join("\0")
        };
        if !valid_batch(&batch) {
            return Err("Select one to five available files in File Explorer. Check that every file is downloaded and accessible.".into());
        }
        Some(batch)
    } else {
        None
    };
    let Some(_gate) = lock("App") else {
        if !quiet {
            for _ in 0..40 {
                let h = instance();
                if h != 0 {
                    if let Some(file) = selected.as_ref() {
                        let buf = wide(file);
                        if unsafe { forward_file(h, buf.as_ptr(), (buf.len() - 1) as u32,0) } == 0 {
                            return Err(
                                "Zeph is busy. Check the open draft before trying again.".into()
                            );
                        }
                        return Ok(());
                    }
                    post(h, OPEN);
                    return Ok(());
                }
                sleep(100)
            }
        }
        if selected.is_some() {
            return Err("Zeph is still starting. Please try again.".into());
        }
        return Ok(());
    };
    install::verify()?;
    desktop::run(quiet, selected)
}
fn main() {
    unsafe {
        SetDefaultDllDirectories(0x800);
    }
    let args: Vec<_> = env::args().skip(1).collect();
    if !cfg!(qa) && args.len() == 2 && args[0] == "--menu-admin" && args[1].starts_with("S-1-") {
        std::process::exit(if menu::deploy(&args[1]) { 0 } else { 1 })
    }
    if args.first().is_some_and(|a| !a.starts_with("--")) {
        if native(&args).is_err() {
            std::process::exit(1)
        }
        return;
    }
    unsafe {
        if CoInitializeEx(0, 2) < 0 {
            dialog(
                "Windows could not start the app. Restart Windows and try again.",
                16,
            );
            return;
        }
    }
    let result = app(&args);
    unsafe {
        CoUninitialize();
    }
    if let Err(e) = result {
        if cfg!(qa) {
            let _ = fs::write(location().with_file_name("trial-error.txt"), &e);
        } else if args.first().map(String::as_str)!=Some("--auto-update") {
            dialog(&e, 16);
        }
        std::process::exit(1)
    }
}
