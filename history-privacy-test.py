"""Failure and privacy checks in a disposable QA installation with synthetic records."""
from pathlib import Path
exec(Path('notification-history-test.py').read_text(encoding='utf8').split("run('--trial-install')")[0])
def protected(owner,content):
 plain=('ZephHistory1\n'+owner+'\n'+content).encode('utf-16-le')
 return win32crypt.CryptProtectData(plain,'Zeph Companion',None,None,None,0)
def ensure_empty():
 send(122)
 assert not any(root.glob('notification-history.*'))
def lock_file(path):
 return win32file.CreateFile(str(path),win32file.GENERIC_READ,win32file.FILE_SHARE_READ,
                             None,win32file.OPEN_EXISTING,0,None)
run('--trial-install')
try:
 folder.mkdir()
 page.write_text(markup,encoding='utf8')
 valid='1\t1\t1\tphone\tOther app\tPhone notification\t\n'
 for blob in [protected('offline-test:bob',valid),
              protected('offline-test:alice',valid+valid),
              b'x'*(2*1024*1024+1)]:
  archive.write_bytes(blob)
  start('history=1\nhistoryHours=0\n')
  ensure_empty()
  send(100)
  assert [r[4] for r in rows()]==['Files received']
  stop()
 print('PASS different owner at startup, invalid duplicate ID, oversized archive and recovery')
 marker.touch()
 start()
 ensure_empty()
 send(100)
 assert len(rows())==1
 lock=lock_file(pref)
 try:
  send(123)
  ensure_empty()
  send(100)
  ensure_empty()
 finally:lock.Close()
 stop()
 print('PASS pending deletion at restart and privacy-safe settings write failure')
 start('history=1\nhistoryNames=1\n')
 send(100)
 assert rows()[0][-1]=='Private.jpg'
 send(103,.6)
 send(124)
 ensure_empty()
 send(104,.6)
 ensure_empty()
 send(100)
 assert not rows()[0][-1]
 signal(h,84)
 dialog=wait(lambda:window(p.pid))
 assert 'Reset Zeph' in w.GetWindowText(dialog)
 w.PostMessage(dialog,273,6,0)
 wait(lambda:not archive.exists())
 ensure_empty()
 stop()
 print('PASS removing hidden previews, no resurrection, reset clears protected data')
 start('history=1\nhistoryRemember=0\n')
 send(100)
 locked(True);locked(False)
 panel=show()
 assert not uia(panel,"$n=Find-UIItem 'Delete Files received' 'Button'")
 ensure_empty()
 stop();start()
 panel=show()
 assert not uia(panel,"$n=Find-UIItem 'No notifications yet' 'Text'")
 ensure_empty()
 print('PASS verified session-only list survives lock but not exit')
finally:
 stop()
 page.unlink(missing_ok=True)
 folder.rmdir()
 run('--trial-remove')
assert not root.exists()
