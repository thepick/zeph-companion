use super::*;
use std::cell::RefCell;
use std::os::windows::fs::OpenOptionsExt;
use std::sync::mpsc::{sync_channel, Receiver, SyncSender, TryRecvError};
const CHUNK: usize = 4 * 1024 * 1024;
type Packet = (Vec<u8>, String);
struct Transfer {
    tx: SyncSender<()>,
    rx: Receiver<Res<Packet>>,
    waiting: bool,
}
thread_local! {static CURRENT:RefCell<Option<Transfer>>=RefCell::new(None);}
extern "C" {
    fn begin_files() -> u32;
    fn push_chunk(bytes: *const u8, len: usize, metadata: W) -> i32;
    fn cancel_files();
}
fn read_batch(
    batch: String,
    id: u32,
    permit: Receiver<()>,
    out: &SyncSender<Res<Packet>>,
) -> Res<()> {
    let mut files = Vec::new();
    for path in batch.split('\0') {
        let f = fs::OpenOptions::new()
            .read(true)
            .share_mode(1)
            .open(path)
            .map_err(|_| {
                "Close any editor writing to the files and check that they are available."
            })?;
        let meta = f
            .metadata()
            .map_err(|_| "Couldn’t check a selected file.")?;
        if !meta.is_file() || meta.len() > 1024 * 1024 * 1024 {
            return Err(
                "Select files up to 1 GB each. Your Zeph plan may have a lower limit.".into(),
            );
        }
        let name = Path::new(path)
            .file_name()
            .and_then(|n| n.to_str())
            .ok_or("Unsupported filename.")?;
        if name.contains(['"', '\\']) || name.chars().any(|c| c.is_control()) {
            return Err("Unsupported filename.".into());
        }
        files.push((f, name.to_owned(), meta.len()));
    }
    let count = files.len();
    let mut seq = 0;
    for (index, (mut f, name, size)) in files.into_iter().enumerate() {
        let mut offset = 0;
        loop {
            if permit.recv().is_err() {
                return Ok(());
            }
            let n = (size - offset).min(CHUNK as u64) as usize;
            let mut bytes = vec![0; n];
            f.read_exact(&mut bytes)
                .map_err(|_| "A selected file could not be read. Try again.")?;
            if offset + n as u64 == size && f.metadata().map(|m| m.len()).ok() != Some(size) {
                return Err("A selected file changed. Select the files again.".into());
            }
            let expires = std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap_or_default()
                .as_millis()
                + 15000;
            let json = format!(
                r#"{{"id":{id},"seq":{seq},"index":{index},"count":{count},"size":{size},"name":"{name}","offset":{offset},"length":{n},"expires":{expires}}}"#
            );
            if out.send(Ok((bytes, json))).is_err() {
                return Ok(());
            }
            seq += 1;
            offset += n as u64;
            if offset == size {
                break;
            }
        }
    }
    Ok(())
}
pub fn start(batch: String) {
    let id = unsafe { begin_files() };
    let (tx, permit) = sync_channel(1);
    let (out, rx) = sync_channel(1);
    thread::spawn(move || {
        if let Err(e) = read_batch(batch, id, permit, &out) {
            let _ = out.send(Err(e));
        }
    });
    CURRENT.set(Some(Transfer {
        tx,
        rx,
        waiting: false,
    }));
    next()
}
pub fn next() {
    CURRENT.with_borrow_mut(|x| {
        if let Some(t) = x {
            if !t.waiting && t.tx.try_send(()).is_ok() {
                t.waiting = true
            }
        }
    })
}
pub fn poll() -> Res<bool> {
    let packet = CURRENT.with_borrow_mut(|x| {
        let t = x.as_mut()?;
        if !t.waiting {
            return None;
        }
        let result = match t.rx.try_recv() {
            Ok(v) => v,
            Err(TryRecvError::Empty) => return None,
            Err(_) => Err("Couldn’t read the selection.".into()),
        };
        t.waiting = false;
        Some(result)
    });
    let Some(result) = packet else {
        return Ok(false);
    };
    let (bytes, json) = result?;
    if unsafe { push_chunk(bytes.as_ptr(), bytes.len(), wide(&json).as_ptr()) } < 0 {
        return Err("Couldn’t attach files. Return to your Zeph inbox and try again.".into());
    }
    Ok(true)
}
pub fn stop() {
    CURRENT.take();
    unsafe { cancel_files() }
}
