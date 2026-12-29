use super::*;
use std::os::windows::process::CommandExt;

const MSIX: &[u8] = include_bytes!("ZephMenu.msix");
const SCRIPT: &str = include_str!("menu-deploy.ps1");
fn run(mode: &str, sid: &str, file: &Path) -> i32 {
    let Some(root) = env::var_os("SystemRoot") else {
        return -1;
    };
    let Ok(setup) = env::current_exe() else {
        return -1;
    };
    Command::new(PathBuf::from(root).join(r"System32\WindowsPowerShell\v1.0\powershell.exe"))
        .creation_flags(0x08000000)
        .env("ZEPH_MENU_MODE", mode)
        .env("ZEPH_MENU_SID", sid)
        .env("ZEPH_MENU_SETUP", setup)
        .env("ZEPH_MENU_PATH", file)
        .env("ZEPH_MENU_PUBLISHER", env!("ZEPH_MENU_PUBLISHER"))
        .env("ZEPH_MENU_VERSION", env!("ZEPH_MENU_VERSION"))
        .env("ZEPH_MENU_HASH", env!("ZEPH_MENU_HASH"))
        .args([
            "-NoLogo",
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            SCRIPT,
        ])
        .status()
        .ok()
        .and_then(|s| s.code())
        .unwrap_or(-1)
}
fn control(mode: &str) -> i32 {
    run(mode, "", Path::new(""))
}
pub fn deploy(sid: &str) -> bool {
    let stamp = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .unwrap_or_default()
        .as_nanos();
    let file = env::temp_dir().join(format!("ZephMenu-{}-{stamp}.msix", std::process::id()));
    let Ok(mut out) = fs::OpenOptions::new()
        .create_new(true)
        .write(true)
        .open(&file)
    else {
        return false;
    };
    let written = out.write_all(MSIX);
    drop(out);
    let ok = written.is_ok() && run(if sid.is_empty() { "add" } else { "admin" }, sid, &file) == 0;
    let _ = fs::remove_file(file);
    ok
}
pub fn previous() -> bool {
    location().join("modern-menu").exists() && control("present") == 0
}
pub fn install(reinstall: bool) -> Res<bool> {
    if cfg!(qa) {
        return Ok(false);
    }
    let skipped = location().join("classic-menu");
    let ok = match control("check") {
        0 => true,
        9 => return Ok(false), // Windows 10
        mode @ (10 | 11) => {
            if !reinstall && (skipped.exists() || previous()) {
                return Ok(previous());
            }
            let question = if mode == 10 {
                "Add Send to Zeph to the main Windows 11 right-click menu?\n\nThis optional, unsigned test package needs administrator approval and may affect other users. Use it only on your own test PC. Choose No to keep your current menu."
            } else {
                "Add Send to Zeph to the main Windows 11 right-click menu? Choose No to keep your current menu."
            };
            if dialog(question, 0x124) != 6 {
                let _ = fs::OpenOptions::new()
                    .write(true)
                    .create_new(true)
                    .open(skipped);
                return Ok(previous());
            }
            if mode == 11 {
                deploy("")
            } else {
                match control("elevate") {
                    0 => true,
                    12 => deploy(""),
                    _ => false,
                }
            }
        }
        _ => false,
    };
    if ok {
        install::save(&location().join("modern-menu"), b"1")?;
        let _ = fs::remove_file(skipped);
    } else if previous() {
        dialog(
            "Windows couldn't update Send to Zeph. The previous menu is still available.",
            48,
        );
        return Ok(true);
    } else {
        dialog("Windows couldn't add the main menu command. You can still right-click a file and choose Show more options, then Send to Zeph. Run setup again to retry.",48);
    }
    Ok(ok)
}
pub fn remove() -> Res<()> {
    if !cfg!(qa) && location().join("modern-menu").exists() && !matches!(control("remove"), 0 | 9) {
        return Err("Windows couldn't remove the Zeph menu package. Check Windows Installed apps and retry uninstall.".into());
    }
    Ok(())
}
