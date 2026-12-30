"""End-to-end offline phone trial. Uses QA.exe's isolated WebView and simulated socket."""
from pathlib import Path
exec(Path("trial.py").read_text(encoding='utf8').split("setup=sp.Popen")[0].replace("im.thumbnail((950,800));",""))
import win32api,win32file
markup="""<!doctype html><meta charset=utf-8><button data-shortcut="new">New</button>
<script>
history.replaceState({},'', '/?pushId=local-fixture');
let generation;
window.chrome.webview.addEventListener('message',e=>{
 if(e.data.zephPrefs)generation=e.data.phoneGeneration;
 if(e.data.zephPrefs)window.chrome.webview.postMessage('qa:options '+e.data.phone+' '+e.data.phoneGeneration+' '+Notification.permission);
});
function historyTest(code){
 const send=line=>chrome.webview.postMessage('phone:post:'+generation+':500:'+Date.now()+':Chat\\t'+line);
 if(code===100)send('\\tPRIVATE\\n');
 if(code===101){
  send('Sender\\tNo terminator');
  send('\\tToo\\tmany fields\\n');
  send('Title\\t'+'x'.repeat(65537)+'\\n');
  send('Title\\tBad\\u202econtrol\\n');
 }
}
localStorage.setItem('zeph_device_id','offline-test');
const socket=new WebSocket('wss://ws.zeph.to/');
socket.dispatchEvent(new Event('open'));
let next=0,phoneKeys=[];
function firePhone(command){
 const removed=command===86;
 if(!removed)++next;
 const key=removed?(phoneKeys.shift()||'missing-fixture-key'):'fixture-'+next;
 if(!removed)phoneKeys.push(key);
 const data={subtype:'mirror',action:removed?'removed':'posted',notification:{notificationKey:key},encrypted:{}};
 socket.dispatchEvent(new MessageEvent('message',{origin:'wss://ws.zeph.to',data:JSON.stringify({type:'ephemeral',data})}));
 if(removed)return;
 const row=document.createElement('div');
 row.className='mx-5 mb-2 flex items-center gap-3 border';
 row.innerHTML='<button type="button"><div><p class="truncate">แชต LINE 🐘 QA '+next+'</p><p class="truncate">PRIVATE TEST 853</p></div></button><button aria-label="Close"></button>';
 row.__reactFiber$test={return:{key:key+'_'+Date.now()}};
 const notification={notificationKey:key,appName:row.querySelector('p').textContent,title:'PRIVATE TEST 853',
   body:next===5?'Start of long message. '+('Testing line wrapping. '.repeat(30))+'\\nFINAL LINE 🐘':
     'Meet at the library after lunch.\\nPlease bring your book.'};
 row.__reactFiber$test.return.return={memoizedState:{memoizedState:{id:row.__reactFiber$test.return.key,notification}}};
 const t=document.createElement('div');
 t.innerHTML='<div data-sonner-toast><div data-title>แชต LINE 🐘 QA '+next+'</div><div data-description>PRIVATE TEST 853</div></div>';
 t.setAttribute('data-sonner-toaster','');
 if(command===89)row.__reactFiber$test.return.key='unrelated';
 document.body.append(row,t);
}
</script>"""
def notice():
 handles=notices()
 return handles[0] if handles else None
def notices():
 handles=[]
 def find(h,_):
  if w.GetClassName(h)=='ZephCompanionNoticeWindow' and win32process.GetWindowThreadProcessId(h)[1]==p.pid and w.IsWindowVisible(h):handles.append(h)
 w.EnumWindows(find,None)
 return handles
def post():
 before=set(notices())
 signal(h,85)
 try:a=wait(lambda:next(iter(set(notices())-before),None),5)
 except RuntimeError:
  print('Last QA stage',w.GetWindowText(h),'process',p.poll(),'window',w.IsWindow(h),flush=True)
  raise
 assert w.GetWindowText(a)=='Zeph Companion — Phone notification',w.GetWindowText(a)
 assert w.GetForegroundWindow()!=a and not w.IsWindowVisible(h)
 left,top,right,bottom=w.GetWindowRect(a)
 x,y,r,b=win32api.GetMonitorInfo(win32api.MonitorFromPoint((0,0),1))['Work']
 assert x<=left<right<=r and y<=top<bottom<=b and r-right<60 and b-bottom<60
 return a
def no_popup(command):
 signal(h,command);time.sleep(.55)
 assert not notice()
def closed():
 wait(lambda:not notices(),3)
def dismiss(a):
 w.SendMessage(w.GetDlgItem(a,2),0xf5,0,0)
 wait(lambda:not w.IsWindow(a),3)
def setting(command,key,val):
 # Do not poll the file during atomic replacement. The test reader can block it.
 w.SendMessageTimeout(h,273,command,0,2,10000)
 assert f'{key}={val}' in pref.read_text(encoding='utf-16-le').splitlines(),(key,val)
 time.sleep(.15)  # Give the WebView its updated session generation.
run('--trial-install')
folder=root/'fixture'
page=folder/'mirror.html'
try:
 folder.mkdir()
 page.write_text(markup,encoding='utf8')
 pref=root/'preferences.bin'
 pref.write_text('theme=1\nseconds=5\ncorner=3\nphone=1\nupdates=0\nfullscreen=1\n',encoding='utf-16-le',newline='\n')
 p=sp.Popen([app,'--tray'])
 h=wait(getwindow)
 wait(lambda:any(t in w.GetWindowText(h) for t in ('Inbox open','qa:options')),45)
 assert not w.IsWindowVisible(h)
 time.sleep(.5)
 print('Initial QA stage',w.GetWindowText(h),flush=True)
 count=root/'new-file';count.write_text('7')
 no_popup(100)
 no_popup(89)
 signal(h,86)
 time.sleep(.25)
 a=post()
 capture(a,'phone-default')
 signal(h,86);closed()
 a=post();dismiss(a)
 print('PASS trusted tray delivery, identity, position, removal and immediate repost',flush=True)
 setting(87,'phonePreview',1)
 no_popup(101)
 signal(h,77)
 a=post()
 capture(a,'phone-preview')
 assert w.GetWindowRect(a)[3]-w.GetWindowRect(a)[1]>90*ctypes.windll.user32.GetDpiForSystem()/96
 long_notice=post()
 pager=w.GetDlgItem(long_notice,102)
 assert w.IsWindowVisible(pager)
 capture(long_notice,'phone-pages')
 for _ in range(20):
  if 'First page' in w.GetWindowText(pager):break
  w.SendMessage(pager,0xf5,0,0)
 assert 'First page' in w.GetWindowText(pager)
 capture(long_notice,'phone-last')
 w.SendMessage(pager,0xf5,0,0)
 assert w.GetWindowText(pager).startswith('1 / ')
 setting(87,'phonePreview',0);closed()
 a=post()
 w.PostMessage(a,0x202,0,0x00150015)
 closed()
 assert not w.IsWindowVisible(h)
 signal(h,79)
 regular=wait(lambda:next((x for x in notices() if 'new file' in w.GetWindowText(x)),None))
 phone_notice=post()
 assert len(notices())==2 and regular in notices() and phone_notice in notices()
 dismiss(phone_notice);assert notices()==[regular]
 dismiss(regular)
 phone_notice=post()
 signal(h,79)
 regular=wait(lambda:next((x for x in notices() if 'new file' in w.GetWindowText(x)),None))
 assert len(notices())==2 and phone_notice in notices()
 dismiss(regular);assert notices()==[phone_notice]
 dismiss(phone_notice)
 print('PASS preview toggle, independent dismissal and phone/file coexistence in both orders',flush=True)
 a=post()
 sp.run([base/'notice-probe.exe',str(a),str(p.pid)],timeout=12,check=True)
 closed()
 setting(87,'phonePreview',1)
 a=post()
 before=pref.read_bytes()
 lock=win32file.CreateFile(str(pref),win32file.GENERIC_READ,win32file.FILE_SHARE_READ,None,win32file.OPEN_EXISTING,0,None)
 try:
  signal(h,87);closed();no_popup(85)
  assert pref.read_bytes()==before
 finally:lock.Close()
 setting(88,'phone',1)
 a=post();b=post()
 assert len(notices())==2
 dismiss(a);assert notices()==[b]
 a=post()
 assert len(notices())==2 and b in notices()
 setting(88,'phone',0)
 closed()
 setting(88,'phone',1)
 a=post();b=post()
 assert len(notices())==2
 w.PostMessage(h,0x2b1,7,0)
 closed()
 no_popup(85)
 w.PostMessage(h,0x2b1,8,0)
 time.sleep(.3)
 a=post()
 assert w.SendMessage(h,0x8060,0,0)==0
 for _ in range(4):post()
 assert len(notices())==5
 wait(lambda:not notices(),8)
 assert w.SendMessage(h,0x8060,0,0)==1
 # A reset that cannot commit must still hide phone text immediately.
 setting(87,'phonePreview',1)
 a=post()
 before=pref.read_bytes()
 lock=win32file.CreateFile(str(pref),win32file.GENERIC_READ,win32file.FILE_SHARE_READ,None,win32file.OPEN_EXISTING,0,None)
 try:
  signal(h,84)
  confirm=wait(lambda:window(p.pid))
  assert 'Reset Zeph' in w.GetWindowText(confirm)
  w.PostMessage(confirm,273,6,0)
  closed();no_popup(85)
  assert pref.read_bytes()==before
 finally:lock.Close()
 assert count.read_text()=='7'
 assert 'PRIVATE' not in pref.read_text(encoding='utf-16-le')
 print('PASS accessibility, failed disable and reset, lock clearing, burst timeout, updater idle and badge isolation',flush=True)
 # Exercise migrated and independent phone timers in fresh isolated-profile launches.
 def restart_timers(phone_seconds,other_seconds=4):
  global h,p
  signal(h,9)
  assert p.wait(15)==0
  lines=['theme=1',f'seconds={other_seconds}','corner=3','phone=1',
         'updates=0','fullscreen=1']
  if phone_seconds is not None:lines.append(f'phoneSeconds={phone_seconds}')
  pref.write_text('\n'.join(lines)+'\n',encoding='utf-16-le',newline='\n')
  p=sp.Popen([app,'--tray'])
  h=wait(getwindow)
  wait(lambda:any(t in w.GetWindowText(h) for t in ('Inbox open','qa:options')),45)
  assert not w.IsWindowVisible(h)
  time.sleep(.5)
 def expiry(seconds):
  started=time.monotonic()
  wait(lambda:not notices(),seconds+3)
  elapsed=time.monotonic()-started
  assert seconds-.45<=elapsed<=seconds+1.2,(seconds,elapsed)
  print(f'PASS {seconds}s timer measured {elapsed:.2f}s after detection',flush=True)
 restart_timers(2)
 assert 'phoneSeconds=2' in pref.read_text(encoding='utf-16-le').splitlines()
 post();expiry(2)
 # The existing seconds preference continues to time ordinary notices.
 signal(h,79)
 regular=wait(notice)
 expiry(4)
 # Migrated phone timing expires each Android ID independently.
 restart_timers(None)
 assert 'phoneSeconds=' not in pref.read_text(encoding='utf-16-le')
 first=post();time.sleep(2);second=post()
 wait(lambda:len(notices())==1 and first not in notices(),5)
 assert second in notices()
 wait(lambda:not notices(),4)
 # Regular and phone timers remain independent when both notices coexist.
 restart_timers(5,4)
 phone_notice=post()
 signal(h,79)
 regular=wait(lambda:next((x for x in notices() if 'new file' in w.GetWindowText(x)),None))
 assert 'new file' in w.GetWindowText(regular)
 assert phone_notice in notices() and len(notices())==2
 wait(lambda:regular not in notices(),5)
 assert phone_notice in notices()
 wait(lambda:not notices(),2)
 for duration in (1,3,5,10,15,30,60):
  restart_timers(duration)
  post();expiry(duration)
 restart_timers(300)
 a=post();time.sleep(12)
 assert notice()==a
 signal(h,86);closed()
 # Remove an older Android ID after 30 seconds while its newer sibling stays visible.
 restart_timers(0)
 older=post();newer=post();time.sleep(31)
 assert older in notices() and newer in notices() and len(notices())==2
 signal(h,86)
 wait(lambda:len(notices())==1,3)
 assert newer in notices() and older not in notices()
 signal(h,86);closed()
 print('PASS presets, custom timers, migrated independent expiry, 300s early dismissal and per-ID removal after 30s',flush=True)
finally:
 if 'h' in globals() and w.IsWindow(h):signal(h,9);p.wait(15)
 if page.exists():page.unlink()
 if folder.exists():folder.rmdir()
 run('--trial-remove')
