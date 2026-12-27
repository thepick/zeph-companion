# Exercise WebView2's actual multiple automatic download permission in a throwaway profile.
from pathlib import Path
exec(Path('zip-test.py').read_text(encoding='utf-8-sig').split("run('--trial-install')")[0])
def ask():
 a=w.FindWindow('ZephCompanion.DownloadPermission',None)
 return a if a and win32process.GetWindowThreadProcessId(a)[1]==p.pid and w.IsWindowVisible(a) else None
def native():
 hits=[]
 def ck(a,_):
  if w.IsWindowVisible(a) and w.GetWindow(a,4)==h and w.GetClassName(a)=='Chrome_WidgetWin_1':hits.append(w.GetWindowRect(a))
 w.EnumWindows(ck,None)
 return hits
def toggle(value):
 w.SendMessage(h,273,83,0)
 wait(lambda:f'auto={value}' in (root/'preferences.bin').read_text(encoding='utf-16-le').splitlines())
def stop_and_check(expected):
 signal(h,9)
 assert p.wait(15)==0
 def settings():
  pref=next(root.rglob("Preferences"),None)
  if not pref:return None
  try:return json.loads(pref.read_text(encoding="utf8"))
  except (OSError,ValueError):return None
 saved=wait(settings).get('profile',{}).get('content_settings',{}).get('exceptions',{}).get('automatic_downloads',{})
 values=[val.get('setting') for k,val in saved.items() if 'app.zeph.to' in k]
 print('Saved decisions',values,flush=True)
 assert values==expected
def clear():
 for f in folder.glob('zeph-fixture*.zip'):
  with zipfile.ZipFile(f) as z:assert z.read('test.txt')==b'local ZIP test'
  f.unlink()
def exercise(choice):
 global h,p
 run('--trial-install')
 try:
  h,p=launch(0)
  download(one)
  assert not native(),native()
  toggle(0)
  if choice=='auto':
   toggle(1)
   for i in range(4):signal(h,82)
   wait(lambda:ask() or native() or len(list(folder.glob('*.zip')))==5,40)
   time.sleep(2)
   print('Burst',len(list(folder.iterdir())),'prompt',bool(ask()),'flyout',native(),flush=True)
   assert not ask() and not native() and not w.IsWindowVisible(h)
   assert len(list(folder.glob('*.zip')))==5
   assert all(f.read_bytes()==one.read_bytes() for f in folder.glob('*.zip'))
   signal(h,14)
   wait(lambda:w.IsWindowVisible(h) and native())
   print("Opened Downloads on demand",flush=True)
   stop_and_check([])
   return
  signal(h,82)
  wait(lambda:ask() or native(),18)
  print('Custom',bool(ask()),'browser popups',native(),flush=True)
  a=ask()
  assert a and not native() and not w.IsWindowVisible(h) and w.GetForegroundWindow()!=a
  capture(a,'multi-'+str(choice))
  assert not two.exists()
  if choice:
   button=w.GetDlgItem(a,choice)
   assert w.IsWindowEnabled(button)
   w.SendMessage(button,0xF5,0,0)
  else:w.PostMessage(a,16,0,0)
  wait(lambda:not w.IsWindow(a))
  if choice==102:wait(lambda:two.exists() and zipfile.is_zipfile(two),18)
  time.sleep(2)
  assert (two.exists() and two.read_bytes()==one.read_bytes())==(choice==102)
  assert not w.IsWindowVisible(h)
  stop_and_check({102:[1],101:[2],0:[]}[choice])
  if choice:
   clear()
   h,p=launch(0)
   if choice==102:
    download(one)
    download(two)
    assert not ask() and not native()
    time.sleep(2)
    assert one.read_bytes()==two.read_bytes()
   else:
    signal(h,82)
    time.sleep(2)
    signal(h,82)
    time.sleep(3)
    assert not ask() and not two.exists()
   stop_and_check([1 if choice==102 else 2])
   print('Remembered choice after restart',choice,flush=True)
 finally:
  run('--trial-remove')
  clear()
for choice in ('auto',101,102,0):exercise(choice)
folder.rmdir()

