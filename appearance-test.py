# Isolated WebView and native window tests. No account or production data.
from pathlib import Path
exec(Path("trial.py").read_text(encoding="utf8").split("setup=sp.Popen")[0])
def find(cls,p):
 hits=[]
 def match(h,_):
  if w.GetClassName(h)==cls and win32process.GetWindowThreadProcessId(h)[1]==p.pid and w.IsWindowVisible(h):hits.append(h)
 w.EnumWindows(match,None)
 return hits[0] if hits else None
def frame_value(h,attribute):
 v=ctypes.c_int()
 hr=ctypes.windll.dwmapi.DwmGetWindowAttribute(h,attribute,ctypes.byref(v),4)
 return v.value if hr==0 else None
def frame_check(h,dark):
 assert frame_value(h,33)==2 and frame_value(h,20)==dark,(frame_value(h,33),frame_value(h,20))
def shape(h):
 x,y,r,b=w.GetWindowRect(h)
 g=ctypes.windll.gdi32
 region=g.CreateRectRgn(0,0,0,0)
 try:
  assert ctypes.windll.user32.GetWindowRgn(h,region)==3
  assert not g.PtInRegion(region,0,0) and not g.PtInRegion(region,r-x-1,b-y-1)
  return (r-x,next(i for i in range(100) if g.PtInRegion(region,i,0)))
 finally:g.DeleteObject(region)
run('--trial-install')
try:
 for theme in [1,2]:
  (root/'preferences.bin').write_text(f'theme={theme}\nseconds=0\n',encoding='utf-16-le',newline='\n')
  p=sp.Popen([app,'--open'])
  h=wait(getwindow)
  wait(lambda:'Sign in' in w.GetWindowText(h),45)
  time.sleep(.7)
  frame_check(h,theme-1)
  capture(h,'main-theme'+str(theme))
  bar=w.GetMenu(h)
  assert ctypes.windll.user32.GetMenuItemID(bar,1)==13
  if theme==2:
   assert w.SendMessage(h,0x120,ord('s'),bar)==(2<<16)+1
   assert w.SendMessage(h,0x120,ord('Z'),bar)==(2<<16)
   w.PostMessage(h,0x112,0xf100,ord('s')) # SC_KEYMENU
  else:signal(h,13)
  panel=wait(lambda:find('ZephCompanion.Settings',p))
  time.sleep(.85)
  frame_check(panel,theme-1)
  capture(panel,'panel-theme'+str(theme))
  pref=root/'preferences.bin'
  def image_pref(v):return f'feedImages={v}' in pref.read_text(encoding='utf-16-le').splitlines()
  signal(h,78)
  wait(lambda:image_pref(0))
  assert 'auto=0' in pref.read_text(encoding='utf-16-le').splitlines()
  signal(h,78)
  wait(lambda:image_pref(1))
  signal(h,5)
  alert=wait(lambda:find('ZephCompanionNoticeWindow',p))
  assert w.GetForegroundWindow()!=alert
  corners=shape(alert)
  capture(alert,'notice-theme'+str(theme))
  signal(h,77)
  wait(lambda:frame_value(h,20)==2-theme and frame_value(panel,20)==2-theme)
  capture(alert,'notice-switched'+str(theme))
  with Image.open('notice-switched'+str(theme)+'.png') as im:
   assert im.convert('RGB').getpixel((100,10))==[(32,39,49),(255,255,255)][theme-1]
  signal(h,77)
  wait(lambda:frame_value(h,20)==theme-1 and frame_value(panel,20)==theme-1)
  w.PostMessage(alert,16,0,0)
  wait(lambda:not w.IsWindow(alert))
  w.PostMessage(panel,16,0,0)
  signal(h,2)
  wait(lambda:not w.IsWindowVisible(h))
  w.SendMessage(h,0,0,0)
  first=find('ZephCompanionNoticeWindow',p)
  if first:
   capture(first,'tray-theme'+str(theme))
   w.SendMessage(first,16,0,0)
  dpi=ctypes.windll.user32.GetDpiForSystem()
  def px(v):return (v*dpi+48)//96
  sizes=[]
  for cmd,fixture in [(79,'short'),(80,'filename'),(81,'wrapped')]:
   signal(h,cmd)
   alert=wait(lambda:find('ZephCompanionNoticeWindow',p))
   assert w.GetForegroundWindow()!=alert
   capture(alert,fixture+'-theme'+str(theme))
   _,_,width,height=w.GetClientRect(alert)
   assert px(220)<=width<=px(350) and px(50)<=height<=px(86),(fixture,width,height)
   sizes.append((width,height))
   # Press near the edge of the close target, away from its painted strokes.
   w.PostMessage(alert,0x202,0,((height//2)<<16)|(width-px(32)))
   wait(lambda:not w.IsWindow(alert))
   time.sleep(.16)
   assert not w.IsWindowVisible(h)
  assert sizes[0][0]<sizes[1][0] and sizes[2][1]>sizes[0][1],sizes
  print('File, filename and two-line sizes',sizes,flush=True)
  signal(h,79)
  alert=wait(lambda:find('ZephCompanionNoticeWindow',p))
  w.PostMessage(alert,0x202,0,(px(24)<<16)|px(60))
  wait(lambda:w.IsWindowVisible(h) and not w.IsWindow(alert))
  signal(h,9)
  assert p.wait(15)==0
  setup=sp.Popen([qa])
  ui=wait(lambda:find('ZephCompanion.QA2.Feedback',setup))
  setupShape=shape(ui)
  assert corners[0]<setupShape[0] and corners[1]==setupShape[1] and setupShape[0]==px(330) and w.GetClientRect(ui)[3]==px(70)
  wait(lambda:w.GetWindowText(ui).startswith('Zeph Companion reinstalled'))
  capture(ui,'popup-theme'+str(theme))
  w.PostMessage(ui,0x202,0,0)
  assert setup.wait(15)==0
  a,b=[Image.open(f'{s}-theme{theme}.png').convert('RGB').getpixel((100,10)) for s in ('notice','popup')]
  assert a==b==[(255,255,255),(32,39,49)][theme-1],(a,b)
  print('Matched main and settings frames, compact alerts and setup corner radius, color:',theme,corners,a,flush=True)
  signal(wait(getwindow),9)
  wait(lambda:not getwindow())
  time.sleep(.5)
finally:
 if (root/'installed').exists():run('--trial-remove')
