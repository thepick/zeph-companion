"""Render the real watch script against a synthetic Zeph inbox with no network."""
from pathlib import Path
from playwright.sync_api import sync_playwright

fixture = r"""
window.sent=[];
Object.defineProperty(Notification,'permission',{value:'denied',configurable:true});
localStorage.setItem('zeph_device_id','this');
window.chrome.webview={addEventListener(k,f){this[k]=f},postMessage(v){if(v.startsWith('phone:'))sent.push(v)}};
window.WebSocket=class extends EventTarget{
 constructor(){super();this.url='wss://ws.zeph.to/'}
 fire(key,action='posted',origin='wss://ws.zeph.to'){
   this.dispatchEvent(new MessageEvent('message',{origin,data:JSON.stringify({type:'ephemeral',
     data:{subtype:'mirror',action,notification:{notificationKey:key,appName:'',timestamp:0},encrypted:{}}})}))
 }
};
window.connect=()=>{window.ws=new WebSocket();ws.dispatchEvent(new Event('open'))};
window.plain=(key,body)=>ws.dispatchEvent(new MessageEvent('message',{origin:'wss://ws.zeph.to',
 data:JSON.stringify({type:'ephemeral',data:{subtype:'mirror',action:'posted',
 notification:{notificationKey:key,appName:'Chat',title:'Alex',body}}})}));
window.optionsFor=(generation='1',preview='0',phone='1')=>chrome.webview.message({data:{
 zephPrefs:'1',phone,phonePreview:preview,phoneGeneration:generation}});
window.render=(key,app='LINE',line='TEST PRIVATE 853',toast=app,age=0)=>{
 const row=document.createElement('div');
 row.className='mx-5 mb-2 flex items-center gap-3 bg-primary/5 border border-primary/10 px-3 py-2.5';
 row.innerHTML='<button type="button"><div><svg></svg></div><div><p class="truncate"></p><p class="truncate"></p></div></button><button aria-label="Close"></button>';
 row.querySelector('p').textContent=app;
 row.querySelector('p+p').textContent=line;
 if(key)row.__reactFiber$sample={return:{return:{key:key+'_'+(Date.now()-age)}}};
 document.body.append(row);
 if(toast){
  const t=document.createElement('div');
  t.innerHTML='<div data-sonner-toast><div data-title></div><div data-description></div></div>';
  t.setAttribute('data-sonner-toaster','');t.querySelector('[data-title]').textContent=toast;
  t.querySelector('[data-description]').textContent=line;document.body.append(t);
 }
 return row;
};
window.rich=(key,title,body,override={})=>{
 const row=render(key,'Chat',title||body);
 const parent=row.__reactFiber$sample.return.return;
 const notification={notificationKey:key,appName:'Chat',title,body,...override};
 parent.return={memoizedState:{next:{memoizedState:{id:parent.key,notification}}}};
 return parent;
};
"""
with sync_playwright() as p:
 b=p.chromium.launch(channel='msedge',headless=True)
 page=b.new_page()
 errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.route('**/*',lambda r:r.fulfill(content_type='text/html',body='<button data-shortcut="new">New</button>'))
 page.add_init_script(fixture+Path('watch.js').read_text(encoding='utf8'))
 page.goto('https://app.zeph.to/')
 def run(js):
  page.evaluate(js)
  page.wait_for_timeout(65)
  assert not errors,errors
 def posts():
  return page.evaluate("sent.filter(s=>s.startsWith('phone:post:'))")
 def fresh():
  page.goto('https://app.zeph.to/')
  run("connect();optionsFor()")
  assert page.evaluate("location.pathname==='/' && Notification.permission==='denied' && localStorage.zeph_device_id==='this'")
 run("connect();optionsFor();ws.fire('id1');render('id1')")
 assert len(posts())==1 and 'LINE' in posts()[0] and 'PRIVATE' not in str(posts()) and 'id1' not in posts()[0],posts()
 run("ws.fire('id1');render('id1')")
 assert len(posts())==1
 run("ws.fire('id1','removed')")
 assert page.evaluate("sent.some(s=>s.startsWith('phone:close:'))")
 run("ws.fire('id1');render('id1')")
 assert len(posts())==2 and 'PRIVATE' not in str(posts())
 fresh()
 run("optionsFor('2','1');ws.fire('id2');render('id2','แชต 🐘')")
 assert len(posts())==1 and 'TEST PRIVATE 853' in posts()[0]
 fresh()
 run(r"""optionsFor('2','1');ws.fire('a');rich('a','Alex','Meet at noon.\nแชต 🐘 '+ 'x'.repeat(320)+' END')""")
 assert posts()[0].endswith('Chat\tAlex\tAlex\nMeet at noon.\nแชต 🐘 '+'x'*320+' END\n'),posts()
 for change in ["{notificationKey:'other'}","{appName:'Other'}","{title:'Pat'}"]:
  fresh()
  run("optionsFor('2','1');ws.fire('a');rich('a','Alex','WRONG',"+change+")")
  assert posts()[0].endswith('Chat\tAlex\n')
 fresh()
 run("optionsFor('2','1');ws.fire('a');rich('a','Alex','WRONG').return.memoizedState.next.memoizedState.id='stale'")
 assert posts()[0].endswith('Chat\tAlex\n')
 fresh()
 run("ws.fire('a');const r=rich('a','Alex','PRIVATE');void Object.defineProperty(r.return,'memoizedState',{get(){window.peeked=true}})")
 assert posts()[0].endswith('Chat\t\n') and not page.evaluate('window.peeked'),(posts(),page.evaluate('window.peeked'))
 fresh()
 run("optionsFor('2','1');ws.fire('a');ws.fire('b');rich('b','Alex','B');rich('a','Alex','A')")
 assert [p.split('\t')[-1] for p in posts()]==['Alex\nA\n','Alex\nB\n']
 fresh()
 run("optionsFor('2','1');ws.fire('a');rich('a','','Sensitive notification content hidden')")
 assert posts()[0].endswith('Chat\tSensitive notification content hidden\n')
 fresh()
 run(r"""optionsFor('2','1');plain('a','Hello\tworld');render('a','Chat','Alex')""")
 assert posts()[0].endswith('Chat\tAlex\tAlex\nHello world\n')
 for other in ('','different'):
  fresh()
  run(f"optionsFor('2','1');plain('a','PRIVATE');rich('a','Alex','{other}')")
  assert posts()[0].endswith('Chat\tAlex\n')
 fresh()
 run(r"""optionsFor('2','1');ws.fire('a');rich('a','T'.repeat(300),'Body')""")
 assert posts()[0].endswith('Chat\t\t'+'T'*300+'\nBody\n')
 fresh()
 run(r"""optionsFor('2','1');ws.fire('a');render('a','Bad\tapp','Alex')""")
 assert not posts()
 for size in (65535,65536,65537):
  fresh()
  run(f"optionsFor('2','1');ws.fire('a');rich('a','','x'.repeat({size}))")
  assert posts()[0].split('\t')[-1]==('x'*size if size<=65536 else 'x'*65535+'…')+'\n'
 fresh()
 run("optionsFor('2','1');ws.fire('a');rich('a','','x'.repeat(65534)+'🐘!')")
 assert posts()[0].endswith('x'*65534+'…\n')
 fresh()
 run("optionsFor('2','1');ws.fire('a');rich('a','Alex','PRIVATE');optionsFor('3','0')")
 assert not posts()
 fresh()
 run("optionsFor('2','1');ws.fire('a');rich('a','Alex','PRIVATE');ws.fire('a','removed')")
 assert not posts()
 print('PASS sender, multiline body, same-title correlation, redaction and privacy')
 for js in [
  "ws.fire('a');render('wrong')",
  "ws.fire('a');render('')",
  "ws.fire('a');render('a','LINE','private','Mail')",
  "ws.fire('a');render('a','LINE','private',null)",
  "ws.fire('a');render('a','LINE','private','LINE',8000)",
  "ws.fire('a');ws.fire('a');render('a')",
  "ws.fire('a');ws.fire('b');render('b');render('a','LINE','unmatched',null)",
  "ws.fire('a');render('a');render('a')",
  "ws.fire('a');ws.fire('a','removed');ws.fire('b');render('a')",
  "ws.fire('a');ws.fire('a','removed');ws.fire('a');render('a')",
  "render('a');ws.fire('a')",
  "ws.fire('a');optionsFor('2','0','0');optionsFor('3');render('a')",
  "ws.fire('a');history.pushState({},'', '/login');render('a')",
  "ws.fire('a');render('a');document.querySelector('[data-sonner-toast]').appendChild(document.createElement('button')).dataset.button=''",
  "ws.fire('a');render('a');document.querySelector('[data-sonner-toaster]').append(document.querySelector('[data-sonner-toast]').cloneNode(true))",
  "optionsFor('2','1');ws.fire('a');render('a');document.querySelector('[data-description]').textContent='mismatched'",
  "ws.fire('a');optionsFor('2');render('a')",
  "ws.fire('a');localStorage.setItem('zeph_device_id','other');render('a')",
  "ws.fire('a');ws.dispatchEvent(new Event('close'));render('a')",
  "ws.fire('a');history.pushState({},'', '/settings');render('a')",
  "ws.fire('a','posted','wss://example.com');render('a')",
  "ws.fire('');render('a')",
  "let prev=ws;connect();prev.fire('a');render('a')",
  "optionsFor('2','1','0');ws.fire('a');render('a')",
  "Object.defineProperty(Notification,'permission',{value:'granted'});ws.fire('a');render('a')",
  "Object.defineProperty(Notification,'permission',{value:'default'});ws.fire('a');render('a')",
  "ws.fire('a');render('a','Bad\\u202ename')",
  "ws.fire('a');render('a','A'.repeat(200))",
 ]:
  fresh();run(js)
  assert not posts(),js
 fresh();run("ws.fire('a')")
 run("render('a')")
 assert len(posts())==1
 fresh();run("ws.fire('a');window.testClock=Date.now()+6000;Date.now=()=>testClock;render('a')")
 assert not posts()
 fresh();run("ws.fire('a');render('a');ws.dispatchEvent(new Event('close'));connect();optionsFor('2')")
 run("ws.fire('b');render('b')")
 assert len(posts())==1
 fresh();run("ws.fire('a');render('a');Object.defineProperty(document.querySelector('p+p'),'textContent',{get(){throw Error('private preview accessed')}})")
 assert len(posts())==1 and 'PRIVATE' not in str(posts())
 fresh()
 run("ws.fire('a');ws.fire('b');render('b');render('a')")
 assert len(posts())==2 and all('PRIVATE' not in p for p in posts())
 run("for(const id of ['1','2'])chrome.webview.message({data:{phoneGeneration:'1',phoneActive:id}})")
 run("chrome.webview.message({data:{phoneGeneration:'1',phoneClosed:'2'}})")
 run("const now=Date.now();Date.now=()=>now+31000;ws.fire('b','removed');ws.fire('a','removed')")
 assert page.evaluate("sent.filter(s=>s.startsWith('phone:close:'))")==['phone:close:1:1']
 fresh()
 run("optionsFor('2','1');ws.fire('a');ws.fire('b');render('b','Mail','second');render('a','Mail','first')")
 assert [p.split('\t')[1].strip() for p in posts()]==['first','second']
 fresh()
 run("ws.fire('a');ws.fire('b');render('b','Later')")
 run("render('a','Earlier')")
 assert len(posts())==2 and ':1:1:' in posts()[0] and ':1:2:' in posts()[1]
 run("ws.fire('a','removed');ws.fire('b','removed')")
 assert page.evaluate("sent.slice(-2)")==['phone:close:1:2','phone:close:1:1']
 fresh()
 run("ws.fire('a');render('a');ws.fire('b');render('b')")
 assert len(posts())==2
 fresh()
 run("ws.fire('a');ws.fire('b');render('a');render('b');window.delayed=document.querySelectorAll('[data-sonner-toaster]')[1];delayed.remove()")
 assert not posts()
 run("document.body.append(delayed)")
 assert len(posts())==2
 fresh()
 run("ws.fire('held');render('held')")
 run("chrome.webview.message({data:{phoneGeneration:'1',phoneActive:'1'}})")
 run("const now=Date.now();Date.now=()=>now+31000;ws.fire('late');render('late')")
 run("ws.fire('late','removed');ws.fire('held','removed')")
 assert page.evaluate("sent.filter(s=>s==='phone:close:1:1').length")==1,'late removal lost'
 fresh()
 run("ws.fire('old');render('old')")
 run("chrome.webview.message({data:{phoneGeneration:'1',phoneActive:'1'}})")
 run("chrome.webview.message({data:{phoneGeneration:'1',phoneClosed:'1'}})")
 run("const now=Date.now();Date.now=()=>now+31000;ws.fire('old','removed')")
 assert not page.evaluate("sent.includes('phone:close:1:1')"),'stale dismissal'
 fresh()
 run("""window.permissionStatus=new EventTarget();
 Object.defineProperty(navigator,'permissions',{value:{query:async()=>permissionStatus}});
 ws.fire('quiet');render('quiet')""")
 run("chrome.webview.message({data:{phoneGeneration:'1',phoneActive:'1'}})")
 run("Object.defineProperty(Notification,'permission',{value:'granted'});permissionStatus.dispatchEvent(new Event('change'))")
 assert page.evaluate("sent.includes('phone:reset:1')"),'held alert survived permission change on quiet page'
 fresh()
 run("""Object.defineProperty(navigator,'permissions',{value:undefined});
 ws.fire('fallback');render('fallback')""")
 run("chrome.webview.message({data:{phoneGeneration:'1',phoneActive:'1'}})")
 run("void Object.defineProperty(Notification,'permission',{value:'granted'})")
 page.wait_for_function("sent.includes('phone:reset:1')",timeout=5000)
 assert not errors,errors
 fresh()
 run("""window.permissionStatus=new EventTarget();
 window.registrations=0;
 for(const [method,delta] of [['addEventListener',1],['removeEventListener',-1]]){
   permissionStatus[method]=function(...args){
     registrations+=delta;return EventTarget.prototype[method].apply(this,args)
   }
 }
 Object.defineProperty(navigator,'permissions',{value:{query:async()=>permissionStatus}});
 window.ack=(kind,id,generation='1')=>chrome.webview.message({data:{phoneGeneration:generation,[kind]:id}});
 ws.fire('one');ws.fire('two');render('one','Mail');render('two','Chat')""")
 run("ack('phoneActive','1');ack('phoneActive','2');ack('phoneClosed','1');ack('phoneClosed','2','old')")
 assert page.evaluate('registrations')==1
 run("ack('phoneClosed','2')")
 assert page.evaluate('registrations')==0
 fresh()
 run("""window.completeQuery=null;
 Object.defineProperty(navigator,'permissions',{value:{query:()=>new Promise(resolve=>window.completeQuery=resolve)}});
 ws.fire('one');render('one')""")
 run("chrome.webview.message({data:{phoneGeneration:'1',phoneActive:'1'}})")
 run("optionsFor('2');completeQuery({addEventListener(){window.leaked=true}})")
 assert not page.evaluate('window.leaked===true')
 fresh()
 run("for(let i=0;i<25;i++)ws.fire('batch-'+i);for(let i=24;i>=0;i--)render('batch-'+i)")
 assert len(posts())==25 and len({p.split(':')[3] for p in posts()})==25
 assert all('PRIVATE' not in p for p in posts())
 print('PASS mirror matching, redaction, permissions, stale sessions and ambiguity')
 fresh()
 run("""window.events=[];
 chrome.webview.postMessage=value=>events.push(value);
 window.configureHistory=gen=>chrome.webview.message({data:{zephPrefs:'1',phone:'0',historyGeneration:gen}});
 window.identify=(userId,deviceId,cached)=>{
  const bell=document.querySelector('[aria-label="Notifications"]');
  bell.__reactFiber$test={memoizedProps:{client:{invalidateQueries(){},getQueryData(){return {userId:cached}}},
   runtime:{httpClient:{},userId,deviceId}}};
  bell.append(' ');
 };
 document.body.insertAdjacentHTML('beforeend','<h1 class="font-display">Streams</h1><div><button aria-label="Notifications"></button></div>');
 identify('first','this','first')""")
 def contexts():
  return page.evaluate("events.filter(s=>s.startsWith('history-'))")
 assert not contexts()
 run("configureHistory('10');document.body.append(' ')")
 assert contexts()==['history-context:10:this:first']
 run("identify('first','this','second')")
 assert contexts()[-1]=='history-context:10:this:'
 run("identify('first','other','first');configureHistory('11')")
 assert contexts()[-1]=='history-context:11:this:'
 run("identify('new:user','this','new:user')")
 assert contexts()[-1]=='history-context:11:this:new%3Auser'
 run("history.pushState({},'', '/settings');localStorage.removeItem('zeph_device_id');document.body.append(' ')")
 assert contexts()[-1]=='history-revoke:11'
 run("history.pushState({},'', '/login');Object.defineProperty(navigator,'onLine',{value:false});document.body.append(' ')")
 assert page.evaluate("events.includes('login')")
 print('PASS history off, identity deduplication, mismatch fallback, encoding, device revocation and offline sign-out')
 b.close()
