# Isolated installer UI test. Never send data or use the release profile.
from pathlib import Path
exec(Path("trial.py").read_text(encoding="utf8").split("setup=sp.Popen")[0].replace("time.sleep(.55)", "time.sleep(.16)"))
def feedback():
 return w.FindWindow('ZephCompanion.QA2.Feedback',None)
def observe(begins,ends,filename,first=False):
 proc=sp.Popen([qa])
 if first:
  prompt=wait(lambda:window(proc.pid))
  assert not feedback()
  w.PostMessage(prompt,273,1,0)
 start=time.monotonic()
 states=[]
 done_at=None
 while proc.poll() is None:
  assert time.monotonic()-start<32,'Setup stalled'
  assert first or not window(proc.pid),'Unexpected setup question'
  h=feedback()
  if h and w.IsWindowVisible(h):
   label=w.GetWindowText(h)
   if label and label not in states:
    states.append(label)
    assert w.GetForegroundWindow()!=h,'Feedback stole focus'
    if label.startswith(begins) and not any(x.startswith(begins) for x in states[:-1]):
     capture(h,filename+'-progress')
    if ends and label.startswith(ends) and not done_at:
     assert 'App open' not in label
     assert getwindow() and app.read_bytes()==qa.read_bytes()
     done_at=time.monotonic()
     capture(h,filename+'-success')
     assert ('Running in the system tray' in label)==(not w.IsWindowVisible(getwindow()))
     if filename=='install':w.PostMessage(h,0x202,0,0)
     if filename=='tray':
      pid=win32process.GetWindowThreadProcessId(getwindow())[1]
      assert sp.run([qa],timeout=3).returncode==0
      assert pid==win32process.GetWindowThreadProcessId(getwindow())[1]
  time.sleep(.025)
 print(filename,proc.returncode,states,flush=True)
 assert not feedback()
 if not ends:
  assert proc.returncode and not any(x.startswith('Zeph Companion ') for x in states)
  return
 assert proc.returncode==0
 assert any(x.startswith(begins) for x in states),'Missing progress feedback'
 assert done_at
 elapsed=time.monotonic()-done_at
 if filename=='install':assert elapsed<3,'Early dismiss failed'
 else:assert 3.5<elapsed<14,'Incorrect completion duration'
try:
 run('--trial-install')
 observe('Reinstalling Zeph Companion','Zeph Companion reinstalled','repair')
 wait(lambda:'Sign in' in w.GetWindowText(getwindow()),35)
 w.PostMessage(getwindow(),16,0,0)
 wait(lambda:not w.IsWindowVisible(getwindow()))
 observe('Reinstalling Zeph Companion','Zeph Companion reinstalled','tray')
 assert not w.IsWindowVisible(getwindow())
 run('--trial-remove')
 observe('Installing Zeph Companion','Zeph Companion installed','install',True)
 wait(lambda:'Sign in' in w.GetWindowText(getwindow()),35)
 signal(getwindow(),9)
 wait(lambda:not getwindow())
 time.sleep(.4)
 # Simulate a different installed payload with a harmless PE overlay in QA only.
 with app.open('ab') as f:f.write(b'prior test build')
 observe('Updating Zeph Companion','Zeph Companion updated','update')
 wait(lambda:'Sign in' in w.GetWindowText(getwindow()),35)
 bad=root/'Zeph-Companion.xpi'
 bad.unlink();bad.mkdir()
 try:observe('Reinstalling Zeph Companion',None,'failed')
 finally:bad.rmdir()
 assert not (root/'stop').exists()
 run('--trial-remove')
 run('--trial-install')
 # A file at the WebView profile path prevents the runtime from opening.
 invalid=root/'Profile'
 invalid.write_text('QA only')
 try:
  observe('Reinstalling Zeph Companion',None,'startup-failed')
  assert not getwindow() and invalid.read_text()=='QA only'
  assert 'file named Profile' in Path('trial-error.txt').read_text(encoding='utf8')
  assert not Path('trial-browser.txt').exists()
 finally:invalid.unlink()
 print('Verified install, update, repair, tray, failure, dismissal and focus.',flush=True)
finally:
 if (root/'installed').exists():run('--trial-remove')
