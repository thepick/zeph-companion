"""Exercise the first-run options against the isolated QA Windows app only."""
from pathlib import Path
exec(Path('trial.py').read_text(encoding='utf8').split('setup=sp.Popen')[0])
def expected_browser():
 def installed(rel):
  return any((Path(os.environ[key])/prefix/rel).is_file() for key in ('ProgramFiles','ProgramFiles(x86)','LOCALAPPDATA') if key in os.environ for prefix in ('','Programs'))
 zen=installed(r'Zen Browser\zen.exe')
 firefox=installed(r'Mozilla Firefox\firefox.exe')
 if zen and firefox:
  buf=ctypes.create_unicode_buffer(32768)
  size=ctypes.c_uint(len(buf))
  hr=ctypes.windll.shlwapi.AssocQueryStringW(0x1000,2,'https','open',buf,ctypes.byref(size))
  if hr==0 and Path(buf.value).name.lower()=='zen.exe':return 'zen.exe'
 if firefox:return 'firefox.exe'
 if zen:return 'zen.exe'
 return 'manual'

flag=base/'trial-browser.txt'
def setup(choice=None,cancel=False,autostart=True,updates=True):
 assert not root.exists() and not getwindow() and not reg(host,'')
 flag.unlink(missing_ok=True)
 proc=sp.Popen([qa])
 dialog=wait(lambda:window(proc.pid))
 wait(lambda:w.IsWindowVisible(dialog) and w.IsWindowEnabled(dialog))
 radios={}
 def identify(h,_):
  label=w.GetWindowText(h)
  if label.startswith('Desktop app'):radios[label]=h
 w.EnumChildWindows(dialog,identify,None)
 assert list(radios)==['Desktop app only','Desktop app + Firefox / Zen add-on'],radios
 def checked():
  return [w.SendMessage(h,240,0,0) for h in radios.values()]
 wait(lambda:checked()==[1,0])
 policy=w.GetDlgItem(dialog,205)
 assert w.GetWindowLong(policy,-16)&0x800 # read only
 buf=ctypes.create_unicode_buffer(8192)
 ctypes.windll.user32.SendMessageW(ctypes.c_void_p(policy),13,len(buf),buf)
 assert buf.value.replace('\r\n','\n')==Path('DESKTOP-PRIVACY.txt').read_text(encoding='utf8')
 update=w.GetDlgItem(dialog,204)
 assert w.SendMessage(update,240,0,0)==1
 if not updates:w.SendMessage(update,0xF5,0,0)
 assert bool(w.SendMessage(update,240,0,0))==updates
 if choice:
  w.SendMessage(w.GetDlgItem(dialog,choice),0xF5,0,0)
  wait(lambda:checked()==[0,1])
 if not autostart:w.SendMessage(w.GetDlgItem(dialog,203),0xF5,0,0)
 assert checked()==([0,1] if choice else [1,0])
 print('Confirmed selected radio buttons before submit:',checked(),flush=True)
 assert bool(w.SendMessage(w.GetDlgItem(dialog,203),240,0,0))==autostart
 capture(dialog,'setup-addon' if choice else 'setup-default')
 w.PostMessage(dialog,16 if cancel else 273,0 if cancel else 1,0)
 assert proc.wait(48)==0
 if cancel:
  assert not root.exists() and not reg(host,'') and not flag.exists()
  print('Cancel after opting in left no app or browser registration',flush=True)
  return
 assert bool(reg(runkey,name))==autostart
 h=wait(getwindow)
 def check_updates():
  prefs=root/'preferences.bin'
  values=dict(line.split('=',1) for line in prefs.read_text('utf-16-le').splitlines()) if prefs.exists() else {}
  assert values.get('updates','1')==str(int(updates))
 check_updates()
 assert w.IsWindowVisible(h)
 assert (root/'Zeph-Companion.xpi').read_bytes()==Path('Zeph-Companion.xpi').read_bytes()
 if choice is None:
  assert not reg(host,'') and not (root/'status.json').exists() and not flag.exists()
  print('Desktop only by default, no browser request or registration',flush=True)
 else:
  assert reg(host,'')==str(root/'status.json'), ('host not registered',w.GetWindowText(h))
  wait(flag.exists)
  assert flag.read_text()==expected_browser(),(flag.read_text(),expected_browser())
  assert json.loads((root/'status.json').read_text())['path']==str(app)
  print('Requested',flag.read_text(),'only. Verified installed XPI, registration and startup.',flush=True)
  flag.unlink()
  assert sp.run([qa],timeout=46).returncode==0
  assert not flag.exists() and reg(host,'')==str(root/'status.json')
  assert bool(reg(runkey,name))==autostart
  check_updates()
  print('Repair kept startup and update choices and did not prompt for the add-on again',flush=True)
  # A missing binary with an intact ownership marker is still a repair.
  signal(wait(getwindow),9)
  wait(lambda:not getwindow())
  for _ in range(50):
   try:app.unlink();break
   except PermissionError:time.sleep(.1)
  assert not app.exists()
  before=(root/'preferences.bin').read_bytes()
  repair=sp.Popen([qa])
  try:
   wait(lambda:repair.poll() is not None or window(repair.pid),46)
   assert not window(repair.pid) and repair.wait(5)==0
  finally:
   if window(repair.pid):w.PostMessage(window(repair.pid),16,0,0)
  assert app.is_file() and before==(root/'preferences.bin').read_bytes()
  assert bool(reg(runkey,name))==autostart and not flag.exists()
  print('Missing EXE repaired with unchanged preferences and no first-run prompt',flush=True)
 run('--trial-remove')
 assert not root.exists() and not reg(host,'')
assert not root.exists() and not getwindow()
try:
 setup(202,cancel=True,updates=False)
 setup(202,autostart=False,updates=False)
 setup()
 root.mkdir()
 marker=root/'installed'
 marker.write_bytes(b'Zeph Companion Desktop v2\npending updates=0')
 prefs=root/'preferences.bin'
 prefs.write_bytes(b'other preferences')
 assert sp.run([qa,'--trial-install'],timeout=30).returncode!=0
 assert prefs.read_bytes()==b'other preferences' and not app.exists()
 prefs.unlink()
 run('--trial-install')
 assert marker.read_bytes()==b'Zeph Companion Desktop v2'
 assert prefs.read_bytes()=='updates=0\n'.encode('utf-16-le')
 print('Interrupted first run recovered the update opt-out before launch',flush=True)
finally:
 if (root/'installed').exists():run('--trial-remove')
 flag.unlink(missing_ok=True)
