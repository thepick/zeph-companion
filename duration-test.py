"""Use only the QA tray and its own WebView to verify duration migration and saving."""
from pathlib import Path
exec(Path('trial.py').read_text(encoding='utf8').split('setup=sp.Popen')[0])
import win32file

def start():
 global p,h
 p=sp.Popen([app,'--tray'])
 h=wait(getwindow)
 wait(lambda:'qa:options' in w.GetWindowText(h) or 'Inbox open' in w.GetWindowText(h),45)
def stop():
 signal(h,9)
 assert p.wait(15)==0
def prefs():
 # A polling reader must not block the app's atomic file replacement.
 f=win32file.CreateFile(str(path),win32file.GENERIC_READ,win32file.FILE_SHARE_READ|
     win32file.FILE_SHARE_WRITE|win32file.FILE_SHARE_DELETE,None,win32file.OPEN_EXISTING,0,None)
 try:
  data=win32file.ReadFile(f,32768)[1].decode('utf-16-le')
 finally:f.Close()
 return dict(s.split('=',1) for s in data.splitlines() if s)
def popup():
 active=w.FindWindow('ZephCompanionNoticeWindow',None)
 return active if active and win32process.GetWindowThreadProcessId(active)[1]==p.pid else None
def timing():
 data=prefs()
 return data.get('phoneSeconds'),data.get('seconds')
def sample(command,seconds):
 signal(h,command)
 n=wait(popup)
 start=time.monotonic()
 assert ('Phone notification' in w.GetWindowText(n))==(command==91)
 wait(lambda:not w.IsWindow(n),seconds+4)
 elapsed=time.monotonic()-start
 assert seconds-.45<=elapsed<=seconds+1.2,(seconds,elapsed)
 print(f'PASS Settings sample {seconds}s measured {elapsed:.2f}s',flush=True)

run('--trial-install')
folder=root/'fixture'
path=root/'preferences.bin'
page=folder/'mirror.html'
try:
 folder.mkdir()
 page.write_text('<button data-shortcut="new">New</button><script>history.replaceState({},"","/")</script>',encoding='utf8')
 for old,extra,expected in [('3','',('3','3')),('15','',('10','15')),('0','',('10','0')),
                            ('301','phoneSeconds=-2',('5','5')),('0','phoneSeconds=00',('5','0')),
                            ('6','phoneSeconds=300',('300','6'))]:
  path.write_text(f'theme=1\nseconds={old}\nphone=1\nupdates=0\nsound=0\n{extra}\n',encoding='utf-16-le',newline='\n')
  before=path.read_bytes()
  start()
  assert path.read_bytes()==before
  w.SendMessageTimeout(h,273,77,0,2,10000)
  assert prefs()['theme']=='2',(old,extra,prefs()['theme'])
  assert timing()==expected,(timing(),expected)
  print('PASS migration',old,extra,'to',expected,flush=True)
  assert prefs()['sound']=='0' and prefs()['phone']=='1'
  if extra!='phoneSeconds=300':stop()
 print('PASS legacy timings, invalid fallback, independent custom values, no rewrite on load',flush=True)
 signal(h,13)
 wait(lambda:w.FindWindow('ZephCompanion.Settings',None))
 time.sleep(2)
 # Reject writes first, then let the same window save both settings.
 before=path.read_bytes()
 lock=win32file.CreateFile(str(path),win32file.GENERIC_READ,win32file.FILE_SHARE_READ,None,win32file.OPEN_EXISTING,0,None)
 try:
  signal(h,90);time.sleep(1)
  assert path.read_bytes()==before
 finally:lock.Close()
 signal(h,90)
 wait(lambda:timing()==('2','4'))
 sample(91,2)
 sample(92,4)
 stop();start()
 w.SendMessageTimeout(h,273,77,0,2,10000)
 assert prefs()['theme']=='1'
 assert timing()==('2','4')
 signal(h,84)
 confirm=wait(lambda:window(p.pid))
 assert 'Reset Zeph' in w.GetWindowText(confirm)
 w.PostMessage(confirm,273,6,0)
 wait(lambda:timing()==('5','5'))
 assert prefs()['phone']=='0'
 print('PASS blocked and successful saves, restart, reset to 5s and phone opt-out',flush=True)
finally:
 if 'h' in globals() and w.IsWindow(h):stop()
 if page.exists():page.unlink()
 if folder.exists():folder.rmdir()
 run('--trial-remove')
