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
def setup(choice=None,cancel=False,autostart=True):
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
  print('Repair kept startup and did not prompt for the add-on again',flush=True)
 run('--trial-remove')
 assert not root.exists() and not reg(host,'')
assert not root.exists() and not getwindow()
try:
 setup(202,cancel=True)
 setup(202,autostart=False)
 setup()
finally:
 if (root/'installed').exists():run('--trial-remove')
 flag.unlink(missing_ok=True)
