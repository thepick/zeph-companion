# Isolated QA build only. The release build omits all simulation commands.
from pathlib import Path
import os,sys,subprocess as sp,time,struct,json,winreg,ctypes
import win32gui as w,win32process,win32ui
from PIL import Image
ctypes.windll.user32.SetProcessDPIAware()
base=Path(__file__).resolve().parent
os.chdir(base)
root=base/'Trial'
qa=base/'QA.exe'
app=root/'Zeph.exe'
key=r'Software\ZephStandaloneQA'
def reg(k,n):
 try:
  with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key+'\\'+k) as r:return winreg.QueryValueEx(r,n)[0]
 except FileNotFoundError:return None
def run(*args):
 p=sp.run([qa,*args],timeout=25)
 assert not p.returncode,Path('trial-error.txt').read_text()
def wait(f,sec=12):
 for i in range(sec*10):
  v=f()
  if v:return v
  time.sleep(.1)
 raise RuntimeError('Timeout '+repr(f))
def window(pid):
 targets=[]
 def check(h,_):
  try:
   if win32process.GetWindowThreadProcessId(h)[1]==pid and w.GetClassName(h)=='#32770':targets.append(h)
  except w.error as exc:
   if exc.winerror!=1400:raise  # A transient window may close during enumeration.
 w.EnumWindows(check,None)
 return targets[0] if targets else None
def capture(h,name):
 time.sleep(.55)
 x,y,r,b=w.GetWindowRect(h)
 dc=w.GetWindowDC(h);a=win32ui.CreateDCFromHandle(dc);m=a.CreateCompatibleDC()
 bmp=win32ui.CreateBitmap();bmp.CreateCompatibleBitmap(a,r-x,b-y);m.SelectObject(bmp)
 ctypes.windll.user32.PrintWindow(h,m.GetSafeHdc(),2)
 im=Image.frombuffer('RGB',(r-x,b-y),bmp.GetBitmapBits(True),'raw','BGRX',0,1)
 im.thumbnail((950,800));im.save(name+'.png')
 m.DeleteDC();a.DeleteDC();w.ReleaseDC(h,dc);w.DeleteObject(bmp.GetHandle())
def getwindow():return w.FindWindow('ZephCompanion.QA2',None)
def signal(h,n):w.PostMessage(h,273,n,0)
def frame(p):
 n=struct.unpack('<I',p.stdout.read(4))[0];return json.loads(p.stdout.read(n))
runkey=r'Microsoft\Windows\CurrentVersion\Run'
host=r'Mozilla\NativeMessagingHosts\local.zeph.status'
name='Zeph Companion Desktop'
assert not getwindow() and not root.exists()
setup=sp.Popen([qa,'--trial-setup'])
h=wait(lambda:window(setup.pid))
capture(h,'setup-preview');w.PostMessage(h,16,0,0);assert setup.wait(6)==0
assert not root.exists()
print('Setup cancel clean',flush=True)
run('--trial-install')
verb=r'Classes\*\shell\ZephCompanion.Desktop.Send'
assert reg(verb,'')=='Send to Zeph' and reg(verb,'MultiSelectModel')=='Player'
cls=reg(verb+r'\DropTarget','CLSID')
server='Classes\\CLSID\\'+cls+'\\LocalServer32'
assert reg(server,'')==f'"{app}" --drop'
assert (root/'Trial.lnk').exists() and app.read_bytes()==qa.read_bytes()
assert reg(runkey,name)==f'"{app}" --startup'
assert not reg(host,'')
(root/'Zeph-Companion.xpi').unlink()
run('--trial-install')
assert (root/'Zeph-Companion.xpi').read_bytes()==Path('Zeph-Companion.xpi').read_bytes()
run('--trial-link')
assert reg(host,'')==str(root/'status.json')
assert json.loads((root/'status.json').read_text())['path']==str(app)
print('Install, shortcut, startup, repair and optional registration OK',flush=True)
z=sp.Popen([app,root/'status.json','zeph-companion@thepick.local'],stdin=sp.PIPE,stdout=sp.PIPE)
z.stdin.write(b'\x07\0\0\0"watch"');z.stdin.flush()
assert frame(z)==False and frame(z)==0
p=sp.Popen([app,'--startup'])
h=wait(getwindow)
wait(lambda:'Sign in to receive' in w.GetWindowText(h),35)
print('Live WebView2 login page',w.GetWindowText(h),flush=True)
assert not w.IsWindowVisible(h)
signal(h,71)
wait(lambda:(root/'new-file').exists())
assert frame(z)==True and frame(z)==1
w.PostMessage(h,0x8001,3,4)
wait(lambda:(root/'new-file').read_text()=='5')
assert frame(z)==True and frame(z)==5
print('Counted 1 + 4 files and delivered numeric and legacy badges',flush=True)
print('Simulated file while hidden reached browser badge',flush=True)
assert sp.run([app,'--open'],timeout=8).returncode==0
wait(lambda:w.IsWindowVisible(h))
assert h==getwindow() and (root/'new-file').exists()
capture(h,'login-preview')
w.PostMessage(h,16,0,0)
wait(lambda:not w.IsWindowVisible(h))
w.PostMessage(h,0x8002,1,0x202)
wait(lambda:w.IsWindowVisible(h))
w.ShowWindow(h,6)
wait(lambda:not w.IsWindowVisible(h))
w.PostMessage(h,0x8002,1,0x202)
wait(lambda:w.IsWindowVisible(h) and not w.IsIconic(h))
print('Single instance, close, minimize and tray restore OK',flush=True)
signal(h,73)
wait(lambda:'Inbox open' in w.GetWindowText(h))
if w.GetForegroundWindow()!=h:
 print('Foreground not granted by Windows, checking badge after foreground',flush=True)
 try:w.SetForegroundWindow(h)
 except Exception:pass
w.PostMessage(h,0x113,1,0)
if w.GetForegroundWindow()!=h:
 print('Waiting for real foreground focus on the isolated QA inbox.',flush=True)
wait(lambda:not (root/'new-file').exists(),65)
assert frame(z)==False and frame(z)==0
print('Badge cleared after viewing simulated inbox',flush=True)
import tempfile
with tempfile.TemporaryDirectory(dir=base) as folder:
 files=[Path(folder)/n for n in ['A & B.txt','ภาษาไทย.txt',"It's a test.txt",'one#two.md','100% + (5).csv','too many.txt']]
 for f in files:f.write_text('sample '+f.name,encoding='utf8')
 for marker in ['trial-drop.txt','trial-staged.txt','trial-share-error.txt','trial-error.txt']:Path(marker).unlink(missing_ok=True)
 assert sp.run([app,'--share',*files],timeout=10).returncode!=0
 assert 'up to five' in Path('trial-error.txt').read_text()
 assert sp.run([app,'--share',folder],timeout=10).returncode!=0
 signal(h,2)
 wait(lambda:not w.IsWindowVisible(h))
 assert sp.run([app,'--share',*files[:5]],timeout=10).returncode==0
 wait(lambda:Path('trial-drop.txt').exists() and Path('trial-staged.txt').exists())
 assert Path('trial-drop.txt').read_text()=='5'
 wait(lambda:'Files attached and ready to send' in w.GetWindowText(h))
 assert w.IsWindowVisible(h) and not w.IsIconic(h)
 time.sleep(.3)
 assert not w.GetWindowLong(h,-20)&8, 'Draft left permanently on top'
 assert sp.run([app,'--share',files[0]],timeout=10).returncode==0
 wait(lambda:Path('trial-share-error.txt').exists())
 assert 'Nothing was replaced' in Path('trial-share-error.txt').read_text()
 print('Verified file names and bytes in one five-file drop, six rejected, folder rejected, existing draft preserved',flush=True)
signal(h,4);wait(lambda:not reg(runkey,name))
signal(h,4);wait(lambda:reg(runkey,name))
signal(h,9);assert p.wait(12)==0
assert not getwindow()
p=sp.Popen([app,'--startup']);h=wait(getwindow)
wait(lambda:'Sign in to receive' in w.GetWindowText(h),30)
assert not w.IsWindowVisible(h)
print('Restarted hidden using same profile',flush=True)
def silent_update(visible):
 old_pid=win32process.GetWindowThreadProcessId(getwindow())[1]
 setup=sp.Popen([qa])
 deadline=time.monotonic()+25
 while setup.poll() is None:
  assert time.monotonic()<deadline, 'Update stalled'
  dialog=window(setup.pid)
  if dialog:
   w.PostMessage(dialog,16,0,0)
   setup.wait(6)
   raise AssertionError('Unexpected setup question during update')
  time.sleep(.05)
 assert setup.returncode==0 and not (root/'stop').exists()
 h=wait(getwindow)
 assert win32process.GetWindowThreadProcessId(h)[1]!=old_pid
 wait(lambda:'Sign in to receive' in w.GetWindowText(h),35)
 assert bool(w.IsWindowVisible(h))==visible
 assert app.read_bytes()==qa.read_bytes()
 return h
signal(h,4);wait(lambda:not reg(runkey,name))
marker=root/'Profile'/'qa-preserve.txt'
marker.write_text('keep this')
h=silent_update(False)
assert p.wait(8)==0 and z.wait(8)==0 and not reg(runkey,name)
assert marker.read_text()=='keep this'
signal(h,4);wait(lambda:reg(runkey,name))
w.PostMessage(h,0x8002,1,0x202)
wait(lambda:w.IsWindowVisible(h))
h=silent_update(True)
assert reg(runkey,name) and marker.read_text()=='keep this'
print('Silent tray and visible updates, browser disconnect, profile and startup on/off OK',flush=True)
(root/'untouched.txt').write_text('preserve')
(root/'user.456.tmp').write_text('preserve')
run('--trial-remove')
assert z.wait(timeout=8)==0 and p.wait(timeout=8)==0
assert not reg(runkey,name) and not reg(host,'') and not getwindow()
assert not reg(verb,'') and not reg(server,'') and not reg(verb+r'\DropTarget','CLSID')
assert set(root.iterdir())=={root/'untouched.txt',root/'user.456.tmp'}
(root/'user.456.tmp').unlink()
(root/'untouched.txt').unlink();root.rmdir()
print('Removal, native host disconnect and unrelated file preservation OK',flush=True)
