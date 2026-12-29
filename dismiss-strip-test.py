"""Exercise the native button in the disposable QA stack. No global pointer input."""
from pathlib import Path
exec(Path('stack-test.py').read_text(encoding='utf8').split("\nrun('--trial-install')")[0])

def strip(card,footer=False):
 button=w.GetDlgItem(card,2)
 assert button and w.GetWindowText(button)=='Dismiss notification'
 x,y,r,b=w.GetWindowRect(card)
 left,top,right,bottom=w.GetWindowRect(button)
 assert (left,top,right,bottom)==(r-round(48*scale),y,r,b-round(36*scale)*footer),(
   'strip geometry',w.GetWindowRect(card),w.GetWindowRect(button))
 assert w.WindowFromPoint((left-1,(top+bottom)//2))==card
 for point in [(left,(top+bottom)//2),(r-1,(top+bottom)//2),((left+r)//2,top),((left+r)//2,bottom-1)]:
  assert w.WindowFromPoint(point)==button,(point,button)
 if footer:
  other=w.GetWindowRect(more())
  assert other[1]>=bottom
 return button

def click_edge(card,edge,footer=False):
 before=windows()
 button=strip(card,footer)
 _,_,width,height=w.GetClientRect(button)
 x,y=[(1,height//2),(width-2,height//2),(width//2,1),(width//2,height-2)][edge]
 pt=win32api.MAKELONG(x,y)
 w.SendMessageTimeout(button,0x201,1,pt,2,5000)
 w.SendMessageTimeout(button,0x202,0,pt,2,5000)
 wait(lambda:not w.IsWindow(card),3)
 command(122)
 assert windows()==before-{card} and not w.IsWindowVisible(h)

def body(card):
 w.SendMessageTimeout(card,0x202,0,win32api.MAKELONG(30,30),2,6000)
 wait(lambda:not w.IsWindow(card),3)

run('--trial-install')
folder=root/'fixture'
page=folder/'mirror.html'
try:
 folder.mkdir()
 page.write_text(markup,encoding='utf8')
 start()
 for corner in range(4):
  command(95+corner)
  first,second=add(80),add(81)
  check(2,False)
  strip(first)
  if corner==0:capture(first,'dismiss-strip-light')
  click_edge(second,corner)
  strip(first)
  click_edge(first,(corner+1)%4)
 print('PASS full-height hit rectangle, outside boundary, all four edges, corners and stack isolation')
 command(77)
 phone=add(85)
 capture(phone,'dismiss-strip-dark')
 click_edge(phone,2)
 body(add(85))
 assert not w.IsWindowVisible(h)
 command(95)
 command(93)
 for _ in range(7):add(79)
 seen=check(7)
 host=w.GetParent(more())
 strip(host,True)
 click_more()
 assert check(7)-seen
 click_edge(w.GetParent(more()),3,True)
 check(6)
 command(99)
 check(6,100)
 host=w.GetParent(more())
 strip(host)
 assert w.GetWindowRect(more())[2]<w.GetWindowRect(w.GetDlgItem(host,2))[0]
 command(94)
 for card in check(6,False):strip(card)
 clear()
 print('PASS phone, overflow footer, compact overflow, reflow and display recovery')
 sample=add(79)
 strip(sample)
 sp.run([base/'notice-probe.exe',str(sample),str(p.pid)],check=True,timeout=15)
 wait(lambda:not w.IsWindow(sample))
 assert not w.IsWindowVisible(h)
 body(add(79))
 wait(lambda:w.IsWindowVisible(h))
 print('PASS UI Automation invocation and independent file body click')
finally:
 if 'h' in globals() and w.IsWindow(h):stop()
 page.unlink(missing_ok=True)
 folder.rmdir()
 run('--trial-remove')
assert not root.exists()
