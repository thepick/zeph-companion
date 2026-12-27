from pathlib import Path
exec(Path("trial.py").read_text(encoding="utf8").split("setup=sp.Popen")[0])
import win32com.client,zipfile
shell=win32com.client.Dispatch('Shell.Application')
def views():
 for v in shell.Windows():
  try:yield v,Path(v.Document.Folder.Self.Path)
  except Exception:continue
def selected(file):
 return any(path==folder and [Path(item.Path) for item in v.Document.SelectedItems()]==[file] for v,path in views())
def close_test():
 for v,path in views():
  if path==folder and v.HWND not in existing:v.Quit()
def launch(show):
 (root/'preferences.bin').write_text(f'folder={folder}\nauto=1\nopenFolder={show}\nalerts=0\n',encoding='utf-16-le',newline='\n')
 proc=sp.Popen([app,'--tray'])
 h=wait(getwindow)
 wait(lambda:'Sign in' in w.GetWindowText(h),45)
 time.sleep(2)
 assert not w.IsWindowVisible(h)
 return h,proc
def download(file):
 print("ZIP trial",w.GetWindowText(h),flush=True)
 signal(h,82)
 wait(lambda:file.exists() and zipfile.is_zipfile(file),20)
 with zipfile.ZipFile(file) as z:assert z.read('test.txt')==b'local ZIP test'
 assert not w.IsWindowVisible(h)
 print('Saved',file.name,flush=True)
folder=base/f'qa-zip-{os.getpid()}'
folder.mkdir()
existing={v.HWND for v,path in views()}
one=folder/'zeph-fixture.zip'
two=folder/'zeph-fixture (1).zip'
run('--trial-install')
try:
 h,p=launch(0)
 download(one)
 time.sleep(.9)
 assert not any(path==folder for v,path in views())
 signal(h,9)
 assert p.wait(12)==0
 h,p=launch(1)
 download(two)
 wait(lambda:selected(two),15)
 assert one.read_bytes()==two.read_bytes()
 print('Quiet download, exact Explorer selection of duplicate, original preserved, app stayed hidden',flush=True)
finally:
 print(list(f.name for f in folder.iterdir()),flush=True)
 close_test()
 run('--trial-remove')
 for file in (one,two):
  if file.exists() and zipfile.is_zipfile(file):
   with zipfile.ZipFile(file) as z:ok=z.namelist()==['test.txt'] and z.read('test.txt')==b'local ZIP test'
   if ok:file.unlink()
 folder.rmdir()

