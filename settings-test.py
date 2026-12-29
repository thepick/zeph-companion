from pathlib import Path
exec(Path("trial.py").read_text(encoding="utf8").split("setup=sp.Popen")[0])
import win32con
def checks(h):
 assert ctypes.windll.user32.GetMenuItemID(w.GetMenu(h),1)==13
 return [bool(reg(runkey,name)),(root/'open-at-sign-in').exists(),not (root/'open-at-sign-in').exists()]
def launch(arg,expected):
 p=sp.Popen([app,arg])
 h=wait(getwindow)
 wait(lambda:'Sign in' in w.GetWindowText(h),40)
 assert bool(w.IsWindowVisible(h))==expected
 return h,p
def stop(h,p):
 signal(h,9);assert p.wait(12)==0
run('--trial-install')
try:
 downloads=base/f'qa-downloads-{os.getpid()}'
 downloads.mkdir()
 prefs=root/'preferences.bin'
 prefs.write_text(f"folder={downloads}\nalerts=0\n",encoding='utf-16-le',newline='\n')
 h,p=launch('--startup',False)
 signal(h,13)
 panel=wait(lambda:w.FindWindow("ZephCompanion.Settings",None))
 time.sleep(2)
 signal(h,74)
 wait(lambda:'front=0' in prefs.read_text(encoding='utf-16-le') and (root/'menu-disabled').exists())
 server=r'Classes\CLSID\{0abc4f43-32bb-4479-a97a-f8b5f4618022}\LocalServer32'
 assert not reg(server,'')
 # Deny replacement of the preferences file without changing its contents.
 import win32file
 signal(h,4)
 wait(lambda:not reg(runkey,name))
 before=prefs.read_bytes()
 lock=win32file.CreateFile(str(prefs),win32file.GENERIC_READ,win32file.FILE_SHARE_READ,
                          None,win32file.OPEN_EXISTING,0,None)
 try:
  signal(h,84)
  confirm=wait(lambda:window(p.pid))
  assert 'Reset Zeph' in w.GetWindowText(confirm)
  w.PostMessage(confirm,273,6,0)
  wait(lambda:not w.IsWindow(confirm))
  stop(h,p)
 finally:
  lock.Close()
 h,p=launch('--startup',False)
 assert prefs.read_bytes()==before and not reg(runkey,name)
 assert (root/'menu-disabled').exists() and not reg(server,'')
 print('Blocked reset left startup, Explorer and preferences unchanged')
 signal(h,4)
 wait(lambda:reg(runkey,name))
 signal(h,13)
 panel=wait(lambda:w.FindWindow("ZephCompanion.Settings",None))
 time.sleep(2)
 signal(h,74)
 wait(lambda:reg(server,'') and 'front=1' in prefs.read_text(encoding='utf-16-le'))
 signal(h,75)
 f=downloads/'zeph-fixture.txt'
 wait(lambda:f.exists() and f.read_bytes()==b'test data',60)
 f.write_text('keep me')
 signal(h,75)
 f2=downloads/'zeph-fixture (1).txt'
 # WebView2 can require permission for a second synthetic download.
 # Only answer a prompt owned by this disposable QA process.
 def second_download():
  if f2.exists():return True
  prompt=w.FindWindow('ZephCompanion.DownloadPermission',None)
  if prompt and win32process.GetWindowThreadProcessId(prompt)[1]==p.pid:
   button=w.GetDlgItem(prompt,102)
   if not w.IsWindowEnabled(button):return False
   w.SendMessage(button,0xF5,0,0)
   return True
 wait(second_download,20)
 wait(lambda:f2.exists() and f2.read_bytes()==b'test data',60)
 assert f.read_text()=='keep me'
 signal(h,76)
 wait(lambda:'rename=0' in prefs.read_text(encoding='utf-16-le'))
 signal(h,75)
 time.sleep(2)
 assert f.read_text()=='keep me' and len(list(downloads.iterdir()))==2
 print('Settings window, menu toggle, downloads and duplicate protection OK',flush=True)
 w.PostMessage(panel,16,0,0)
 assert checks(h)==[True,False,True],checks(h)
 signal(h,11);wait(lambda:checks(h)==[True,True,False])
 assert not w.IsWindowVisible(h)
 signal(h,4);wait(lambda:not reg(runkey,name))
 assert checks(h)==[False,True,False]
 stop(h,p)
 h,p=launch('--open',True)
 assert 'rename=0' in prefs.read_text(encoding='utf-16-le')
 assert checks(h)==[False,True,False]
 signal(h,4);wait(lambda:reg(runkey,name))
 assert reg(runkey,name)==f'"{app}" --startup'
 stop(h,p)
 h,p=launch('--startup',True)
 assert checks(h)==[True,True,False]
 stop(h,p)
 h,p=launch('--tray',False)
 assert checks(h)==[True,True,False]
 sp.run([qa],timeout=32,check=True)
 assert p.wait(5)==0
 h=wait(getwindow)
 assert not w.IsWindowVisible(h) and checks(h)==[True,True,False]
 signal(h,12);wait(lambda:checks(h)==[True,False,True])
 signal(h,9);wait(lambda:not getwindow())
 time.sleep(.35)
 h,p=launch('--startup',False)
 signal(h,11);wait(lambda:checks(h)==[True,True,False])
 print('Start toggle, modes, explicit launch, disabled persistence and hidden repair passed',flush=True)
finally:
 run('--trial-remove')
 for fixture in downloads.glob('zeph-fixture*.txt'):
  if fixture.read_bytes() in (b'test data',b'keep me'):fixture.unlink()
 downloads.rmdir()
assert not root.exists() and not reg(runkey,name)
print('Removed startup value and preference',flush=True)
