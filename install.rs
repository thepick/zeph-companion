use super::*;
use std::os::windows::fs::MetadataExt;
extern "C" {
    fn feedback_window(class: W, version: W, kind: i32);
    fn feedback_stage(stage: i32);
    fn prefers_zen() -> i32;
    fn setup_dialog(start: *mut i32, choice: *mut i32, updates: *mut i32, policy: W) -> i32;
    fn installed_window(w: usize, expected: W) -> i32;
    fn clear_tray(root: W, expected: W) -> i32;
    fn reg_read(key: W, name: W, buf: *mut u16, n: u32) -> i32;
    fn reg_write(key: W, name: W, value: W) -> i32;
    fn prune(key: W);
    fn verbs_changed();
    fn desktop_icon_changed(path: W);
    fn shortcut(link: W, exe: W, action: i32) -> i32;
}
extern "system" {
    fn IsWindowVisible(w: usize) -> i32;
    fn SendMessageTimeoutW(
        w: usize,
        m: u32,
        a: usize,
        b: isize,
        flags: u32,
        ms: u32,
        result: *mut usize,
    ) -> isize;
}
const RUN: &str = r"Microsoft\Windows\CurrentVersion\Run";
const UN: &str = r"Microsoft\Windows\CurrentVersion\Uninstall\ZephCompanionDesktop";
const HOST: &str = r"Mozilla\NativeMessagingHosts\local.zeph.status";
const VERB: &str = r"Classes\*\shell\ZephCompanion.Desktop.Send";
const DROP: &str = r"Classes\*\shell\ZephCompanion.Desktop.Send\DropTarget";
const CLS: &str = r"Classes\CLSID\{0abc4f43-32bb-4479-a97a-f8b5f4618022}";
const CMD: &str = r"Classes\CLSID\{0abc4f43-32bb-4479-a97a-f8b5f4618022}\LocalServer32";
fn explorer() -> [(&'static str, &'static str, String); 5] {
    [
        (VERB, "", "Send to Zeph".into()),
        (VERB, "Icon", format!("\"{}\",0", path(&exe()))),
        (VERB, "MultiSelectModel", "Player".into()),
        (CMD, "", format!("\"{}\" --drop", path(&exe()))),
        (
            DROP,
            "CLSID",
            "{0abc4f43-32bb-4479-a97a-f8b5f4618022}".into(),
        ),
    ]
}
fn clear_verb(keep_handler: bool) -> Res<()> {
    if get(CMD, "")?.is_some_and(|s| s != explorer()[3].2) {
        return Ok(());
    }
    for (k, n, v) in explorer().into_iter().rev() {
        if keep_handler && k == CMD {
            continue;
        }
        if get(k, n)? == Some(v) {
            put(k, n, None)?
        }
    }
    unsafe {
        if !keep_handler {
            prune(key(CMD).as_ptr());
            prune(key(CLS).as_ptr());
        }
        prune(key(DROP).as_ptr());
        prune(key(VERB).as_ptr());
        if !cfg!(qa) {
            verbs_changed()
        }
    }
    Ok(())
}
const LOADER: &str = "WebView2Loader.dll";
pub fn menu_enabled() -> bool {
    !location().join("menu-disabled").exists()
}
pub fn set_menu(enabled: bool, repair: bool) -> Res<()> {
    let marker = location().join("menu-disabled");
    if !enabled {
        save(&marker, b"1")?;
        if let Err(e) = clear_verb(false) {
            let _ = del(&marker);
            return Err(e);
        }
        return Ok(());
    }
    for (k, n, v) in explorer() { check(k, n, &v)?; }
    for (k, n, v) in explorer() { put(k, n, Some(&v))?; }
    del(&marker)?;
    if menu::install(repair)? { clear_verb(true)?; }
    if !cfg!(qa) { unsafe { verbs_changed() } }
    Ok(())
}
const XPI: &str = "Zeph-Companion.xpi";
const ASSETS: [(&str, &[u8]); 4] = [
    (LOADER, include_bytes!("WebView2Loader.dll")),
    (XPI, include_bytes!("Zeph-Companion.xpi")),
    ("WebView2-License.txt", include_bytes!("WebView2-License.txt")),
    ("WebView2-Notice.txt", include_bytes!("WebView2-Notice.txt")),
];
fn key(k: &str) -> Vec<u16> {
    wide(&format!(
        "Software\\{}{k}",
        if cfg!(qa) { "ZephStandaloneQA\\" } else { "" }
    ))
}
fn get(k: &str, n: &str) -> Res<Option<String>> {
    let mut b = vec![0u16; 32768];
    let code = unsafe {
        reg_read(
            key(k).as_ptr(),
            wide(n).as_ptr(),
            b.as_mut_ptr(),
            b.len() as _,
        )
    };
    match code {
        0 => Ok(Some(String::from_utf16_lossy(
            b.split(|&x| x == 0).next().unwrap(),
        ))),
        2 | 3 => Ok(None),
        _ => Err(format!(
            "Cannot read Windows settings ({code}). No conflicting settings will be replaced."
        )),
    }
}
fn put(k: &str, n: &str, s: Option<&str>) -> Res<()> {
    let v = s.map(wide);
    let code = unsafe {
        reg_write(
            key(k).as_ptr(),
            wide(n).as_ptr(),
            v.as_ref().map_or(null(), |x| x.as_ptr()),
        )
    };
    if code == 0 || s.is_none() && (code == 2 || code == 3) {
        Ok(())
    } else {
        Err(format!(
            "Windows could not save this setting ({code}). Check your workplace policy."
        ))
    }
}
fn check(k: &str, n: &str, v: &str) -> Res<()> {
    if get(k, n)?.is_some_and(|x| x != v) {
        Err("An existing Zeph installation owns this setting. It was left unchanged. The standalone app can run without a browser add-on.".into())
    } else {
        Ok(())
    }
}
fn startup() -> String {
    format!("\"{}\" --startup", path(&exe()))
}
pub fn starts() -> bool {
    get(RUN, NAME).ok().flatten() == Some(startup())
}
pub fn open_at_sign_in() -> bool {
    location().join("open-at-sign-in").is_file()
}
pub fn set_open_at_sign_in(open: bool) -> Res<()> {
    let pref = location().join("open-at-sign-in");
    if open {
        save(&pref, b"1")
    } else {
        del(&pref)
    }
}
pub fn set_start(on: bool) -> Res<()> {
    let cmd = startup();
    check(RUN, NAME, &cmd)?;
    put(RUN, NAME, on.then_some(cmd.as_str()))
}
fn link() -> PathBuf {
    if cfg!(qa) {
        return location().join("Trial.lnk");
    }
    PathBuf::from(env::var_os("APPDATA").unwrap())
        .join(r"Microsoft\Windows\Start Menu\Programs\Zeph Companion Desktop.lnk")
}
fn shortcut_ok(write: bool) -> bool {
    unsafe {
        shortcut(
            wide(&path(&link())).as_ptr(),
            wide(&path(&exe())).as_ptr(),
            write as _,
        ) > 0
    }
}
pub struct Setup {
    start: bool,
    addon: bool,
    updates: bool,
}
pub fn ask() -> Res<Option<Setup>> {
    if own() {
        return Ok(Some(Setup { start: starts(), addon: false, updates: true }));
    }
    let mut start = 1;
    let mut choice = 201;
    let mut updates = 1;
    let policy = wide(&include_str!("DESKTOP-PRIVACY.txt").replace("\r\n", "\n").replace('\n', "\r\n"));
    match unsafe { setup_dialog(&mut start, &mut choice, &mut updates, policy.as_ptr()) } {
        1 => Ok(Some(Setup {
            start: start != 0,
            addon: choice == 202,
            updates: updates != 0,
        })),
        0 => Ok(None),
        _ => Err("Windows could not show setup.".into()),
    }
}
fn guard() -> Res<()> {
    for path in [location(), location().join("Profile")] {
        if fs::symlink_metadata(path).is_ok_and(|m| m.file_attributes() & 0x400 != 0) {
            return Err("Setup cannot use a redirected app folder.".into());
        }
    }
    Ok(())
}
fn err(e: io::Error) -> String {
    format!("Windows could not finish setup. Please try again.\n\n{e}")
}
pub fn save(file: &Path, bytes: &[u8]) -> Res<()> {
    if fs::read(file).is_ok_and(|x| x == bytes) {
        return Ok(());
    }
    let tmp = file.with_extension(format!("{}.tmp", std::process::id()));
    let mut f = fs::OpenOptions::new()
        .create_new(true)
        .write(true)
        .open(&tmp)
        .map_err(err)?;
    let result = f.write_all(bytes);
    drop(f);
    if let Err(e) = result.and_then(|_| fs::rename(&tmp, file)) {
        let _ = fs::remove_file(tmp);
        return Err(err(e));
    }
    Ok(())
}
fn del(f: &Path) -> Res<()> {
    match fs::remove_file(f) {
        Err(e) if e.kind() != io::ErrorKind::NotFound => Err(err(e)),
        _ => Ok(()),
    }
}
pub fn verify() -> Res<()> {
    guard()?;
    if fs::read(location().join(LOADER)).ok().as_deref() != Some(ASSETS[0].1) {
        return Err(
            "The WebView2 loader is missing or changed. Run setup again to repair it.".into(),
        );
    }
    Ok(())
}
fn entries() -> [(&'static str, String); 5] {
    [
        ("InstallLocation", path(&location())),
        ("DisplayName", NAME.into()),
        ("DisplayVersion", env!("ZEPH_VERSION").into()),
        ("DisplayIcon", format!("\"{}\",0", path(&exe()))),
        (
            "UninstallString",
            format!("\"{}\" --uninstall", path(&exe())),
        ),
    ]
}
// Block new launches and allow the native badge hosts to disconnect. The
// desktop mutex lasts until WebView2 and the tray icon have been closed.
struct Pause(PathBuf);
impl Drop for Pause {
    fn drop(&mut self) {
        let _ = del(&self.0);
    }
}
pub fn matches_version(version:&str)->bool {
    exe().is_file() && get(UN,"DisplayVersion").ok().flatten().as_deref()==Some(version)
}
fn pause(automatic:bool) -> Res<(Pause, Gate, bool)> {
    let stop = location().join("stop");
    save(&stop, b"1")?;
    let marker = Pause(stop);
    let mut hidden = false;
    let mut closing = 0;
    for _ in 0..100 {
        let h = instance();
        if h != 0 && closing != h {
            unsafe {
                if installed_window(h, wide(&path(&exe())).as_ptr()) == 0 {
                    if automatic{return Err("Update postponed.".into())}
                    return Err(
                        "Windows could not verify the running copy of Zeph Companion.".into(),
                    );
                }
                hidden = IsWindowVisible(h) == 0;
                if automatic {
                    let mut accepted=0;
                    if SendMessageTimeoutW(h,AUTO_QUIT,std::process::id() as usize,0,2,5000,&mut accepted)==0 || accepted!=1 {
                        return Err("Update postponed.".into());
                    }
                } else if PostMessageW(h, QUIT, 0, 0) == 0 && GetLastError() == 5 && instance() == h {
                    return Err("Windows blocked the close request. For this older copy, choose Exit Zeph from the tray menu once, then run setup normally.".into());
                }
            }
            closing = h;
        }
        if h == 0 {
            if automatic && closing==0{return Err("Update postponed.".into())}
            if let Some(gate) = lock("App") {
                // Badge hosts check the marker every 500 ms, even on a same-version repair.
                sleep(600);
                return Ok((marker, gate, hidden));
            }
        }
        sleep(100);
    }
    Err("Zeph Companion did not respond in time. Please try again.".into())
}
// Automatic updates never rewrite shortcuts, launch settings or Explorer registration.
// Prepare each changed file before closing Zeph. The executable is committed last.
fn upgrade() -> Res<bool> {
    guard()?;
    let old_version=get(UN,"DisplayVersion")?.ok_or("Missing version")?;
    let payload=fs::read(env::current_exe().map_err(err)?).map_err(err)?;
    let mut replacements=Vec::new();
    struct Temp(PathBuf);
    impl Drop for Temp {fn drop(&mut self){let _=del(&self.0);}}
    // Only migrate opted-in installs. Stage the host with the other assets
    // so automatic rollback also restores its previous extension allowlist.
    let chrome = chrome_enabled().then(chrome_manifest);
    for (dest,data) in ASSETS.iter().map(|(n,d)|(location().join(n),*d))
        .chain(chrome.as_ref().map(|m| (location().join("chrome-host.json"), m.as_bytes())))
        .chain(std::iter::once((exe(),payload.as_slice()))) {
        let previous=fs::read(&dest).map_err(err)?;
        if previous==data {continue}
        let tmp=dest.with_extension(format!("{}.tmp",std::process::id()));
        let mut f=fs::OpenOptions::new().create_new(true).write(true).open(&tmp).map_err(err)?;
        let file=Temp(tmp);
        let written=f.write_all(data).and_then(|_|f.sync_all());
        drop(f);
        written.map_err(err)?;
        replacements.push((file,dest,previous));
    }
    unsafe {feedback_stage(1)};
    let paused=pause(true)?;
    let hidden=paused.2;
    unsafe {feedback_stage(2)};
    let mut changed=0;
    let result=(|| -> Res<()> {
        put(UN,"DisplayVersion",Some(env!("ZEPH_VERSION")))?;
        for (file,dest,_) in &replacements {
            let mut moved=fs::rename(&file.0,dest);
            for _ in 0..35 {
                if moved.is_ok(){break}
                sleep(150);
                moved=fs::rename(&file.0,dest);
            }
            moved.map_err(err)?;
            changed+=1;
        }
        Ok(())
    })();
    if let Err(error)=result {
        let _=put(UN,"DisplayVersion",Some(&old_version));
        for (_,dest,previous) in replacements[..changed].iter().rev(){let _=save(dest,previous);}
        updates::record_failure(&payload);
        drop(paused);
        let _=Command::new(exe()).arg(if hidden {"--tray"}else{"--open"}).spawn();
        return Err(error)
    }
    if !cfg!(qa) && replacements.iter().any(|(_,dest,_)| *dest == exe()) {
        unsafe { desktop_icon_changed(wide(&path(&exe())).as_ptr()) }
    }
    Ok(hidden)
}
fn install_and_launch(setup: &Setup, automatic:bool) -> Res<i32> {
    let hidden = if automatic {upgrade()?} else {apply(setup.start,setup.updates)?};
    unsafe { feedback_stage(3) };
    // Restoring a hidden window is independent of the Windows sign-in preference.
    let flag = if hidden { "--tray" } else { "--open" };
    if !launch_from_desktop(flag)? {
        Command::new(exe())
            .arg(flag)
            .spawn()
            .map_err(|e| format!("Installed. Open Zeph Companion Desktop from Start.\n{e}"))?;
    }
    let expected = wide(&path(&exe()));
    let deadline = std::time::Instant::now() + Duration::from_secs(15);
    while std::time::Instant::now() < deadline {
        let w = instance();
        let mut state = 0;
        unsafe {
            if w != 0
                && installed_window(w, expected.as_ptr()) != 0
                && SendMessageTimeoutW(w, SETUP_STATUS, 0, 0, 2, 250, &mut state) != 0
                && matches!(state, 4 | 5)
            {
                return Ok(state as i32);
            }
        }
        sleep(75);
    }
    Err("Zeph Companion was installed, but setup couldn’t confirm startup. Open it from Start if it isn’t running.".into())
}
pub fn with_feedback(setup: Setup, automatic:bool) -> Res<()> {
    let kind = if !own() {
        0
    } else if fs::read(exe()).is_ok_and(|old| {
        env::current_exe()
            .and_then(fs::read)
            .is_ok_and(|new| old == new)
    }) {
        2
    } else {
        1
    };
    if kind != 0 {
        guard()?;
        // Sample the saved appearance before starting the feedback thread.
        unsafe { desktop::init_options(wide(&path(&location().join("preferences.bin"))).as_ptr(), wide("").as_ptr()) };
    }
    let ui = thread::Builder::new()
        .spawn(move || unsafe {
            feedback_window(
                wide(&format!("{CLASS}.Feedback")).as_ptr(),
                wide(env!("ZEPH_VERSION")).as_ptr(),
                kind,
            )
        })
        .map_err(err)?;
    let result = install_and_launch(&setup,automatic).and_then(|state| {
        if automatic {return Ok(state);}
        // Restore the running app before asking about the optional Windows package.
        unsafe { feedback_stage(6) };
        if menu_enabled() && menu::install(kind == 2)? {
            // Windows exposes the packaged verb in both menus. Keep its drop server.
            clear_verb(true)?;
        }
        Ok(state)
    });
    unsafe { feedback_stage(result.as_ref().copied().unwrap_or(-1)) };
    // Run the same command as Settings, under the desktop user's privileges.
    // An optional browser failure must not turn a successful install into a failure.
    if result.is_ok() && kind == 0 && setup.addon {
        let w = instance();
        let command = if choose_zen(browser_path(true).is_some(), browser_path(false).is_some(), unsafe { prefers_zen() != 0 }) {
            desktop::ADD_ZEN
        } else {
            desktop::ADD_FIREFOX
        };
        let queued = unsafe {
            w != 0 && installed_window(w, wide(&path(&exe())).as_ptr()) != 0
                && PostMessageW(w, 0x111, command, 0) != 0
        };
        if !queued {
            dialog("Zeph Companion is installed. To add browser sharing, open Settings > Advanced > Browser add-on > Set up.", 64);
        }
    }
    let _ = ui.join();
    match result {
        Err(e) if automatic && e=="Update postponed."=>Ok(()),
        other=>other.map(|_| ())
    }
}
#[cfg(qa)]
pub fn install(start: bool) -> Res<bool> {apply(start,true)}
fn apply(start: bool, updates: bool) -> Res<bool> {
    guard()?;
    let repair = own();
    let dir = location();
    if dir.join("Profile").is_file() {
        return Err("A file named Profile is blocking the Zeph data folder. Move that file out of the Zeph Companion Desktop installation folder and try again. Setup left it unchanged.".into());
    }
    if (!repair && dir.exists() && fs::read_dir(&dir).map_err(err)?.next().is_some())
        || (link().exists() && (!repair || !shortcut_ok(false)))
        || (!repair && get(UN, "DisplayName")?.is_some())
    {
        return Err(
            "Another app uses this install location or shortcut. No files were replaced.".into(),
        );
    }
    check(UN, "InstallLocation", &path(&dir))?;
    check(RUN, NAME, &startup())?;
    for (k, n, v) in explorer() {
        check(k, n, &v)?;
    }
    let payload = fs::read(env::current_exe().map_err(err)?).map_err(err)?;
    fs::create_dir_all(&dir).map_err(err)?;
    if repair && instance() != 0 {
        unsafe { feedback_stage(1) };
    }
    let paused = if repair { Some(pause(false)?) } else { None };
    unsafe { feedback_stage(2) };
    // Commit the opt-out with the ownership marker. An interrupted first run
    // can then finish it on repair, before the executable is ever exposed.
    let marker = dir.join("installed");
    if !repair {
        save(&marker, if updates { INSTALLED } else { PENDING_OPT_OUT })?;
    }
    let result = (|| {
        if fs::read(&marker).map_err(err)? == PENDING_OPT_OUT {
            let data: Vec<u8> = "updates=0\n".encode_utf16().flat_map(u16::to_le_bytes).collect();
            let prefs = dir.join("preferences.bin");
            if prefs.try_exists().map_err(err)? && fs::read(&prefs).map_err(err)? != data {
                return Err("Setup found other preferences during recovery. Your settings were left unchanged.".into());
            }
            save(&prefs, &data)?;
            save(&marker, INSTALLED)?;
        }
        if repair {
            // A browser badge process can still have the previous EXE open.
            for _ in 0..35 {
                if save(&exe(), &payload).is_ok() {
                    break;
                }
                sleep(150)
            }
        }
        save(&exe(), &payload)?;
        for (name, bytes) in ASSETS {
            save(&dir.join(name), bytes)?
        }
        if repair && chrome_enabled() {
            save(&dir.join("chrome-host.json"), chrome_manifest().as_bytes())?;
        }
        verify()?;
        for (name, val) in entries() {
            put(UN, name, Some(&val))?
        }
        if !shortcut_ok(true) {
            return Err("Windows couldn’t create the Start menu shortcut.".into());
        }
        if menu_enabled() {
            for (k, n, v) in explorer() {
                put(k, n, Some(&v))?
            }
        }
        if !cfg!(qa) {
            unsafe { verbs_changed() }
        }
        set_start(start)
    })();
    if result.is_err() && !repair {
        let _ = remove(true);
    }
    result?;
    del(&dir.join("stop"))?;
    Ok(paused.as_ref().is_some_and(|p| p.2))
}
const CHROME_HOST: &str = r"Google\Chrome\NativeMessagingHosts\local.zeph.status";
pub fn chrome_enabled() -> bool {
    let file = location().join("chrome-host.json");
    file.is_file() && get(CHROME_HOST, "").ok().flatten() == Some(path(&file))
}
fn chrome_manifest() -> String {
    format!(
        r#"{{"name":"local.zeph.status","description":"Zeph Companion Desktop","path":"{}","type":"stdio","allowed_origins":["{}"]}}"#,
        path(&exe()).replace('\\', "\\\\"), CHROME_ORIGINS.join("\",\"")
    )
}
pub fn set_chrome(enable: bool) -> Res<()> {
    guard()?;
    let file = location().join("chrome-host.json");
    let target = path(&file);
    if enable {
        check(CHROME_HOST, "", &target)?;
        save(&file, chrome_manifest().as_bytes())?;
        put(CHROME_HOST, "", Some(&target))
    } else {
        if get(CHROME_HOST, "")? == Some(target) {
            put(CHROME_HOST, "", None)?;
            unsafe { prune(key(CHROME_HOST).as_ptr()) }
        }
        del(&file)
    }
}
fn status() -> String {
    path(&location().join("status.json"))
}
pub fn register() -> Res<()> {
    check(HOST, "", &status())?;
    let manifest = format!(
        r#"{{"name":"local.zeph.status","description":"Optional Zeph desktop drafts and file badge","path":"{}","type":"stdio","allowed_extensions":["{}"]}}"#,
        path(&exe()).replace('\\', "\\\\"),
        EXT
    );
    save(&location().join("status.json"), manifest.as_bytes())?;
    put(HOST, "", Some(&status()))
}
// Use Firefox when both are installed and neither is the Windows default.
fn choose_zen(zen: bool, firefox: bool, default_zen: bool) -> bool {
    zen && (!firefox || default_zen)
}
fn browser_path(zen: bool) -> Option<PathBuf> {
    let rel = if zen { r"Zen Browser\zen.exe" } else { r"Mozilla Firefox\firefox.exe" };
    for k in ["ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"] {
        if let Some(base) = env::var_os(k) {
            for d in [PathBuf::from(&base), PathBuf::from(&base).join("Programs")] {
                let p = d.join(rel);
                if p.is_file() { return Some(p); }
            }
        }
    }
    None
}
pub fn addon(zen: bool) -> Res<()> {
    if fs::read(location().join(XPI)).ok().as_deref() != Some(ASSETS[1].1) {
        return Err("Run setup to restore the signed browser add-on.".into());
    }
    register()?;
    let browser = browser_path(zen);
    if cfg!(qa) {
        // Stop immediately before opening the browser or the manual-install folder.
        let file = browser.as_deref().and_then(Path::file_name).and_then(|n| n.to_str()).unwrap_or("manual");
        return fs::write(location().with_file_name("trial-browser.txt"), file).map_err(err);
    }
    if let Some(p) = browser {
        let file = path(&location().join(XPI))
            .replace('\\', "/")
            .replace('%', "%25")
            .replace('#', "%23")
            .replace(' ', "%20");
        if Command::new(p).arg(format!("file:///{file}")).spawn().is_ok() {
            return Ok(());
        }
    }
    open(&path(&location()));
    Err("Zeph Companion works without the add-on. To install it manually, open Firefox or Zen and press Ctrl+Shift+A. Open the gear menu, choose Install Add-on From File, and select Zeph-Companion.xpi in the folder that just opened.".into())
}
pub fn uninstall() -> Res<()> {
    let name = env::temp_dir().join(format!(
        "Zeph-Remove-{}-{}.exe",
        std::process::id(),
        std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .unwrap_or_default()
            .as_nanos()
    ));
    // PowerShell supervises only this unique disposable copy. The installed
    // program can exit and release its file before the worker removes it.
    use std::os::windows::process::CommandExt;
    let shell = PathBuf::from(env::var_os("SystemRoot").ok_or("Missing Windows folder.")?)
        .join(r"System32\WindowsPowerShell\v1.0\powershell.exe");
    let mut source = fs::File::open(exe()).map_err(err)?;
    let mut copy = fs::OpenOptions::new()
        .create_new(true)
        .write(true)
        .open(&name)
        .map_err(err)?;
    let written = io::copy(&mut source, &mut copy);
    drop(copy);
    let launched = written.and_then(|_| {
        Command::new(shell)
            .creation_flags(0x08000000)
            .env("ZEPH_TEMP_WORKER", &name)
            .args([
                "-NoLogo",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                r#"
$worker = $env:ZEPH_TEMP_WORKER
if ([IO.Path]::GetFileName($worker) -notmatch '^Zeph-Remove-[0-9]+-[0-9]+\.exe$') { exit 1 }
try {
  Start-Process -FilePath $worker -ArgumentList '--finish-remove' -Wait -ErrorAction Stop
} finally {
  for ($i=0; $i -lt 60; $i++) {
    try { Remove-Item -LiteralPath $worker -Force -ErrorAction Stop; break }
    catch { Start-Sleep -Milliseconds 150 }
  }
}
"#,
            ])
            .spawn()
    });
    if let Err(e) = launched {
        let _ = del(&name);
        return Err(err(e));
    }
    Ok(())
}
pub fn remover() -> bool {
    let p = env::current_exe().unwrap();
    p.parent() == Some(env::temp_dir().as_path())
        && p.file_name()
            .unwrap()
            .to_string_lossy()
            .starts_with("Zeph-Remove-")
}
pub fn confirm_remove() -> Res<()> {
    if dialog("Uninstall Zeph Companion and erase its local sign-in, settings and cache?\n\nYour Zeph account and downloaded files stay intact. Remove any optional Chrome, Zen or Firefox extension separately in each browser.",0x134)!=6{return Ok(())}
    remove(false)
}
pub fn remove(keep: bool) -> Res<()> {
    guard()?;
    if !own() {
        return Err("No matching installation.".into());
    }
    let d = location();
    check(UN, "InstallLocation", &path(&d))?;
    if !keep {
        menu::remove()?;
    }
    let (_stop, _gate, _) = pause(false)?;
    let tray_root = if cfg!(qa) {
        r"Software\ZephStandaloneQA\Control Panel\NotifyIconSettings"
    } else {
        r"Control Panel\NotifyIconSettings"
    };
    if unsafe { clear_tray(wide(tray_root).as_ptr(), wide(&path(&exe())).as_ptr()) } == 0 {
        return Err(
            "Windows could not remove the Zeph tray icon setting. Please retry uninstall.".into(),
        );
    }
    if starts() {
        set_start(false)?
    }
    clear_verb(false)?;
    set_chrome(false)?;
    if get(HOST, "")? == Some(status()) {
        put(HOST, "", None)?;
        unsafe { prune(key(HOST).as_ptr()) }
    }
    if link().exists() && shortcut_ok(false) {
        del(&link())?
    }
    let profile = d.join("Profile");
    if !keep && profile.exists() {
        for _ in 0..50 {
            if fs::remove_dir_all(&profile).is_ok() {
                break;
            }
            sleep(150)
        }
        if profile.exists() {
            return Err("Close Zeph and retry uninstall to finish removing app data.".into());
        }
    }
    // Remove interrupted atomic writes by their exact reserved basenames.
    for item in fs::read_dir(&d).map_err(err)? {
        let item = item.map_err(err)?;
        let name = item.file_name();
        let Some((base, pid)) = name
            .to_str()
            .and_then(|n| n.strip_suffix(".tmp"))
            .and_then(|s| s.rsplit_once('.'))
        else {
            continue;
        };
        if matches!(
            base,
            "Zeph"
                | "WebView2Loader"
                | "Zeph-Companion"
                | "WebView2-License"
                | "WebView2-Notice"
                | "status"
                | "chrome-host"
                | "failed-update"
                | updates::CHECK_FILE
                | "new-file"
                | "open-at-sign-in"
                | "modern-menu"
                | "preferences"
                | "menu-disabled"
                | "installed"
                | "stop"
        ) && pid.parse::<u32>().is_ok_and(|n| n.to_string() == pid)
            && item.file_type().map_err(err)?.is_file()
        {
            del(&item.path())?;
        }
    }
    updates::cleanup_pending();
    for (name, _) in ASSETS {
        del(&d.join(name))?
    }
    for file in [updates::CHECK_FILE, "status.json", "new-file", "open-at-sign-in", "classic-menu", "modern-menu", "preferences.bin", "menu-disabled",
        "notification-history.bin", "notification-history.tmp", "notification-history.erase"] {
        del(&d.join(file))?
    }
    for _ in 0..80 {
        if del(&exe()).is_ok() {
            break;
        }
        sleep(100)
    }
    if exe().exists() {
        return Err("Close Chrome, Zen and Firefox, then retry uninstall.".into());
    }
    del(&d.join("stop"))?;
    for (name, v) in entries() {
        if get(UN, name)? == Some(v) {
            put(UN, name, None)?
        }
    }
    unsafe { prune(key(UN).as_ptr()) }
    if !keep || !profile.exists() {
        del(&d.join("installed"))?;
        if fs::read_dir(&d).map_err(err)?.next().is_none() {
            fs::remove_dir(&d).map_err(err)?;
        }
    }
    Ok(())
}
