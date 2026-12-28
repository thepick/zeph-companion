// Standalone console check. Uses the production parser, WinHTTP and Windows CNG.
// No UI, execution or installation of the downloaded bytes.
#![allow(dead_code)]
use std::{
    env, fs,
    io::{self, Read, Write},
    path::{Path, PathBuf},
    process::Command,
    thread,
};
type W = *const u16;
fn wide(s: &str) -> Vec<u16> {
    s.encode_utf16().chain(Some(0)).collect()
}
fn location() -> PathBuf {
    env::temp_dir().join(format!("zeph-verifier-{}", std::process::id()))
}
fn exe() -> PathBuf {
    location().join("Zeph.exe")
}
mod install {
    pub fn save(path: &std::path::Path, bytes: &[u8]) -> Result<(), String> {
        assert_eq!(path, super::location().join(super::updates::CHECK_FILE));
        std::fs::write(path, bytes).map_err(|e| e.to_string())
    }
}
#[no_mangle]
extern "C" fn update_weekly() -> i32 { 1 }
thread_local! {
    static TIMING: std::cell::Cell<(u64,u64,i32,i32)> = const { std::cell::Cell::new((0,0,0,0)) };
}
#[no_mangle]
extern "C" fn update_timing(at: u64, due: u64, retry: i32, unsaved: i32) {
    TIMING.set((at,due,retry,unsaved));
}
mod updates {
    include!("updates.rs");
    fn recovery() {
        fs::create_dir(location()).unwrap();
        fs::write(exe(), b"installed").unwrap();
        let profile = location().join("Profile");
        fs::create_dir(&profile).unwrap();
        fs::write(profile.join("sentinel"), b"keep").unwrap();
        let mut pkg = Package {
            version: VERSION.into(), notes: String::new(),
            bytes: b"example update".to_vec(), hash: digest(b"example update").unwrap(),
        };
        let stale = location().join("ZephUpdate.stale.tmp");
        fs::write(&stale, b"partial").unwrap();
        for other in [b"exam".as_slice(), b"other release", b"unrelated", b""] {
            fs::write(stage(), other).unwrap();
            cleanup_pending();
            for _ in 0..2 {
                assert!(matches!(prepare(&pkg), Err(BLOCKED)));
                assert_eq!(fs::read(stage()).unwrap(), other);
            }
        }
        assert_eq!(publish(&pkg, &stage()), Err(BLOCKED));
        assert_eq!(fs::read(stage()).unwrap(), b"");
        fs::remove_file(stage()).unwrap();
        pkg.bytes[0] ^= 1;
        assert!(prepare(&pkg).is_err() && !stage().exists());
        pkg.bytes[0] ^= 1;
        drop(prepare(&pkg).unwrap());
        {
            let busy = fs::OpenOptions::new().read(true).share_mode(0).open(stage()).unwrap();
            assert!(matches!(prepare(&pkg), Err(FAILED)));
            drop(busy);
        }
        for _ in 0..2 {
            let lock = prepare(&pkg).unwrap();
            assert_eq!(fs::read(stage()).unwrap(), pkg.bytes);
            assert!(fs::write(stage(), b"changed").is_err());
            assert!(fs::remove_file(stage()).is_err());
            drop(lock);
        }
        let other = Package {
            version: "2099.01.01.0000".into(), notes: String::new(),
            bytes: b"later build".to_vec(), hash: digest(b"later build").unwrap(),
        };
        assert!(matches!(prepare(&other), Err(BLOCKED)));
        assert_eq!(fs::read(stage()).unwrap(), pkg.bytes);
        fs::rename(stage(), location().join("backup")).unwrap();
        drop(prepare(&other).unwrap());
        assert_eq!(fs::read(stage()).unwrap(), other.bytes);
        assert_eq!(fs::read(location().join("backup")).unwrap(), pkg.bytes);
        assert_eq!(fs::read(&stale).unwrap(), b"partial");
        assert_eq!(fs::read(profile.join("sentinel")).unwrap(), b"keep");
        assert_eq!(fs::read(exe()).unwrap(), b"installed");
        println!("PASS no-clobber staging, bad hash, stale temp, retry, launch lock and profile");

        let file = location().join(CHECK_FILE);
        fs::create_dir(&file).unwrap();
        next_check(false, Some(true));
        let (at, due, _, unsaved) = TIMING.get();
        assert_eq!((due, unsaved), (at + 604800, 1));
        fs::remove_dir(&file).unwrap();
        let old = format!("{VERSION} ok {}", at - 1000);
        fs::write(&file, &old).unwrap();
        let lock = fs::OpenOptions::new().read(true).share_mode(1).open(&file).unwrap();
        next_check(false, Some(false));
        let (attempt, retry, _, unsaved) = TIMING.get();
        assert_eq!((retry, unsaved), (attempt + 3600, 1));
        assert_eq!(next_check(false, None), retry);
        assert_eq!(fs::read_to_string(&file).unwrap(), old);
        forget_check();
        assert_eq!(TIMING.get(), (0, 0, 0, 1));
        assert!(next_check(false, None) <= clock());
        assert_eq!(TIMING.get().3, 1);
        assert_eq!(fs::read_to_string(&file).unwrap(), old);
        drop(lock);
        forget_check();
        assert!(!file.exists());
        forget_check();
        assert_eq!(TIMING.get(), (0, 0, 0, 0));
        let saved = next_check(false, Some(true));
        assert_eq!(TIMING.get().3, 0);
        assert_eq!(std::thread::spawn(|| next_check(true, None)).join().unwrap(), saved);
        assert_eq!(TIMING.get().1, TIMING.get().0 + 604800);
        fs::remove_dir_all(location()).unwrap();
        println!("PASS denied schedule writes, older weekly record, session retry and restart");
    }
    pub fn test() {
        recovery();
        let at = 1_800_000_000;
        let good = format!("{VERSION} ok {at}");
        let retry = format!("{VERSION} retry {at}");
        for weekly in [false, true] {
            let seconds = if weekly { 604800 } else { 86400 };
            assert_eq!(schedule(&good, at, weekly, false), (at, at + seconds, false));
            assert_eq!(schedule(&good, at + 500, weekly, true).1, at + seconds);
            assert_eq!(schedule(&good, at + seconds, weekly, true).1, at + seconds + 45);
            assert_eq!(schedule(&retry, at + 300, weekly, true), (at, at + 3600, true));
            assert_eq!(schedule(&retry, at + 3700, weekly, false).1, at + 3700);
            assert_eq!(schedule(&good, at - 5, weekly, true), (0, at + 40, false));
            for bad in ["", "2000.01.01.0000 ok 1800000000", "bad record"] {
                assert_eq!(schedule(bad, at, weekly, true), (0, at + 45, false));
            }
        }
        assert_eq!(schedule(&good, at + 90000, false, false).1, at + 90000);
        assert_eq!(schedule(&good, at + 90000, true, false).1, at + 604800);
        println!("PASS daily, weekly, restart, overdue, failed check, clock rollback, interval changes");
        let release = fs::read_to_string("release-name.txt").unwrap();
        let expected = fs::read(release.trim()).unwrap();
        let raw = fs::read("zeph-update-v1.bin").unwrap();
        let (version, hash) = manifest(&raw).unwrap();
        assert_eq!(version, VERSION);
        assert_eq!(hash, digest(&expected).unwrap());
        let old = "2000.01.01.0000";
        assert_eq!(
            offer(old, |p, _| {
                assert!(p.ends_with(".bin"));
                Ok(raw.clone())
            })
            .unwrap()
            .unwrap()
            .0,
            version
        );
        let signed = fs::read("zeph-notes-v1.bin").unwrap();
        let text = fs::read_to_string("whats-new.txt").unwrap().lines().collect::<Vec<_>>().join("\n");
        assert_eq!(notes(&signed, version, hash).unwrap(), text);
        assert!(notes(&signed, old, hash).is_err());
        assert!(notes(&signed, version, &"0".repeat(64)).is_err());
        assert!(notes(&raw, version, hash).is_err());
        assert!(manifest(&signed).is_err());
        let mock = |path: &str, cap: usize| {
            if path.ends_with("zeph-notes-v1.bin") {
                assert_eq!(path, format!("{ROOT}/download/v{version}/zeph-notes-v1.bin"));
                assert_eq!(cap, 1024);
                Ok(signed.clone())
            } else if path.ends_with("zeph-update-v1.bin") {
                assert_eq!(cap, 1024);
                Ok(raw.clone())
            } else {
                assert_eq!(
                    path,
                    format!("{ROOT}/download/v{version}/{}", release.trim())
                );
                Ok(expected.clone())
            }
        };
        assert_eq!(
            fetch(old, true, mock).unwrap().unwrap().bytes.len(),
            expected.len()
        );
        let manual = fetch(old, false, |path, cap| {
            assert!(!path.ends_with(".exe"));
            mock(path, cap)
        }).unwrap().unwrap();
        assert_eq!(manual.notes, text);
        assert!(manual.bytes.is_empty());
        assert!(package(manual, mock).unwrap().bytes == expected);
        let mut bad = signed.clone();
        bad[120] ^= 1;
        for missing in [Err(NETWORK), Ok(bad), Ok(vec![0; 1025]), Ok(raw.clone())] {
            let pkg = fetch(old, true, |path, cap| {
                if path.ends_with("zeph-notes-v1.bin") { missing.clone() } else { mock(path, cap) }
            }).unwrap().unwrap();
            assert!(pkg.bytes == expected && pkg.notes.is_empty());
        }
        println!("PASS version-bound signed notes, manual and automatic offers, optional notes fallback");
        for current in [VERSION, "9999.12.31.2359"] {
            assert!(fetch(current, true, |p, c| {
                assert!(p.ends_with(".bin"));
                mock(p, c)
            })
            .unwrap()
            .is_none());
        }
        for i in [0, 17, raw.len() - 1] {
            let mut bad = raw.clone();
            bad[i] ^= 1;
            assert!(fetch(old, true, |_, _| Ok(bad.clone())).is_err());
        }
        assert!(manifest(&raw[..raw.len() - 1]).is_err());
        assert!(manifest(&[0; 1025]).is_err());
        assert!(digest(&vec![0; LIMIT + 1]).is_err());
        assert!(fetch(old, true, |p, c| {
            let mut data = mock(p, c)?;
            if p.ends_with(".exe") {
                data[0] ^= 1;
            }
            Ok(data)
        })
        .is_err());
        assert!(fetch(old, true, |_, _| Err(NETWORK)).is_err());
        for v in [
            "2026.02.29.1234",
            "2026.12.31.2400",
            "2026.12.31.0060",
            "2026.12.31.000",
            "2026.12.31.00/a",
        ] {
            assert!(!valid(v));
        }
        assert!(valid("2028.02.29.2359"));
        println!("PASS {version}: package, paths, signature, hash, limits, bad dates, offline, same/older release");
        if env::args().any(|a| a == "--live") {
            let latest = fetch(old, true, get).unwrap().unwrap();
            assert_eq!(latest.version, VERSION);
            assert!(latest.bytes == expected);
            assert_eq!(latest.notes, text);
            assert!(fetch(VERSION, true, get).unwrap().is_none());
            println!("PASS live GitHub: exact installer bytes for an older version, current version skips installer");
        }
    }
}
fn main() {
    updates::test()
}
