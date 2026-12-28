# Use only the isolated QA install and a private TEMP location.
from pathlib import Path
exec(Path("trial.py").read_text(encoding="utf8").split("setup=sp.Popen")[0])
import tempfile
verb=r'Classes\*\shell\ZephCompanion.Desktop.Send'
un=r'Microsoft\Windows\CurrentVersion\Uninstall\ZephCompanionDesktop'
tray=r'Control Panel\NotifyIconSettings'
def put(k,n,v):
 with winreg.CreateKey(winreg.HKEY_CURRENT_USER,key+'\\'+k) as r:
  winreg.SetValueEx(r,n,0,winreg.REG_SZ,v)
def exists(k):
 try:
  with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key+'\\'+k):return True
 except FileNotFoundError:return False
def dialog_of_worker():
 candidates=[]
 def cb(h,_):
  if w.GetClassName(h)!='#32770' or w.GetWindowText(h)!=name:return
  pid=win32process.GetWindowThreadProcessId(h)[1]
  if pid==uninstaller.pid:candidates.append(h);return
  import win32api
  handle=win32api.OpenProcess(0x410,False,pid)
  try:
   p=Path(win32process.GetModuleFileNameEx(handle,0))
   if p.parent==base and p.name.startswith('Zeph-Remove-'):candidates.append(h)
  finally:handle.Close()
 w.EnumWindows(cb,None)
 return candidates[0] if candidates else None
def helpers():return set(base.glob('Zeph-Remove-*.exe'))-before
before=set(base.glob('Zeph-Remove-*.exe'))
run('--trial-install');run('--trial-link')
profile=root/'Profile';profile.mkdir();(profile/'local-state').write_text('sample')
(root/'new-file.1234.tmp').write_bytes(b'9')
(root/'update-check').write_bytes(b'last check')
(root/'update-check.1234.tmp').write_bytes(b'partial')
(root/'Zeph.4567.tmp').write_bytes(b'incomplete')
cls=reg(verb+r'\DropTarget','CLSID')
put(tray+r'\100','ExecutablePath',str(app))
put(tray+r'\101','ExecutablePath',str(app)+'-other')
env=dict(os.environ,TMP=str(base),TEMP=str(base))
for answer in [7,6]:
 uninstaller=sp.Popen([app,'--uninstall'],env=env)
 h=wait(dialog_of_worker)
 assert w.GetDlgItem(h,6) and w.GetDlgItem(h,7)
 signal(h,answer)
 assert uninstaller.wait(10)==0
 if answer==7:
  wait(lambda:not helpers(),8)
  assert app.exists() and (profile/'local-state').exists() and reg(un,'DisplayName')
  print('Cancel leaves sign-in and installation intact, no temporary EXE',flush=True)
 else:
  wait(lambda:not root.exists(),25)
  wait(lambda:not helpers(),10)
  assert not reg(runkey,name)
  for k in [un,host,verb,'Classes\\CLSID\\'+cls,tray+r'\100']:assert not exists(k),k
  assert reg(tray+r'\101','ExecutablePath')==str(app)+'-other'
  winreg.DeleteKey(winreg.HKEY_CURRENT_USER,key+'\\'+tray+r'\101')
  print('Confirmed uninstall cleared all owned files, profile, temp EXE, registration keys and exact tray entry',flush=True)

