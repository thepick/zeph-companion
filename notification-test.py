from pathlib import Path
exec(Path("trial.py").read_text(encoding='utf8').split("setup=sp.Popen")[0].replace("im.thumbnail((950,800));",""))
def forproc(pid,cls):
 handles=[]
 def match(h,_):
  if win32process.GetWindowThreadProcessId(h)[1]==pid and w.GetClassName(h)==cls and w.IsWindowVisible(h):handles.append(h)
 w.EnumWindows(match,None)
 return handles[0] if handles else None
print('System DPI',ctypes.windll.user32.GetDpiForSystem())
def uia(h,script):
 out=sp.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',"""$ErrorActionPreference='Stop'
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$root=[System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]"""+str(h)+""")
function Find-UIItem([string]$n,[string]$kind){
 $q=[System.Windows.Automation.PropertyCondition]::new([System.Windows.Automation.AutomationElement]::NameProperty,$n)
 $all=$root.FindAll([System.Windows.Automation.TreeScope]::Descendants,$q)
 foreach($el in $all){if($el.Current.ControlType.ProgrammaticName -eq ('ControlType.'+$kind)){return $el}}
 throw "not found $n"
}
"""+script],timeout=55,capture_output=True)
 print(out.stdout.decode(errors='replace')[:530],out.stderr.decode(errors='replace')[:210],flush=True)
 return out.returncode
def exercise(seconds):
 run('--trial-install')
 try:
  pref=root/'preferences.bin'
  pref.write_text(f'theme=2\nseconds={seconds}\npreview=1\n',encoding='utf-16-le',newline='\n')
  p=sp.Popen([app,'--open'])
  h=wait(getwindow)
  wait(lambda:'Sign in' in w.GetWindowText(h),65)
  signal(h,13)
  panel=wait(lambda:forproc(p.pid,'ZephCompanion.Settings'))
  time.sleep(2.5)
  dpi=ctypes.windll.user32.GetDpiForSystem()
  info=(ctypes.c_long*10)()
  w.SendMessage(panel,0x24,0,ctypes.addressof(info))
  print('Minimum size',info[6],info[7])
  assert (info[6],info[7])==((400*dpi+48)//96,(380*dpi+48)//96)
  w.SetWindowPos(panel,0,0,0,info[6],info[7],0x16)
  capture(panel,'minimum-after')
  assert not uia(panel,"""$n=Find-UIItem 'Notifications' 'Button'
 $n.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()""")
  time.sleep(.5)
  def sample(cmd=80):
   # Wait for the QA command to finish replacing any existing popup before
   # handing its HWND to the out-of-process accessibility probe.
   w.SendMessageTimeout(h,273,cmd,0,2,5000)
   a=wait(lambda:forproc(p.pid,'ZephCompanionNoticeWindow'))
   assert w.GetForegroundWindow()!=a and 'School-trip' not in w.GetWindowText(a)
   assert ('Download complete' if cmd==80 else '1 new file') in w.GetWindowText(a)
   return a
  def change(label,k,v):
   assert not uia(panel,"$x=Find-UIItem '"+label+"' 'Button';if($x.GetSupportedPatterns().ProgrammaticName -contains 'TogglePatternIdentifiers.Pattern'){$x.GetCurrentPattern([System.Windows.Automation.TogglePattern]::Pattern).Toggle()}else{$x.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()}")
   wait(lambda:(k+'='+v) in pref.read_text(encoding='utf-16-le').splitlines(),6)
  a=sample()
  capture(a,'dismissible')
  change('Show filenames in notifications','preview','0')
  wait(lambda:not w.IsWindow(a),2)
  change('Show filenames in notifications','preview','1')
  assert not forproc(p.pid,'ZephCompanionNoticeWindow')
  a=sample()
  change('Show notifications','alerts','0')
  wait(lambda:not w.IsWindow(a),2)
  change('Show notifications','alerts','1')
  signal(h,2)
  wait(lambda:not w.IsWindowVisible(h))
  a=sample()
  sp.run([base/'notice-probe.exe',str(a),str(p.pid)],check=True,timeout=15)
  wait(lambda:not w.IsWindow(a),2)
  assert not w.IsWindowVisible(h)
  a=sample(79)
  signal(h,15)
  wait(lambda:not w.IsWindow(a),2)
  assert not w.IsWindowVisible(h)
  print('PASS privacy toggles, accessible button invocation and hidden tray dismissal',seconds,flush=True)
 finally:
  run('--trial-remove')
for seconds in [0,30]:exercise(seconds)
