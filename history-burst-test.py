"""Stress the real event queue. Post commands like tray actions to avoid reentrant WM_COMMAND calls."""
from pathlib import Path
exec(Path('notification-history-test.py').read_text(encoding='utf8').split("run('--trial-install')")[0])
def popups():
 handles=[]
 def visit(hwnd,_):
  try:
   if w.GetClassName(hwnd)=='ZephCompanionNoticeWindow' and win32process.GetWindowThreadProcessId(hwnd)[1]==p.pid:
    handles.append(hwnd)
  except w.error as exc:
   if exc.winerror!=1400:raise  # A popup may close during enumeration.
 w.EnumWindows(visit,None)
 return handles
run('--trial-install')
try:
 folder.mkdir()
 page.write_text(markup,encoding='utf8')
 start('history=1\nseconds=0\n')
 send(93)  # Constrain the visible stack on high-resolution displays.
 signal(h,106)
 wait(lambda:len(popups())>=204,100)
 print('PASS 204 real queued and visible popups')
 data=rows()
 assert len(data)==200 and all(r[4]=='New item' for r in data)
 signal(h,15)
 wait(lambda:not popups(),15)
 assert rows()==data
 print('PASS dismiss all preserves the newest 200 history entries')
 for _ in range(12):signal(h,79)
 wait(lambda:len(popups())==12)
 stop()
 print('PASS exit with queued popups')
finally:
 if p and p.poll() is None:
  signal(h,9)
  try:p.wait(18)
  except sp.TimeoutExpired:
   p.kill();p.wait(8)
 page.unlink(missing_ok=True)
 folder.rmdir()
 run('--trial-remove')
assert not root.exists()
