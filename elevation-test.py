# Start with an elevated tray like the previous installation. This test
# requires a split-token account and an open, standard File Explorer window.
from repro import *
assert elevated(os.getpid()) and not window() and not trial.exists()
sp.run([qa,'--trial-install'],check=True)
try:
 app=sp.Popen([trial/'Zeph.exe','--startup'])
 wait(lambda:window() and 'Sign in' in w.GetWindowText(window()))
 assert elevated(pid()) and not w.IsWindowVisible(window())
 marker=trial/'Profile'/'probe.txt'
 marker.write_text('preserve')
 old=pid()
 error.unlink(missing_ok=True)
 sp.run([qa],check=True,timeout=25)
 wait(lambda:pid() and pid()!=old)
 wait(lambda:window() and 'Sign in' in w.GetWindowText(window()))
 assert not elevated(pid()),'Elevated setup restarted the tray as administrator'
 print('Verified standard tray after elevated setup',flush=True)
 for visible in [False,True]:
  if visible:
   w.PostMessage(window(),0x8003,0,0)
   wait(lambda:w.IsWindowVisible(window()))
  old=pid()
  from_explorer(qa)
  wait(lambda:error.exists() or (pid() and pid()!=old))
  assert not error.exists(),error.read_text()
  wait(lambda:window() and 'Sign in' in w.GetWindowText(window()))
  wait(lambda:not w.FindWindow("ZephCompanion.QA2.Feedback",None))
  assert not elevated(pid()) and bool(w.IsWindowVisible(window()))==visible
  assert not (trial/'stop').exists() and marker.read_text()=='preserve'
  print('Explorer repair succeeded, standard user. Visible:',visible,flush=True)
finally:sp.run([qa,'--trial-remove'],check=True,timeout=25)
