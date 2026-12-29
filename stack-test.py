"""Exercise real popup HWNDs, using only the QA tray and synthetic inbox."""
from itertools import combinations
from pathlib import Path
exec(Path("phone-test.py").read_text(encoding='utf8').split("run('--trial-install')")[0])

def command(code):
 w.SendMessageTimeout(h,273,code,0,2,6000)
def windows():
 out=[]
 def collect(hwnd,_):
  if w.GetClassName(hwnd)=='ZephCompanionNoticeWindow' and win32process.GetWindowThreadProcessId(hwnd)[1]==p.pid:
   out.append(hwnd)
 w.EnumWindows(collect,None)
 return set(out)
def add(code):
 old=windows()
 command(code)
 new=wait(lambda:next(iter(windows()-old),None),5)
 # Wait for the asynchronous WebView callback to finish creating the window.
 w.SendMessageTimeout(h,0,0,0,2,6000)
 return new
def more():
 for n in notices():
  btn=w.FindWindowEx(n,0,'Button',None)
  while btn:
   if w.IsWindowVisible(btn) and w.GetWindowText(btn).startswith('+'):return btn
   btn=w.FindWindowEx(n,btn,'Button',None)
def check(total,height=285):
 seen=set(notices())
 assert len(windows())==total and (seen or not total),(windows(),seen,total)
 l,t,r,b=win32api.GetMonitorInfo(win32api.MonitorFromPoint((0,0),1))['Work']
 if height:l,t=r-round(390*scale),b-round(height*scale)
 bounds=[w.GetWindowRect(x) for x in seen]
 for x,y,right,bottom in bounds:
  assert l<=x<right<=r and t<=y<bottom<=b,(bounds,(l,t,r,b))
 for a,c in combinations(bounds,2):
  assert a[2]<c[0] or c[2]<a[0] or a[3]<c[1] or c[3]<a[1],bounds
 btn=more()
 if total>len(seen):
  assert btn and w.GetWindowText(btn)==f'+{total-len(seen)} more',(btn,bounds,total)
  x,y,r,b=w.GetWindowRect(btn)
  center=((x+r)//2,(y+b)//2)
  # A topmost window may still be moving while the native layout settles.
  for _ in range(20):
   if w.WindowFromPoint(center)==btn:break
   time.sleep(.05)
  hit=w.WindowFromPoint(center)
  assert hit==btn,(center,btn,hit,w.GetClassName(hit) if hit else None)
 else:assert not btn
 assert w.GetForegroundWindow() not in seen and not w.IsWindowVisible(h)
 return seen
def start(seconds=0):
 global p,h
 (root/'preferences.bin').write_text(f'theme=1\nseconds={seconds}\ncorner=0\nphoneSeconds=0\nphone=1\nupdates=0\nfullscreen=1\nsound=0\n',encoding='utf-16-le',newline='\n')
 p=sp.Popen([app,'--tray'])
 h=wait(getwindow)
 wait(lambda:any(t in w.GetWindowText(h) for t in ('Inbox open','qa:options')),45)
 time.sleep(.6)
def stop():
 command(9)
 assert p.wait(15)==0
def clear():
 command(15)
 assert not windows()
def click_more():
 btn=more()
 w.SendMessageTimeout(btn,0xf5,0,0,2,6000)
scale=ctypes.windll.user32.GetDpiForSystem()/96
run('--trial-install')
folder=root/'fixture'
page=folder/'mirror.html'
try:
 folder.mkdir()
 page.write_text(markup,encoding='utf8')
 start()
 for corner in range(4):
  command(95+corner)
  a,b,c=add(79),add(80),add(81)
  assert check(3,False)=={a,b,c}
  rects=[w.GetWindowRect(x) for x in (a,b,c)]
  assert (rects[0][1]<rects[1][1]<rects[2][1] if corner<2 else rects[0][1]>rects[1][1]>rects[2][1])
  edge=0 if corner%2 else 2
  assert len({r[edge] for r in rects})==1
  w.SendMessage(b,16,0,0)
  assert check(2,False)=={a,c}
  assert w.GetWindowRect(a)!=rects[0] and w.GetWindowRect(c)==rects[2]
  clear()
 print('PASS all corners, mixed heights, individual close, no focus change and compaction',flush=True)
 command(95)
 command(99)
 first,second=add(79),add(79)
 assert check(2,100)=={second}
 capture(second,'overflow-single')
 click_more()
 assert check(2,100)=={first}
 clear()
 command(94)
 items=[add(79) for i in range(9)]
 capacity=len(check(9,False))
 command(93)
 seen=check(9)
 assert 0<len(seen)<9
 capture(w.GetParent(more()),'overflow')
 for i in range(9):
  old=set(notices())
  if i%2:command(17)
  else:click_more()
  after=check(9)
  assert after-old
  seen.update(after)
 assert seen==set(items)
 command(94)
 assert len(check(9,False))==capacity
 command(93)
 check(9)
 clear()
 print('PASS compact work area, exact count, button and tray cycling, display recovery and clear all',flush=True)
 for i in range(2):
  command(97)
  normal=add(79)
  phones=[add(85) for _ in range(7)]
  check(8)
  assert set(phones)-set(notices())
  command(95)
  # The fixture sends Android removals in creation order.
  command(86)
  wait(lambda:not w.IsWindow(phones[0]))
  check(7)
  w.SendMessage(h,0x2b1,7,0)
  assert check(1)=={normal}
  assert not more()
  w.SendMessage(h,0x2b1,8,0)
  time.sleep(.4)
  assert check(1)=={normal}
  clear()
  # Discard any outstanding fixture IDs by starting a fresh synthetic page.
  stop()
  start(3 if i else 0)
  command(93)
 print('PASS two lock cycles clear queued and visible phone IDs, keep regular popup, no unlock replay',flush=True)
 timed=add(79)
 time.sleep(.4)
 for i in range(6):add(85)
 assert timed in windows()-check(7)
 time.sleep(3.3)
 assert w.IsWindow(timed) and not w.IsWindowVisible(timed)
 for _ in range(7):
  if w.IsWindowVisible(timed):break
  click_more()
 assert w.IsWindowVisible(timed)
 began=time.monotonic()
 wait(lambda:not w.IsWindow(timed),5)
 elapsed=time.monotonic()-began
 assert 1<elapsed<3.2,elapsed
 check(6)
 assert w.SendMessage(h,0x8060,0,0)==0
 clear()
 assert w.SendMessage(h,0x8060,0,0)==1
 print(f'PASS paused through overflow, remaining {elapsed:.2f}s, independent expiry and idle recovery',flush=True)
finally:
 if 'h' in globals() and w.IsWindow(h):stop()
 if page.exists():page.unlink()
 if folder.exists():folder.rmdir()
 run('--trial-remove')
