// Standalone console check. Uses the production parser, WinHTTP and Windows CNG.
// No UI, execution or installation of the downloaded bytes.
#![allow(dead_code)]
use std::{
    env, fs,
    io::{self, Read, Write},
    path::{Path, PathBuf},
    process::Command,
    thread,
    time::Duration,
};
type W = *const u16;
fn wide(s: &str) -> Vec<u16> {
    s.encode_utf16().chain(Some(0)).collect()
}
fn location() -> PathBuf {
    panic!("No installation during verification")
}
fn exe() -> PathBuf {
    panic!("No installation during verification")
}
mod install {
    pub fn save(_: &std::path::Path, _: &[u8]) -> Result<(), String> {
        panic!("No installation during verification")
    }
}
mod updates {
    include!("updates.rs");
    pub fn test() {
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
        let mock = |path: &str, cap: usize| {
            if path.ends_with(".bin") {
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
            fetch(old, mock).unwrap().unwrap().bytes.len(),
            expected.len()
        );
        for current in [VERSION, "9999.12.31.2359"] {
            assert!(fetch(current, |p, c| {
                assert!(p.ends_with(".bin"));
                mock(p, c)
            })
            .unwrap()
            .is_none());
        }
        for i in [0, 17, raw.len() - 1] {
            let mut bad = raw.clone();
            bad[i] ^= 1;
            assert!(fetch(old, |_, _| Ok(bad.clone())).is_err());
        }
        assert!(manifest(&raw[..raw.len() - 1]).is_err());
        assert!(manifest(&[0; 1025]).is_err());
        assert!(digest(&vec![0; LIMIT + 1]).is_err());
        assert!(fetch(old, |p, c| {
            let mut data = mock(p, c)?;
            if p.ends_with(".exe") {
                data[0] ^= 1;
            }
            Ok(data)
        })
        .is_err());
        assert!(fetch(old, |_, _| Err(NETWORK)).is_err());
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
            let latest = fetch(old, get).unwrap().unwrap();
            assert_eq!(latest.version, VERSION);
            assert!(latest.bytes == expected);
            assert!(fetch(VERSION, get).unwrap().is_none());
            println!("PASS live GitHub: exact installer bytes for an older version, current version skips installer");
        }
    }
}
fn main() {
    updates::test()
}
