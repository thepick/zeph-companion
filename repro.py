from pathlib import Path
import os,time,win32gui as w,win32process as wp,win32com.client,win32api,win32security,subprocess as sp
root=Path(__file__).resolve().parent
def elevated(pid):
 p=win32api.OpenProcess(0x1000,False,pid)
 try:return win32security.GetTokenInformation(win32security.OpenProcessToken(p,8),20)
 finally:p.Close()
def from_explorer(file,args=''):
 shell=next(x for x in win32com.client.Dispatch("Shell.Application").Windows() if x.Name=="File Explorer")
 assert not elevated(wp.GetWindowThreadProcessId(shell.HWND)[1])
 shell.Document.Application.ShellExecute(str(file),args,str(file.parent),"open",1)
def wait(f,t=30):
 for _ in range(t*10):
  if v:=f():return v
  time.sleep(.1)
 raise TimeoutError()
def window():return w.FindWindow("ZephCompanion.QA2",None)
def pid():return wp.GetWindowThreadProcessId(window())[1] if window() else None
qa=root/'QA.exe'
trial=root/'Trial'
error=root/'trial-error.txt'
if __name__=='__main__':
 assert not trial.exists() and not window()
 sp.run([qa,'--trial-install'],check=True)
 try:
  app=sp.Popen([trial/'Zeph.exe','--startup'])
  wait(window)
  print('Initial elevated tray',pid(),elevated(pid()),flush=True)
  error.unlink(missing_ok=True)
  from_explorer(qa)
  wait(lambda:error.exists() or (pid() and pid()!=app.pid))
  if error.exists():print('Reproduced:',error.read_text(),'same process',pid()==app.pid,flush=True)
  else:print('Restarted',pid(),elevated(pid()),flush=True)
 finally:sp.run([qa,'--trial-remove'],check=True,timeout=25)
