"""Offline reproduction of Zeph's two-section inbox. No account or network."""
from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',headless=True)
 page=browser.new_page(viewport={'width':1060,'height':720})
 errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.set_default_timeout(8000)
 page.add_init_script("""window.events=[];
 localStorage.setItem('zeph_device_id','a');
 window.chrome.webview={addEventListener(k,f){this[k]=f},postMessage(v){events.push(v)}};
 window.fetch=async url=>({url,ok:true,clone:()=>({json:async()=>({data:[
  {deviceId:'a',nickname:'Home Computer',type:'web',isOnline:true},
  {deviceId:'b',nickname:'Android Phone',type:'android',isOnline:false,lastSeenAt:new Date(Date.now()-300000).toISOString()},
  {deviceId:'c',nickname:'Work Laptop',type:'web',isOnline:false,lastSeenAt:new Date(Date.now()-3600000).toISOString()}]})})});
 window.WebSocket=class extends EventTarget{constructor(url){super();this.url=url}};
 window.theme=dark=>chrome.webview.message({data:{zephPrefs:'1',dark,feedImages:'1'}});
 """+Path('watch.js').read_text(encoding='utf8'))
 html='''<!doctype html><meta charset=utf-8><style>
 *{box-sizing:border-box}body{background:hsl(var(--background));color:hsl(var(--foreground));margin:0 0 0 72px;font:14px Segoe UI}
 body:before{position:fixed;content:"Z";font-weight:bold;font-size:24px;padding:22px;left:0;top:0;bottom:0;color:#eee;background:#111}
 .flex{display:flex}.items-stretch{align-items:stretch}.overflow-hidden{overflow:hidden}.overflow-y-auto{overflow-y:auto}
 .h-full{height:100%}#frame{height:100vh}.justify-between{display:flex;align-items:center;justify-content:space-between}
 .px-5{padding:16px 20px}.px-6{padding:16px 24px}
 h1,h2{margin:0}h1{font-size:24px}h2{font-size:18px}
 .press-scale{background:hsl(var(--primary));color:hsl(var(--primary-foreground));padding:9px 15px;border:none}
 input{background:hsl(var(--surface-high));width:100%;border:0;color:inherit;padding:10px;margin-top:8px}
 article{background:hsl(var(--card));border:1px solid hsl(var(--border));margin-bottom:10px}
 .p-4{padding:16px}section:first-child{width:380px;flex:none}section:last-child{min-width:0;flex:1}
 [data-list-item]{background:none;color:inherit;width:100%;text-align:left;border:0}
 .mx-auto{max-width:720px;margin-inline:auto;flex-direction:column}.shrink-0{flex-shrink:0}
 img{width:100%;flex:none}.truncate{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
 </style>
 <div id="frame" class="h-full"><button hidden>Skip</button><div id="pair" class="flex h-full items-stretch overflow-hidden">
 <section class="overflow-y-auto" aria-label="List"><div class="px-5"><div class="justify-between"><h1 class="font-display">Streams</h1><button class="press-scale" data-shortcut="new">+ New</button></div><input data-shortcut="search" placeholder="Search pushes…"></div>
 <div class="px-5">''' + ''.join('''<article data-testid="push-card" data-push-type="file"><button data-list-item class="p-4"><strong>File</strong><p class="truncate">'''+'Planning-'*10+str(n)+'.png</p></button></article>' for n in range(12)) + '''</div></section>
 <section class="overflow-y-auto" aria-label="Detail"><div class="mx-auto flex h-full w-full flex-col px-6"><h2>File</h2><p class="selectable-text">'''+'ProjectSummary'*8+'''.png</p><img alt="Preview"><p class="selectable-text">'''+'Sample transfer text. '*150+'''</p></div></section></div></div>'''
 page.route('**/*',lambda r:r.fulfill(content_type='text/html',body=html))
 def run(js):return page.evaluate(js)
 def ready():
  page.goto('https://app.zeph.to/')
  run("""theme('1');fetch('https://api.zeph.to/v1/devices');
  const c=document.createElement('canvas');c.width=900;c.height=320;
  const g=c.getContext('2d');g.fillStyle='#456d8e';g.fillRect(0,0,900,320);g.fillStyle='#b9dcec';g.fillRect(110,55,680,210);
  document.querySelector('img').src=c.toDataURL()""")
  run("""const item=document.querySelector('article');item.dataset.pushType='link';
  item.querySelector('button').innerHTML='<div class="flex"><span class="shrink-0 text-xs font-medium">'+('very-long-domain.'.repeat(8))+'example</span><span class="truncate">/path/to/page</span></div>'""")
  page.locator('.mini').first.wait_for()
  page.wait_for_timeout(80)
 def size():
  return run("[...document.querySelectorAll('section')].map(s=>s.offsetWidth)")
 bar=page.locator('[role=separator]')
 def grip():
  r=bar.bounding_box()
  return (r['x']+r['width']/2,r['y']+r['height']/2)
 def drag(dx):
  x,y=grip();page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+dx,y,steps=8);page.mouse.up()
 def check():
  assert bar.count()==1 and page.locator('#zc-devices').count()==1
  assert run("document.querySelector('#zc-devices').offsetHeight<=46")
  assert run("[...document.querySelectorAll('section')].every(s=>s.scrollWidth<=s.clientWidth+1)")
  assert run("document.documentElement.scrollWidth<=innerWidth&&document.documentElement.scrollHeight<=innerHeight")
  assert run("document.querySelector('img').offsetWidth<=document.querySelector('section:last-child').offsetWidth")
  assert run("document.querySelector('.mx-auto').offsetWidth===document.querySelector('.zc-detail').clientWidth")
 def check_edges():
  page.locator('summary').click()
  page.wait_for_timeout(65)
  panel=page.locator('.panel').bounding_box()
  def edges(rect):return (rect['x'],rect['x']+rect['width'])
  expected=edges(page.locator('input').bounding_box())
  for box in [panel,page.locator('article').first.bounding_box()]:
   assert max(abs(a-b) for a,b in zip(edges(box),expected))<=1,(size(),box,expected)
  assert abs(page.locator('summary .icon').bounding_box()['x']-expected[0])<=1
  assert edges(panel)[1]<bar.bounding_box()['x']
  assert page.locator('.panel').evaluate('p=>p.scrollWidth<=p.clientWidth+1')
  assert page.locator('.mini .mobile').count()==1
  assert page.locator('.status').all_text_contents()==['Online','Unknown','Offline']
  check()
  print('Streams / aligned dropdown',size()[0],panel['width'],flush=True)
  if size()[0] in (300,600):page.screenshot(path='aligned-'+str(size()[0])+'.png')
  page.keyboard.press('Escape')
  assert page.locator('summary').evaluate('e=>e.matches(":focus")')
 ready();check()
 page.locator('summary').click()
 x,y=grip();page.mouse.move(x,y);page.mouse.down()
 for dx in (90,-70,0):
  page.mouse.move(x+dx,y,steps=5)
  page.wait_for_timeout(70)
  assert page.locator('.panel').is_visible()
  panel=page.locator('.panel').bounding_box()
  card=page.locator('article').first.bounding_box()
  assert (panel['x'],panel['width'])==(card['x'],card['width'])
 page.mouse.up()
 page.keyboard.press('Escape')
 assert not page.locator('.panel').is_visible()
 widths=[]
 for width in (380,300,355,356,460,600,380):
  drag(width-size()[0]);check_edges()
  widths.append((size()[0],page.locator("input").bounding_box()["width"]))
 assert sorted(widths)==sorted(widths,key=lambda item:(item[1],item[0])),widths
 page.mouse.dblclick(*grip())
 assert size()==[380,598],size()
 page.screenshot(path='split-dark.png')
 page.locator('summary').click()
 assert page.locator('.list').is_visible()
 check()
 assert size()==[380,598]
 page.screenshot(path='split-dropdown.png')
 page.locator('h2').click()
 assert not page.locator('.list').is_visible()
 page.locator('input').fill('Retained search')
 drag(150);check()
 assert size()==[530,448],size()
 assert page.locator('input').input_value()=='Retained search'
 ready();check();check_edges();assert size()==[530,448],size()
 page.set_viewport_size({'width':1440,'height':680});page.wait_for_timeout(150);check();check_edges()
 assert abs(size()[0]-round(530/978*1358))<=1,size()
 bar.focus();page.keyboard.press('Home');check();assert size()[0]==300
 run("theme('0')")
 page.screenshot(path='split-small.png')
 page.keyboard.press('ArrowRight');assert size()[0]==312
 page.keyboard.press('End');check();assert size()[1]==360
 page.keyboard.press('Enter');assert size()[0]==380
 drag(-200);assert size()[0]==300
 page.mouse.dblclick(*grip());assert size()[0]==380
 x,y=grip();page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+100,y)
 page.keyboard.press('Escape');page.mouse.up();assert size()[0]==380
 run("document.querySelector('.zc-stream').scrollTop=80;document.querySelector('.zc-detail').scrollTop=70")
 drag(75)
 assert run("document.querySelector('.zc-stream').scrollTop>0&&document.querySelector('.zc-detail').scrollTop>0")
 run("document.body.insertAdjacentHTML('beforeend','<div data-testid=compose-sheet><textarea>Draft</textarea></div>');document.querySelector('textarea').focus()")
 before=size();drag(100)
 assert size()==before and page.locator('textarea').input_value()=='Draft'
 run("document.querySelector('[data-testid=compose-sheet]').remove();history.replaceState({},'','/settings');document.body.append('')")
 page.wait_for_function("!document.querySelector('.zc-grip')")
 assert page.locator('#zc-devices').count()==0
 run("history.replaceState({},'','/');document.querySelector('h1').textContent='Streams'")
 bar.wait_for()
 assert size()==before
 run("const next=document.querySelector('#pair').cloneNode(true);next.querySelector('.zc-grip').remove();document.querySelector('#pair').replaceWith(next)")
 page.wait_for_timeout(100);check()
 assert not errors,errors
 assert run("!events.some(s=>s==='draft-submit'||s==='file'||s.startsWith('files:'))")
 print('PASS responsive layout, drag limits, reload, keyboard, cancellation, scrolling, draft, navigation and remount',size())
 # Simulate Zeph's keyed file rows and route-driven selection. No live socket.
 run("""history.replaceState({idx:0},'', '/?pushId=old');
 const title=document.querySelector('h1');
 title.insertAdjacentHTML('afterend','<div><button style="width:36px;height:36px;position:relative" aria-label="Notifications"><span style="position:absolute;width:6px;height:6px;background:blue"></span></button></div>');
 const list=document.querySelector('.zc-stream'), detail=document.querySelector('.zc-detail');
 const rows=list.querySelectorAll('article');
 window.calls=0;window.clicked=0;window.missing=false;
 for(const [i,row] of rows.entries()){
   row.dataset.pushType='file';
   row.__reactFiber$test={key:['latest','earlier','manual','old','extra'][i]||'past'+i};
   row.querySelector('button').onclick=()=>clicked++;
 }
 const socket=new WebSocket('wss://ws.zeph.to/');
 window.arrive=(pushId,senderDeviceId='b')=>socket.dispatchEvent(new MessageEvent('message',{
   origin:'wss://ws.zeph.to',data:JSON.stringify({type:'push.new',data:{pushId,senderDeviceId,type:'file',files:[{}]}})}));
 const bell=list.querySelector('[aria-label="Notifications"]');
 window.routes=[];window.refreshes=[];
 window.session={userId:'alice',deviceId:'a',httpClient:{
  async post(path,body){
   if(path!=='/pushes/dismiss-all'||JSON.stringify(body)!=='{}')throw Error('unexpected request');
   calls++;
   return new Promise((resolve,reject)=>{window.finishRead=()=>resolve({data:{dismissedAllAt:'2026-12-28T04:00:00Z'}});window.failRead=reject});
  }
 }};
 bell.__reactFiber$test={memoizedProps:{runtime:session,client:{
  getQueryData(key){if(key.join('.')==='auth.me')return {userId:session.userId}},
  async invalidateQueries({queryKey}){
   refreshes.push(queryKey.join('.'));
   if(queryKey.join('.')==='auth.me')bell.querySelector('span')?.remove();
  }
 }}};
 window.addEventListener('popstate',()=>{
   routes.push(location.href);
   const id=new URLSearchParams(location.search).get('pushId');
   for(const row of rows)row.querySelector('button').setAttribute('aria-current',String(row.__reactFiber$test.key===id));
 });
 rows[3].querySelector('button').focus();list.scrollTop=240;detail.scrollTop=180;
 arrive('earlier');arrive('latest');arrive('earlier');arrive('manual','a')""")
 page.wait_for_function("location.search==='?pushId=latest'&&document.activeElement.getAttribute('aria-current')==='true'")
 assert run("!clicked&&!document.querySelector('.zc-stream').scrollTop&&!document.querySelector('.zc-detail').scrollTop")
 run("""document.body.insertAdjacentHTML('beforeend','<div role=dialog><textarea>Keep draft</textarea></div>');
 document.querySelector('textarea').focus();arrive('manual')""")
 assert page.locator('textarea').input_value()=='Keep draft' and run("location.search==='?pushId=latest'")
 run("""document.querySelector('[role=dialog]').remove();
 history.replaceState({idx:0},'', '/?q=abc');arrive('extra')""")
 assert run("location.search==='?q=abc'")
 run("history.replaceState({idx:0},'', '/?pushId=latest')")
 mark=page.get_by_role('button',name='Mark all as read',exact=True)
 mark.evaluate('b=>b.click()')
 assert run('!calls')
 run("routes.length=0")
 bar.focus();page.keyboard.press('Home')
 page.locator('input').fill('Keep this filter')
 mark.focus()
 run("""document.querySelector('.zc-stream').scrollTop=10;document.querySelector('.zc-detail').scrollTop=96;
 window.measure=()=>[location.href,history.length,...['.zc-stream','.zc-detail','.zc-mark-read','article'].flatMap(sel=>{
   const el=document.querySelector(sel);if(!el)return [null];const r=el.getBoundingClientRect();return [el.scrollTop,r.x,r.y,r.width,r.height]})];
 window.beforeRead=measure();window.shifted=false;
 window.track=()=>{if(JSON.stringify(measure())!==JSON.stringify(beforeRead))shifted=true;requestAnimationFrame(track)};track();""")
 page.screenshot(path='read-before.png')
 page.keyboard.press('Enter')
 page.wait_for_timeout(180)
 assert run("!routes.length&&calls===1&&!shifted"),run("[routes,calls,measure(),beforeRead]")
 page.keyboard.press('Enter')
 run("arrive('past5')")
 page.wait_for_timeout(120)
 assert run("!shifted&&!routes.length&&events.at(-1)==='files:1'"),run("[routes,shifted,events.slice(-3)]")
 run('finishRead()')
 page.wait_for_function("refreshes.length===2")
 page.wait_for_timeout(120)
 assert sorted(run("refreshes"))==['auth.me','pushes']
 assert mark.is_disabled() and run('calls===1&&!clicked&&!routes.length&&!shifted')
 assert page.locator('input').input_value()=='Keep this filter'
 page.screenshot(path='read-after.png')
 run("""document.querySelector('[aria-label="Notifications"]').append(document.createElement('span'))""")
 mark.click()
 run("failRead(Error('denied'))")
 page.locator('[role=alert]').wait_for()
 assert mark.is_enabled() and run("calls===2&&!shifted&&!routes.length")
 page.screenshot(path='read-error.png')
 mark.click()
 run("session.userId='bob';finishRead()")
 page.wait_for_timeout(100)
 assert run("calls===3&&refreshes.length===2&&!routes.length&&!clicked")
 mark.click()
 run("history.replaceState({},'','/notifications');finishRead()")
 page.wait_for_function("refreshes.length===4")
 assert run("location.pathname==='/notifications'&&!routes.length")
 run("history.replaceState({},'','/?pushId=latest');delete session.httpClient.post")
 mark.click()
 page.locator('[role=alert]').wait_for()
 assert run("calls===4&&!routes.length")
 run("""window.requestInbox=()=>chrome.webview.message({data:'open-inbox'});
 requestInbox()""")
 assert run("location.search==='?pushId=latest'&&!routes.length")
 run("""history.replaceState({idx:0},'','/settings/devices');
 document.body.insertAdjacentHTML('beforeend','<div role=dialog><textarea>Keep me</textarea></div>');
 requestInbox()""")
 assert run("location.pathname==='/settings/devices'&&!routes.length")
 run("document.querySelector('[role=dialog]').remove();requestInbox()")
 assert run("location.pathname==='/'&&routes.length===1&&!clicked&&calls===4")
 run("history.replaceState({idx:0},'','/login');requestInbox()")
 assert run("location.pathname==='/login'&&routes.length===1")
 assert not errors,errors
 print('PASS incoming selection, draft and filter protection, stationary bulk read, failure and account switch')
 browser.close()
