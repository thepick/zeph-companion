# Test the real WebView script against a simulated Zeph page, without a live login.
from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',headless=True)
 page=b.new_page(viewport={'width':380,'height':630})
 errors=[]
 page.on("pageerror",lambda e:errors.append(str(e)))
 page.route('**/*',lambda r:r.fulfill(content_type='text/html',body='''<!doctype html><meta charset=utf-8><style>
 body{margin:0;background:hsl(var(--background));color:hsl(var(--foreground));font:14px Segoe UI}
 .px-5{padding:20px}.justify-between{display:flex;justify-content:space-between;align-items:center}
 h1{font-size:24px;margin:0}.press-scale{background:hsl(var(--primary));color:hsl(var(--primary-foreground));padding:9px 15px;border:none}
 .search{margin-top:8px;background:hsl(var(--surface-high));padding:8px;border-radius:6px}</style>
 <div class="px-5"><div class="justify-between"><h1 class="font-display">Streams</h1><button data-shortcut="new" class="press-scale">+ New</button></div>
 <div class="search">Search pushes…</div></div>'''))
 page.clock.install()
 page.add_init_script("""window.sent=[];localStorage.setItem('zeph_device_id','here');
 window.chrome.webview={addEventListener(k,f){this[k]=f},postMessage(v){sent.push(v)}};
 window.WebSocket=class extends EventTarget{
   constructor(){super();this.url='wss://ws.zeph.to/'}
   fire(type,id,origin='wss://ws.zeph.to'){this.dispatchEvent(new MessageEvent('message',{origin,data:JSON.stringify({type,data:{deviceId:id}})}))}
 };
 window.data=[
 {deviceId:'work',type:'web',nickname:'Work PC',lastSeenAt:new Date(Date.now()-2*86400000).toISOString(),isOnline:false},
 {deviceId:'here',type:'web',nickname:'Home PC',isOnline:false},
 {deviceId:'phone',type:'android',nickname:'Android phone',isOnline:true}];
 window.jobs=[];
 window.fetch=url=>new Promise(resolve=>jobs.push(rows=>resolve({ok:true,url,clone:()=>({json:async()=>({data:rows})})})));
 window.snapshot=()=>fetch('https://api.zeph.to/v1/devices');
 window.apply=(rows=data)=>{snapshot();jobs.shift()(rows)};
 window.connect=()=>{window.ws=new WebSocket();ws.dispatchEvent(new Event('open'))};
 window.theme=dark=>chrome.webview.message({data:{zephPrefs:'1',dark}});
 """+Path('watch.js').read_text(encoding='utf8'))
 page.goto('https://app.zeph.to/')
 page.set_default_timeout(3500)
 def run(s):return page.evaluate(s)
 def states():return page.locator('#zc-devices .status').all_text_contents()
 run("""window.refreshes=0;
 document.querySelector('.justify-between').__reactFiber$test={return:{memoizedProps:{client:{
  getQueryState:k=>k.join('/')==='devices/all'?{}:undefined,
  refetchQueries:async(q,opts)=>{
    if(!q.exact||q.type!=='active'||q.queryKey.join('/')!=='devices/all'||opts.cancelRefetch!==false)throw Error('Unexpected query');
    refreshes++;apply()
  }
 }}}};
 connect();theme('1')""")
 page.locator('#zc-devices .mini').first.wait_for(timeout=6000)
 assert not page.locator('details').evaluate('e=>e.open')
 page.locator('summary').click()
 assert run('refreshes')==1
 page.locator('#zc-devices button').click()
 assert run('refreshes')==2
 assert states()==['Online','Online','Offline'],states()
 assert page.locator('details').evaluate('e=>e.open')
 assert page.locator('.entry').first.locator('strong').inner_text()=='Home PC'
 assert page.locator('.entry').first.locator('small').inner_text()=='This PC'
 assert 'Last seen' in page.locator('.status').last.get_attribute('title')
 assert page.locator('a').get_attribute('href')=='/settings/devices'
 assert run("sent.every(s=>!s.includes('work')&&!s.includes('phone\\nwork'))")
 page.screenshot(path='devices-dark.png')
 run("theme('0')")
 page.screenshot(path='devices-light.png')
 page.locator('summary').focus()
 page.keyboard.press('Escape')
 assert not page.locator('details').evaluate('e=>e.open')
 run("ws.fire('device.offline','phone')")
 assert states()==['Online','Offline','Unknown']
 assert not page.locator('details').evaluate('e=>e.open')
 page.screenshot(path='devices-compact.png')
 before=page.locator('.mini').last.get_attribute('title')
 page.clock.fast_forward(300000)
 run("ws.fire('device.offline','phone')")
 assert page.locator('summary').evaluate('e=>e.matches(":focus")')
 run('''ws.dispatchEvent(new MessageEvent('message',{origin:'wss://ws.zeph.to',data:JSON.stringify({
   type:'push.new',data:{senderDeviceId:'phone',pushId:'test',type:'file',files:[{fileName:'sample.zip'}]}})}));
   apply(data.map(d=>d.deviceId==='phone'?{...d,isOnline:false,lastSeenAt:new Date(Date.now()-3600000).toISOString()}:d))''')
 assert run("sent.includes('files:1')")
 assert states()[-1]=='Unknown'
 assert page.locator('.mini').last.get_attribute('title')==before
 assert 'Last seen' not in page.locator('summary').inner_text()
 assert 'Work PC Offline' in page.locator('summary').get_attribute('aria-label')
 assert 'Android phone Unknown' in page.locator('summary').get_attribute('aria-label')
 assert page.locator('.mini .offline').count()==1
 assert page.locator('.mini .mobile').count()==1
 page.set_viewport_size({'width':980,'height':600})
 page.locator('details').evaluate('e=>e.open=true')
 panel=page.locator('.panel').bounding_box()
 search=page.locator('.search').bounding_box()
 assert (panel['x'],panel['width'])==(search['x'],search['width']),(panel,search)
 page.screenshot(path='devices-status.png')
 page.locator('details').evaluate('e=>e.open=false')
 page.set_viewport_size({'width':380,'height':630})
 run("ws.fire('device.online','phone')")
 assert states()==['Online','Online','Offline']
 run("apply([...data,{deviceId:'future',type:'android',isOnline:false,lastSeenAt:new Date(Date.now()+7200000).toISOString()},{deviceId:'invalid',type:'ios',isOnline:false,lastSeenAt:'n/a'}])")
 assert states()[-2:]==['Unknown']*2
 run("apply([...data,{deviceId:'boundary',type:'ios',isOnline:false,lastSeenAt:new Date(Date.now()-86370000).toISOString()}])")
 assert states()[-1]=='Unknown'
 page.clock.fast_forward(31000)
 assert states()[-1]=='Unknown' and page.locator('.mini .mobile').count()==0 and page.locator('.list .mobile').count()==1,states()
 run('''apply([data[1],...['web','windows','chrome'].map(type=>({deviceId:type,type,isOnline:false,lastSeenAt:new Date(Date.now()-60000).toISOString()})),{deviceId:'linux',type:'linux',isOnline:false},{deviceId:'noStatus',type:'web',lastSeenAt:new Date().toISOString()}])''')
 assert states()==['Online','Offline','Offline','Offline','Offline','Unknown'],states()
 assert 'Last seen' in page.locator('.status').nth(1).get_attribute('title')
 assert page.locator('.mobile').count()==0
 run("ws.fire('device.online','windows')")
 assert states()[1]=='Online'
 run("ws.fire('device.offline','windows')")
 assert states()[2]=='Offline' and page.locator('.mobile').count()==0
 run('apply()')
 page.locator('summary').focus()
 page.keyboard.press('Enter')
 assert page.locator('details').evaluate('e=>e.open')
 run("snapshot();ws.fire('device.online','work');jobs.shift()(data)")
 assert page.locator('.entry').nth(1).locator('strong').inner_text()=='Work PC'
 run("apply(data.map(({isOnline,...rest})=>rest))")
 assert page.locator('.entry').nth(1).locator('strong').inner_text()=='Work PC'
 assert states()[1]=='Online'
 run("snapshot();snapshot();jobs.pop()(data);jobs.shift()([])")
 assert states()==['Online','Online','Offline']
 run("ws.fire('device.offline','phone','wss://unrelated.invalid')")
 assert states()==['Online','Online','Offline']
 run("window.old=ws;ws.dispatchEvent(new Event('close'))")
 assert states()==['Unknown']*3,states()
 run("connect();old.fire('device.online','work')")
 assert states()==['Online','Unknown','Unknown'],states()
 run("apply(data.concat([{deviceId:'extra',nickname:'<img src=x>','type':'ios',lastSeenAt:new Date().toISOString()}]))")
 assert states()==['Online','Online','Offline','Unknown']
 assert page.locator('#zc-devices img').count()==0
 run("apply([...data,{deviceId:'other',nickname:'LongDeviceName'.repeat(8),type:'android'}])")
 run("apply([data[1],...['phoneA','phoneB'].map(deviceId=>({deviceId,nickname:deviceId,type:'android',isOnline:false,lastSeenAt:new Date(Date.now()-45*60000).toISOString()}))])")
 for w in [280,330,400,770,801,850,950]:
  page.set_viewport_size({'width':w,'height':570})
  for opened in [True,False]:
   page.locator('details').evaluate('(el,v)=>el.open=v',opened)
   assert run("document.documentElement.scrollWidth<=innerWidth")
   assert page.locator('summary').evaluate('el=>el.scrollWidth<=el.clientWidth')
   if w>=801:
    assert page.locator('.mini').evaluate_all('els=>els.every(el=>el.scrollWidth<=el.clientWidth+1 && el.querySelector("b").offsetWidth>=24)'),w
 page.locator('summary').click()
 run("apply(data.filter(d=>d.deviceId!=='here'))")
 assert states()==[]
 run('apply();connect()')
 assert states()==['Online','Unknown','Unknown'],states()
 run("""document.body.insertAdjacentHTML('beforeend','<div data-testid="compose-sheet"><textarea>Draft</textarea></div>'); document.querySelector('textarea').focus();ws.fire('device.offline','phone')""")
 assert run("document.activeElement.value==='Draft'")
 run("document.querySelector('#zc-devices').shadowRoot.querySelector('a').click()")
 assert page.url=='https://app.zeph.to/'
 run("""document.querySelector('[data-testid="compose-sheet"]').remove();
 ws.fire('device.online','phone');
 localStorage.setItem('zeph_device_id','otherAccount');
 apply([{deviceId:'otherAccount',nickname:'New PC',type:'web'},{deviceId:'phone',nickname:'Different phone',type:'android'}])""")
 assert states()==['Unknown','Unknown'],states()
 assert 'Home PC' not in page.locator('#zc-devices .list').text_content()
 run("snapshot();history.replaceState({},'', '/login');document.body.replaceChildren()")
 run("jobs.shift()(data)")
 assert page.locator('#zc-devices').count()==0
 assert not errors,errors
 print('PASS device identity, live state, freshness, stale connections, overflow, themes, keyboard, draft protection, sign-out')
 b.close()
