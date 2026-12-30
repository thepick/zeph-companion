"""Native history QA. Uses only the QA profile and a synthetic Zeph inbox."""
from pathlib import Path
exec(Path("notification-test.py").read_text(encoding="utf8").split("def exercise")[0])
import win32crypt, win32file
markup=Path("phone-test.py").read_text(encoding="utf8").split('markup="""')[1].split('"""')[0]+"""
<h1 class="font-display">Streams</h1><div><button aria-label="Notifications"></button></div>
<script>
const bell=document.querySelector('[aria-label="Notifications"]');
function assumeUser(u){
 bell.__reactFiber$test={memoizedProps:{client:{invalidateQueries(){},getQueryData(){return {userId:u}}},
  runtime:{userId:u,httpClient:{},deviceId:'offline-test'}}};
 bell.append(document.createTextNode(' '));
}
assumeUser('alice');
function historyTest(code){
 const emit=s=>chrome.webview.postMessage(s);
 switch(code){
  case 100:emit('preview:Private.jpg');emit('files:3');break;
  case 101:emit('upload-done');break;
  case 102:assumeUser('bob');break;
  case 103:assumeUser('');break;
  case 104:assumeUser('alice');break;
  case 105:history.pushState({},'', '/login');Object.defineProperty(navigator,'onLine',{value:false});bell.append(' ');break;
  case 111:history.pushState({},'', '/settings');localStorage.removeItem('zeph_device_id');bell.append(' ');break;
  case 106:for(let i=0;i<204;i++)emit('push');break;
  case 107:emit('offline');break;
  case 108:emit('file');break;
  case 109:emit('preview:C:/Bad.jpg');emit('file');break;
  case 110:emit('preview:First.jpg');emit('file');emit('file');break;
 }
}
</script>"""
folder=root/'fixture'
page=folder/'mirror.html'
pref=root/'preferences.bin'
archive=root/'notification-history.bin'
marker=archive.with_suffix('.erase')
p=None
def start(extra=None):
 global p,h
 if extra is not None:
  pref.write_text('phone=1\nphonePreview=1\npreview=1\nupdates=0\nfullscreen=1\nsound=0\n'+extra,encoding='utf-16-le',newline='\n')
 p=sp.Popen([app,'--tray'])
 h=wait(getwindow)
 wait(lambda:any(t in w.GetWindowText(h) for t in ('Inbox open','qa:options')),45)
 time.sleep(.75)
def stop():
 if p and p.poll() is None:
  signal(h,9)
  assert p.wait(16)==0
def send(id,delay=.22):
 w.SendMessageTimeout(h,273,id,0,2,10000)
 if delay:time.sleep(delay)
def rows(user='alice'):
 send(122,.05)
 raw=archive.read_bytes()
 assert all(s.encode(enc) not in raw for s in ['Private.jpg','PRIVATE TEST','offline-test'] for enc in ['utf8','utf-16-le'])
 lines=win32crypt.CryptUnprotectData(raw,None,None,None,0)[1].decode('utf-16-le').split('\n')
 assert lines[:2]==['ZephHistory1','offline-test:'+user] and lines[-1]=='',lines[:2]
 data=[line.split('\t') for line in lines[2:-1]]
 assert all(len(row)==7 for row in data)
 assert all(int(a[0])<int(b[0]) for a,b in zip(data,data[1:]))
 return data
def show():
 send(18)
 win=wait(lambda:forproc(p.pid,'ZephCompanion.History'))
 time.sleep(.8)
 return win
def click(win,label):
 assert not uia(win,f"""$n=Find-UIItem '{label}' 'Button'
 $n.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()""")
 time.sleep(.3)
def locked(yes):
 w.SendMessageTimeout(h,0x2b1,7 if yes else 8,0,2,10000)
 time.sleep(.45)
run('--trial-install')
try:
 folder.mkdir()
 page.write_text(markup,encoding='utf8')
 start('')
 send(100);send(122)
 assert not archive.exists()
 send(127,.65)
 for cmd in (79,80,81,15,122):send(cmd,.05)
 assert not archive.exists()
 send(85,.85);send(86);send(100);send(101);send(15)
 data=rows()
 assert [r[3] for r in data]==['phone','files','files'],data
 assert 'LINE' in data[0][4] and '3 new files' in data[1][5] and not any(r[-1] for r in data)
 print('PASS opt-in, test suppression, phone removal, grouped files, upload and default redaction')
 count=root/'new-file'
 before=count.read_bytes()
 panel=show()
 capture(panel,'history-native')
 assert not uia(panel,"""$box=Find-UIItem 'New only' 'CheckBox'
 $box.GetCurrentPattern([System.Windows.Automation.TogglePattern]::Pattern).Toggle()""")
 click(panel,'Mark reviewed')
 assert all(r[2]=='0' for r in rows()) and count.read_bytes()==before
 click(panel,'Reset filters and search')
 click(panel,'Delete Files received')
 assert len(rows())==2 and count.read_bytes()==before
 locked(True)
 assert not w.IsWindow(panel)
 send(100)
 locked(False)
 assert len(rows())==2
 stop();start()
 send(108)
 assert [r[2] for r in rows()]==['0','0','1']
 print('PASS native panel, review, delete, independent badge, session lock and restart')
 send(103,.55);send(101)
 assert len(rows())==3
 panel=show()
 assert not uia(panel,"""$n=Find-UIItem 'Delete Transfer complete' 'Button'
 $q=[System.Windows.Automation.PropertyCondition]::new([System.Windows.Automation.AutomationElement]::NameProperty,'Delete Files received')
 if($root.FindAll([System.Windows.Automation.TreeScope]::Descendants,$q).Count){throw 'Saved account data leaked'}""")
 send(104,.55)
 assert not w.IsWindow(panel) and len(rows())==3
 send(102,.6)
 assert not archive.exists()
 send(100)
 assert len(rows('bob'))==1
 send(105)
 assert not archive.exists()
 print('PASS temporary session, same-account restoration, account switch, sign-out')
 stop()
 start('history=1\nhistoryNames=1\nhistoryMessages=1\nhistoryHours=1\n')
 send(85,.9);send(100);send(109)
 data=rows()
 assert [r[-1] for r in data]==['PRIVATE TEST 853','Private.jpg',''],data
 send(110)
 assert [r[-1] for r in rows()[-2:]]==['First.jpg','']
 send(124);send(125)
 assert not any(r[-1] for r in rows())
 send(120);send(122)
 assert not archive.exists()
 send(128);send(106,1.2)
 data=rows()
 assert len(data)==200 and all(r[4]=='New item' for r in data)
 send(15);send(126);send(101);send(122)
 assert not archive.exists()
 stop()
 print('PASS preview opt-ins, safe filenames, retroactive redaction, expiry, burst cap and session mode')
 archive.write_bytes(b'invalid protected file')
 start('history=1\nhistoryFiles=0\n')
 assert not archive.exists()
 send(100);send(122)
 assert not archive.exists()
 send(107,.45)
 assert [r[3] for r in rows()]==['system']
 handle=win32file.CreateFile(str(archive),win32file.GENERIC_READ,win32file.FILE_SHARE_READ,None,win32file.OPEN_EXISTING,0,None)
 try:
  send(123)
  assert marker.exists()
 finally:handle.Close()
 send(122)
 assert not archive.exists() and not marker.exists()
 print('PASS corrupt store, category exclusion, disconnect alert and locked-file cleanup retry')
 stop()
 start('history=1\n')
 send(100);assert len(rows())==1
 panel=show()
 click(panel,'Clear all')
 send(101)
 click(panel,'Delete all')
 assert [r[4] for r in rows()]==['Transfer complete']
 click(panel,'Settings')
 settings=wait(lambda:forproc(p.pid,'ZephCompanion.Settings'))
 time.sleep(.95)
 assert not uia(settings,"$n=Find-UIItem 'Open history' 'Button'")
 print('PASS clear confirmation boundary and History to Settings navigation')
 send(111,.55)
 assert not archive.exists()
 stop();start()
 send(100);assert len(rows())==1
 stop()
finally:
 stop()
 page.unlink(missing_ok=True)
 folder.rmdir()
 run('--trial-remove')
assert not root.exists()
print('PASS uninstall cleanup')
