"""End-to-end offline phone trial. Uses QA.exe's isolated WebView and simulated socket."""
from pathlib import Path
exec(Path("trial.py").read_text(encoding='utf8').split("setup=sp.Popen")[0].replace("im.thumbnail((950,800));",""))
import win32api,win32file
markup="""<!doctype html><meta charset=utf-8><button data-shortcut="new">New</button>
<script>
history.replaceState({},'', '/?pushId=local-fixture');
window.chrome.webview.addEventListener('message',e=>{
 if(e.data.zephPrefs)window.chrome.webview.postMessage('qa:options '+e.data.phone+' '+e.data.phoneGeneration+' '+Notification.permission);
});
localStorage.setItem('zeph_device_id','offline-test');
const socket=new WebSocket('wss://ws.zeph.to/');
socket.dispatchEvent(new Event('open'));
let next=0;
function firePhone(command){
 const removed=command===86;
 if(!removed)++next;
 const key='fixture-'+next;
 const data={subtype:'mirror',action:removed?'removed':'posted',notification:{notificationKey:key},encrypted:{}};
 socket.dispatchEvent(new MessageEvent('message',{origin:'wss://ws.zeph.to',data:JSON.stringify({type:'ephemeral',data})}));
 if(removed)return;
 const row=document.createElement('div');
 row.className='mx-5 mb-2 flex items-center gap-3 border';
 row.innerHTML='<button type="button"><div><p class="truncate">แชต LINE 🐘</p><p class="truncate">PRIVATE TEST 853</p></div></button><button aria-label="Close"></button>';
 row.__reactFiber$test={return:{key:key+'_'+Date.now()}};
 const t=document.createElement('div');
 t.innerHTML='<div data-sonner-toast><div data-title>แชต LINE 🐘</div><div data-description>PRIVATE TEST 853</div></div>';
 t.setAttribute('data-sonner-toaster','');
 if(command===89)row.__reactFiber$test.return.key='unrelated';
 document.body.append(row,t);
}
</script>"""
def notice():
 handles=[]
 def find(h,_):
  if w.GetClassName(h)=='ZephCompanionNoticeWindow' and win32process.GetWindowThreadProcessId(h)[1]==p.pid and w.IsWindowVisible(h):handles.append(h)
 w.EnumWindows(find,None)
 assert len(handles)<=1
 return handles[0] if handles else None
def post():
 signal(h,85)
 try:a=wait(notice,5)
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
 wait(lambda:not notice(),3)
def setting(command,key,val):
 signal(h,command)
 wait(lambda:f'{key}={val}' in pref.read_text(encoding='utf-16-le').splitlines())
def quiet():time.sleep(3.2)
run('--trial-install')
folder=root/'fixture'
page=folder/'mirror.html'
try:
 folder.mkdir()
 page.write_text(markup,encoding='utf8')
 pref=root/'preferences.bin'
 pref.write_text('theme=1\nseconds=0\ncorner=3\nphone=1\nupdates=0\nfullscreen=1\n',encoding='utf-16-le',newline='\n')
 p=sp.Popen([app,'--tray'])
 h=wait(getwindow)
 wait(lambda:any(t in w.GetWindowText(h) for t in ('Inbox open','qa:options')),45)
 assert not w.IsWindowVisible(h)
 time.sleep(.5)
 print('Initial QA stage',w.GetWindowText(h),flush=True)
 count=root/'new-file';count.write_text('7')
 no_popup(89)
 signal(h,86)
 time.sleep(.25)
 a=post()
 capture(a,'phone-default')
 signal(h,86);closed()
 no_popup(85)
 print('PASS trusted tray delivery, identity, position, removal and burst pause',flush=True)
 setting(87,'phonePreview',1)
 signal(h,77)
 quiet()
 a=post()
 capture(a,'phone-preview')
 setting(87,'phonePreview',0);closed()
 quiet()
 a=post()
 w.PostMessage(a,0x202,0,0x00150015)
 closed()
 assert not w.IsWindowVisible(h)
 quiet()
 signal(h,79)
 regular=wait(notice)
 signal(h,85);time.sleep(.45)
 assert notice()==regular and 'new file' in w.GetWindowText(regular)
 signal(h,86);time.sleep(.25)
 assert notice()==regular
 signal(h,15);closed()
 a=post()
 signal(h,79)
 wait(lambda:notice() and 'new file' in w.GetWindowText(notice()))
 signal(h,15);closed()
 print('PASS preview toggle, local dismissal and file priority in both orders',flush=True)
 quiet()
 a=post()
 sp.run([base/'notice-probe.exe',str(a),str(p.pid)],timeout=12,check=True)
 closed();quiet()
 setting(87,'phonePreview',1)
 a=post()
 before=pref.read_bytes()
 lock=win32file.CreateFile(str(pref),win32file.GENERIC_READ,win32file.FILE_SHARE_READ,None,win32file.OPEN_EXISTING,0,None)
 try:
  signal(h,87);closed();quiet();no_popup(85)
  assert pref.read_bytes()==before
 finally:lock.Close()
 setting(88,'phone',1)
 a=post()
 w.PostMessage(h,0x2b1,7,0)
 closed();quiet()
 no_popup(85)
 w.PostMessage(h,0x2b1,8,0)
 time.sleep(.3)
 a=post()
 assert w.SendMessage(h,0x8060,0,0)==0
 for i in range(11):
  signal(h,85);time.sleep(1)
 assert not notice()
 assert w.SendMessage(h,0x8060,0,0)==1
 # A reset that cannot commit must still hide phone text immediately.
 quiet()
 setting(87,'phonePreview',1)
 a=post()
 before=pref.read_bytes()
 lock=win32file.CreateFile(str(pref),win32file.GENERIC_READ,win32file.FILE_SHARE_READ,None,win32file.OPEN_EXISTING,0,None)
 try:
  signal(h,84)
  confirm=wait(lambda:window(p.pid))
  assert 'Reset Zeph' in w.GetWindowText(confirm)
  w.PostMessage(confirm,273,6,0)
  closed();quiet();no_popup(85)
  assert pref.read_bytes()==before
 finally:lock.Close()
 assert count.read_text()=='7'
 assert 'PRIVATE' not in pref.read_text(encoding='utf-16-le')
 print('PASS accessibility, failed disable and reset, lock suppression, burst timeout, updater idle and badge isolation',flush=True)
 # Keep the legacy seconds=0 migration/burst test above intact. Exercise the
 # independent regular and phone timers in fresh isolated-profile launches.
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
  wait(lambda:not notice(),seconds+3)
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
 # A regular notice takes priority over an active phone notice.
 phone_notice=post()
 signal(h,79)
 regular=wait(lambda:notice() if notice()!=phone_notice else None)
 assert 'new file' in w.GetWindowText(regular)
 assert not w.IsWindow(phone_notice)
 wait(lambda:not notice(),5)
 for duration in (1,3,5,10,15,30,60):
  restart_timers(duration)
  post();expiry(duration)
 restart_timers(300)
 a=post();time.sleep(12)
 assert notice()==a
 signal(h,86);closed()
 # Zero is phone-specific and means the phone notice lasts until matching removal.
 restart_timers(0)
 a=post();time.sleep(31)
 assert notice()==a
 signal(h,86);closed()
 print('PASS presets, custom timers, 300s early dismissal, indefinite phone removal and popup preemption',flush=True)
finally:
 if 'h' in globals() and w.IsWindow(h):signal(h,9);p.wait(15)
 if page.exists():page.unlink()
 if folder.exists():folder.rmdir()
 run('--trial-remove')
