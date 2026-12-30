from pathlib import Path
from playwright.sync_api import sync_playwright
from settings_fixture import settings_fixture
with sync_playwright() as pw:
 b,page,errors=settings_fixture(pw)
 page.evaluate("""() => {
  window.sent=[];
  const send=chrome.webview.postMessage.bind(chrome.webview);
  chrome.webview.postMessage=m=>{sent.push(m);send(m)};
 }""")
 page.locator('nav button').nth(1).click()
 tabs=page.get_by_role('tab')
 assert tabs.all_text_contents()==['Alerts','Timing & position','History']
 assert page.get_by_role('tabpanel').count()==1
 page.locator('#alertsTab').focus()
 for key,target in [('ArrowLeft','history'),('Home','alerts'),('End','history'),('ArrowRight','alerts'),('ArrowRight','timing')]:
  page.keyboard.press(key)
  assert page.evaluate("document.activeElement.id")==target+'Tab'
  assert page.locator('#'+target+'Tab').get_attribute('aria-selected')=='true'
  assert page.get_by_role('tabpanel').get_attribute('id')==target+'Panel'
  assert page.locator('main').evaluate('m=>m.scrollTop')==0
 page.keyboard.press('Tab')
 assert page.evaluate("document.activeElement.id")=='monitor'
 assert page.locator('#testPhone').is_enabled()
 assert page.locator('main').evaluate('m=>m.scrollHeight===m.clientHeight')
 page.evaluate("chrome.webview.fn({data:{...fixture,showHistorySettings:'1'}})")
 assert page.locator('#history').is_visible() and page.locator('#historyOpen').is_hidden()
 assert page.locator('.row:visible').count()==1 and not page.evaluate('sent.length')
 page.locator('#alertsTab').click()
 page.locator('#alerts').uncheck()
 assert page.locator('#history').is_enabled() and page.locator('#badge').is_enabled()
 page.locator('#clear').click()
 assert page.evaluate("sent.at(-1)")=='action:clear'
 page.locator('#timingTab').click()
 for test in ('testPhone','test'):
  page.locator('#'+test).click()
  assert page.evaluate("sent.at(-1)")=='action:'+test
 page.locator('#alertsTab').click()
 page.locator('#alerts').check()
 page.locator('#phone').check()
 page.locator('#timingTab').click()
 page.locator('#phoneSeconds').select_option('custom')
 page.locator('#phoneSecondsValue').fill('73')
 page.locator('#historyTab').click()
 page.locator('nav button').first.click()
 page.locator('nav button').nth(1).click()
 page.locator('#timingTab').click()
 assert page.locator('#phoneSecondsValue').input_value()=='73' and page.evaluate('fixture.phoneSeconds')=='5'
 page.locator('#phoneSecondsValue').press('Escape')
 assert page.evaluate("document.activeElement.id")=='phoneSeconds'
 page.locator('#seconds').select_option('custom')
 page.locator('#secondsValue').fill('81')
 page.locator('nav button').nth(3).click()
 page.locator('#reset').click()
 assert page.evaluate('sent.at(-1)')=='action:reset'
 # A canceled reset sends no confirmation and must leave the draft alone.
 page.locator('nav button').nth(1).click()
 page.locator('#timingTab').click()
 assert page.locator('#secondsValue').input_value()=='81'
 page.locator('nav button').nth(3).click()
 page.locator('#reset').click()
 page.evaluate("chrome.webview.fn({data:{msg:'Could not save defaults.'}})")
 page.locator('#dismiss').click()
 page.locator('nav button').nth(1).click()
 page.locator('#timingTab').click()
 assert page.locator('#secondsValue').input_value()=='81'
 page.locator('nav button').nth(3).click()
 page.locator('#reset').click()
 page.evaluate("chrome.webview.fn({data:{defaultsRestored:true}});chrome.webview.fn({data:{...fixture}})")
 page.locator('nav button').nth(1).click()
 page.locator('#timingTab').click()
 assert page.locator('#secondsValue').is_hidden() and page.locator('#test').is_enabled()
 assert page.locator('#seconds').is_enabled() and page.locator('#seconds').input_value()=='5'
 # A failed write can arrive after the user has left Notifications.
 page.locator('#seconds').select_option('custom')
 page.locator('#secondsValue').fill('133')
 page.evaluate("window.realSend=chrome.webview.postMessage;chrome.webview.postMessage=m=>sent.push(m);void 0")
 page.locator('#secondsValue').press('Enter')
 page.locator('nav button').first.click()
 page.evaluate("""() => {
  chrome.webview.postMessage=window.realSend;
  chrome.webview.fn({data:{...fixture}});
  chrome.webview.fn({data:{failed:'seconds'}});
 }""")
 page.locator('#dismiss').click()
 page.locator('nav button').nth(1).click()
 page.locator('#timingTab').click()
 page.locator('#seconds').select_option('custom')
 assert page.locator('#secondsValue').input_value()=='133'
 page.locator('#secondsValue').press('Escape')
 print('PASS keyboard tabs, disabled history, tray, samples, and draft preservation',flush=True)
 for key,other,test in [('seconds','phoneSeconds','test'),('phoneSeconds','seconds','testPhone')]:
  control=page.locator('#'+key)
  number=page.locator('#'+key+'Value')
  action=page.locator('#'+test)
  for preset in ['3','5','10','15','30','60','0']:
   control.select_option(preset)
   assert control.input_value()==preset and page.evaluate('k=>fixture[k]',key)==preset
   assert page.locator('#'+other).input_value()=='5'
  assert 'updates' in page.locator('#hint-'+key).inner_text()
  control.select_option('custom')
  assert number.is_visible() and action.is_disabled()
  for invalid in ('','0','-1','1.5','1e2','301','999999'):
   number.fill(invalid)
   number.press('Enter')
   assert number.get_attribute('aria-invalid')=='true'
   assert page.evaluate('k=>fixture[k]',key)=='0'
  number.press('Escape')
  assert control.input_value()=='0' and not number.is_visible()
  for valid in ('1','300','47'):
   control.select_option('custom')
   number.fill(valid)
   page.evaluate("chrome.webview.fn({data:{...fixture,saved:false}})")
   assert number.input_value()==valid
   number.press('Enter')
   assert control.input_value()==valid and page.evaluate('k=>fixture[k]',key)==valid
  action.click()
  assert page.evaluate('sent.at(-1)')=='action:'+test
  control.select_option('custom')
  number.fill('125')
  number.locator('../..').get_by_text('Cancel',exact=True).click()
  assert control.input_value()=='47'
  page.evaluate("""() => {window.goodSend=chrome.webview.postMessage;chrome.webview.postMessage=m=>{
   chrome.webview.fn({data:{...fixture,saved:false}});chrome.webview.fn({data:{failed:m.split(':')[1]}})
  }}""")
  control.select_option('15')
  assert control.input_value()=='47' and '47 seconds' in page.locator('#save').inner_text()
  control.select_option('custom')
  number.fill('123')
  number.press('Enter')
  assert control.input_value()=='47'
  control.select_option('custom')
  assert number.input_value()=='123'
  number.press('Escape')
  page.evaluate("() => { chrome.webview.postMessage=goodSend }")
  control.select_option('5')
 page.locator('#alertsTab').click()
 page.locator('#phone').uncheck()
 page.locator('#historyTab').click()
 history=page.locator('#history')
 assert history.get_attribute('role')=='switch' and not history.is_checked()
 assert page.locator('#historyHours').input_value()=='24'
 assert page.locator('#historyHours').locator('option').all_text_contents()==['1 hour','6 hours','24 hours','3 days','7 days','Until cleared']
 assert page.locator('#historyLimit').input_value()=='200'
 assert page.locator('#historyRemember').is_checked()
 for key in ('historyHours','historyLimit','historyPhone','historyFiles','historySystem','historyMessages','historyNames','historyOpen'):
  assert page.locator('#'+key).is_disabled()
  assert page.locator('#'+key).is_hidden()
 assert 'Turning history off deletes' in page.locator('#hint-history').inner_text()
 assert 'Dismissed alerts stay' in page.locator('#hint-history').inner_text()
 assert 'verified account' in page.locator('#hint-historyOpen').inner_text()
 history.check()
 assert page.locator('#historyHours').is_enabled() and page.locator('#historyLimit').is_enabled()
 assert page.locator('#historyMessages').is_disabled() and page.locator('#historyNames').is_disabled()
 page.locator('#alertsTab').click()
 page.locator('#phone').check()
 page.locator('#phonePreview').check()
 page.locator('#historyTab').click()
 page.locator('#historyPhone').uncheck()
 assert page.locator('#historyMessages').is_disabled()
 page.locator('#historyPhone').check()
 assert page.locator('#historyMessages').is_enabled()
 page.locator('#historyMessages').check()
 page.locator('#alertsTab').click()
 page.locator('#preview').check()
 page.locator('#historyTab').click()
 assert page.locator('#historyNames').is_enabled()
 page.locator('#historyNames').check()
 page.locator('#historyFiles').uncheck()
 # The native privacy rules remove the opt-in along with stored names.
 page.evaluate("fixture.historyNames='0';chrome.webview.fn({data:{...fixture}})")
 assert page.locator('#historyNames').is_disabled()
 page.locator('#historyFiles').check()
 assert page.locator('#historyNames').is_enabled()
 assert not page.locator('#historyNames').is_checked()
 page.locator('#historyNames').check()
 page.locator('#historyHours').select_option('168')
 page.locator('#historyLimit').select_option('500')
 assert page.evaluate("fixture.historyHours==='168'&&fixture.historyLimit==='500'")
 assert 'Filenames are saved only when' in page.locator('#hint-historyNames').inner_text()
 assert 'Message text is saved only when' in page.locator('#hint-historyMessages').inner_text()
 page.evaluate("chrome.webview.fn({data:{...fixture,showHistorySettings:'1'}})")
 assert page.locator('h1').inner_text()=='Notifications'
 assert page.evaluate("document.activeElement.id==='historyHeading'")
 page.locator('#historyOpen').click()
 assert page.evaluate("sent.at(-1)")=='action:history'
 page.screenshot(path='notification-history.png')
 page.locator('#alertsTab').click()
 assert 'removes saved message text' in page.locator('#hint-phonePreview').inner_text()
 assert 'removes saved filenames' in page.locator('#hint-preview').inner_text()
 page.locator('#phonePreview').uncheck()
 page.locator('#preview').uncheck()
 page.locator('#phone').uncheck()
 page.evaluate("fixture.historyNames=fixture.historyMessages='0';chrome.webview.fn({data:{...fixture}})")
 page.locator('#historyTab').click()
 assert not page.locator('#historyMessages').is_checked() and not page.locator('#historyNames').is_checked()
 history.uncheck()
 assert page.locator('#historyHours').is_disabled() and page.locator('#historyOpen').is_disabled()
 print('PASS history defaults, privacy, opt-in categories, duration/limit, navigation and action',flush=True)
 print('PASS separate presets, custom validation, cancel, refresh, sample actions and failed saves',flush=True)
 for w,h in [(940,705),(640,510),(520,460)]:
  page.set_viewport_size({'width':w,'height':h})
  for i in range(4):
   page.locator('nav button').nth(i).click()
   assert page.locator('h1').text_content()==page.locator('nav button').nth(i).text_content()
   assert page.evaluate("document.querySelector('main').scrollWidth<=document.querySelector('main').clientWidth")
   page.mouse.move(w-10,5)
   page.wait_for_timeout(180)
   if w==940 or i==2:page.screenshot(path=f'ui-{w}-{i}.png')
   if i==0:
    page.locator('#start').uncheck()
    assert page.locator('#open').is_disabled()
    page.locator('#start').check()
   if i==2:
    assert page.locator('#feedImages').is_checked() and not page.locator('#auto').is_checked()
    page.locator('#feedImages').focus()
    page.keyboard.press('Space')
    assert not page.locator('#feedImages').is_checked()
    assert page.evaluate("document.activeElement.id==='feedImages'")
    page.locator('#auto').check()
    page.locator('nav button').first.click()
    page.locator('nav button').nth(2).click()
    assert not page.locator('#feedImages').is_checked() and page.locator('#auto').is_checked()
    page.locator('#auto').uncheck()
    page.locator('#feedImages').check()
    page.locator('#recipient').select_option('Android Phone')
    page.locator('#remember').check()
    assert page.locator('#recipient').is_disabled()
    page.locator('#remember').uncheck()
    assert page.locator('#recipient').input_value()=='Android Phone'
    page.locator('#transferAlerts').press('Enter')
    assert page.evaluate("document.activeElement.id==='complete'")
    assert page.evaluate("""() => {
     const box=document.activeElement.getBoundingClientRect();
     return box.top>=document.querySelector('header').getBoundingClientRect().bottom && box.bottom<=innerHeight
    }""")
    y=page.locator('main').evaluate('e=>e.scrollTop')
    page.keyboard.press('Space')
    assert page.evaluate("document.activeElement.id==='complete'")
    assert page.locator('main').evaluate('e=>e.scrollTop')==y
   if i==3:
    assert page.locator('#clear,#test').count()==0
    assert 'clear notification history' in page.locator('#hint-reset').inner_text()
    check=page.locator('#checkUpdate')
    frequency=page.locator('#weekly')
    assert frequency.locator('option').all_text_contents()==['Daily','Weekly']
    assert frequency.input_value()=='0'
    frequency.select_option('1')
    assert page.evaluate('fixture.weekly')=='1'
    page.locator('nav button').first.click()
    page.locator('nav button').nth(3).click()
    assert frequency.input_value()=='1'
    frequency.select_option('0')
    page.evaluate("""window.originalPost=window.chrome.webview.postMessage;window.sent=[];window.chrome.webview.postMessage=m=>{sent.push(m)};
      window.displayUpdate=props=>window.chrome.webview.fn({data:{...window.fixture,...props}});void 0""")
    notes=page.locator('#whatsNew')
    changes=Path('whats-new.txt').read_text(encoding='utf8').splitlines()
    page.evaluate("displayUpdate({updates:'1',weekly:'1',checkedAt:'1800000000',checkDue:'1800604800'})")
    hint=page.locator('#hint-weekly')
    assert 'Last checked' in hint.inner_text() and 'Next check' in hint.inner_text()
    page.screenshot(path=f'schedule-{w}.png')
    page.evaluate("displayUpdate({updates:'1',weekly:'1',checkedAt:'1800000000',checkDue:'1800003600',retryCheck:'1'})")
    assert 'Retry' in hint.inner_text() and 'Last attempt' in hint.inner_text()
    for auto in ['0','1']:
     page.evaluate("auto=>displayUpdate({saved:false,updates:auto,dark:auto,scheduleUnsaved:'1',checkDue:'1800604800'})",auto)
     assert 'this session only' in page.locator('#hint-checkUpdate').inner_text()
     assert check.is_enabled()
     assert page.locator('#hint-checkUpdate').evaluate("e=>e.scrollWidth<=e.clientWidth")
     page.screenshot(path=f'unsaved-{w}-{auto}.png')
     page.evaluate("auto=>displayUpdate({updates:auto,scheduleUnsaved:'0'})",auto)
     assert 'this session only' not in page.locator('#hint-checkUpdate').inner_text()
    for auto in ['0','1']:
     page.evaluate("auto=>displayUpdate({updates:auto})",auto)
     assert frequency.is_disabled()==(auto=='0')
     assert check.inner_text()=='Check for updates'
     check.click()
     assert page.evaluate("sent.at(-1)")=='action:checkUpdate'
     page.evaluate("displayUpdate({checking:'1',updateText:'Checking GitHub for a newer version…'})")
     assert check.is_disabled()
     page.evaluate("""auto=>displayUpdate({updates:auto,checking:'0',updateAvailable:'1',
       updateText:'Version 2026.12.28.0102 is available. Zeph will close Settings and restart for you.'})""",auto)
     assert notes.is_hidden() and check.is_enabled() and check.inner_text()=='Update and restart'
     page.evaluate("""([auto,lines])=>displayUpdate({updates:auto,dark:auto,updateAvailable:'1',
       updateNotes:lines.join('\\n'),updateText:'Version 2026.12.28.0102 is available. Zeph will restart for you.'})""",[auto,changes])
     assert notes.is_visible() and notes.locator('li').all_text_contents()==changes
     assert notes.evaluate('e=>e.scrollWidth<=e.clientWidth')
     assert page.locator('#updates').is_checked()==(auto=='1')
     assert check.evaluate('c=>c.scrollWidth<=c.clientWidth+1')
     assert page.evaluate("document.querySelector('main').scrollWidth<=document.querySelector('main').clientWidth")
     page.screenshot(path=f'update-ready-{w}-{auto}.png')
     page.evaluate("auto=>displayUpdate({updates:auto,updateAvailable:'1',updateNotes:'<img src=x>'+ 'z'.repeat(130)})",auto)
     assert not notes.locator('img').count() and notes.evaluate('e=>e.scrollWidth<=e.clientWidth')
     check.press('Enter')
     assert page.evaluate("sent.at(-1)")=='action:installUpdate'
     assert page.locator('#updates').is_checked()==(auto=='1')
     page.evaluate("displayUpdate({checking:'1',updateText:'Installing the update and restarting Zeph…'})")
     assert check.is_disabled() and notes.is_hidden()
     page.evaluate("displayUpdate({checking:'0',updateText:'You’re up to date.'})")
     assert check.is_enabled() and check.inner_text()=='Check for updates'
    page.evaluate("window.chrome.webview.postMessage=window.originalPost;displayUpdate({})")
   if i==1:
    phone=page.locator('#phone')
    phone_preview=page.locator('#phonePreview')
    assert not phone.is_checked() and not phone_preview.is_checked()
    assert 'web notifications' in page.locator('#hint-phone').inner_text().lower()
    assert '10 seconds' not in page.locator('#hint-phone').inner_text().lower()
    assert page.locator('#phoneSeconds').is_disabled()
    assert 'background' in page.locator('#hint-phone').inner_text().lower()
    assert 'inbox' in page.locator('#hint-phone').inner_text().lower()
    assert 'bottom right' in page.locator('#hint-phone').inner_text().lower()
    assert 'private' in page.locator('#hint-phonePreview').inner_text().lower()
    assert phone_preview.is_disabled()
    phone.check()
    assert page.locator('#phoneSeconds').is_enabled()
    page.locator('#timingTab').click()
    page.locator('#phoneSeconds').select_option('custom')
    page.locator('#phoneSecondsValue').fill('42')
    page.locator('#phoneSecondsValue').locator('../..').get_by_text('Save',exact=True).click()
    page.locator('#seconds').select_option('0')
    page.locator('#seconds').evaluate("e=>e.closest('.group').scrollIntoView({block:'end'})")
    page.screenshot(path=f'timing-{w}.png')
    assert not page.evaluate("Array.from(document.querySelectorAll('.timing, .row')).some(e=>e.scrollWidth>e.clientWidth)")
    page.locator('#seconds').select_option('5')
    page.locator('#phoneSeconds').select_option('5')
    page.locator('#alertsTab').click()
    phone_preview.check()
    assert phone_preview.is_checked() and page.evaluate("fixture.phonePreview")=='1'
    phone.uncheck()
    assert phone_preview.is_disabled() and phone_preview.is_checked()
    phone.check()
    assert not phone_preview.is_disabled() and phone_preview.is_checked()
    phone_preview.uncheck()
    phone.uncheck()
    page.locator('#alerts').uncheck()
    assert phone.is_disabled() and phone_preview.is_disabled() and not phone.is_checked()
    page.locator('#alerts').check()
    assert not phone.is_disabled() and phone.is_checked()==False
    page.locator('#alerts').uncheck()
    assert page.locator('#seconds').is_disabled() and page.locator('#badge').is_enabled()
    page.locator('#alerts').check()
  page.locator('nav button').first.click()
  page.locator('#theme').select_option('2')
  page.wait_for_timeout(190)
  if w==940:page.screenshot(path='ui-dark.png')
  page.locator('#theme').select_option('1')
 assert not errors,errors
 print('Sections, widths, dependencies, themes and recipient passed')
 # Exercise the actual stylesheet injection against a local inbox fixture only.
 page=b.new_page()
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.route('**/*',lambda r:r.fulfill(content_type='text/html',body='''<!doctype html>
 <style>:root{--radius:0rem}.rounded-full{border-radius:9999px}</style>
 <div id="search" class="bg-surface-high"><input data-shortcut="search"></div>
 <div id="icon" class="flex items-center justify-center h-8 w-8"><svg></svg></div>
 <article data-testid="push-card"><button data-list-item>File</button></article>
 <button class="press-scale" data-shortcut="new">New</button>
 <div data-testid="compose-sheet"><textarea>Draft</textarea>
 <button class="rounded-full">Photo</button><button role="switch">Switch</button>
 <div role="button">Select file</div><button disabled>Send</button></div>'''))
 page.add_init_script('window.chrome.webview={addEventListener(k,f){this[k]=f},postMessage(){}};'+Path('watch.js').read_text(encoding='utf8'))
 page.goto('https://app.zeph.to/')
 page.focus('textarea')
 for mode in ('0','1'):
  page.evaluate('m=>chrome.webview.message({data:{zephPrefs:"1",highlight:m,dark:m}})',mode)
  assert page.evaluate('''()=>Array.from(document.querySelectorAll('article,button,textarea,[data-testid="compose-sheet"],[role="button"]'),el=>getComputedStyle(el).borderRadius)''')==['8px','8px','6px','8px','6px','9999px','0px','6px','6px']
  assert page.evaluate("getComputedStyle(document.documentElement).colorScheme")==('dark' if mode=='1' else 'light')
  for target in ('#search','#icon'):assert page.locator(target).evaluate("e=>getComputedStyle(e).borderRadius")=='6px'
  assert page.evaluate("document.activeElement.value==='Draft'&&document.querySelector('button[disabled]').disabled")
 assert not errors,errors
 print('Inbox controls, panel corners, circles, draft focus and disabled state passed')
 # Check that the file-picker action and its accessible name change together.
 page.evaluate("""()=>{
   const d=document.querySelector('[data-testid="compose-sheet"]');
   const more=d.querySelector('div[role="button"]');
   more.setAttribute('aria-label','Drag & drop or click to select');
   more.innerHTML='<div><p>Drag &amp; drop or click to select</p><p>Limit</p></div>';
   d.insertAdjacentHTML('afterbegin','<div id="attachment"><svg></svg><div><p class="truncate">test.txt</p><p>64 B</p></div><button aria-label="Remove"></button></div>');
 }""")
 picker=page.locator('div[role="button"]')
 assert picker.get_attribute('aria-label')=='Add more files'
 assert 'Add more files' in picker.evaluate("e=>getComputedStyle(e.querySelector('p'),'::after').content")
 page.evaluate("chrome.webview.message({data:{zephPrefs:'1',highlight:'0'}})")
 assert picker.get_attribute('aria-label')=='Drag & drop or click to select'
 page.evaluate("chrome.webview.message({data:{zephPrefs:'1',highlight:'1'}})")
 assert picker.get_attribute('aria-label')=='Add more files'
 page.locator('#attachment').evaluate('e=>e.remove()')
 assert picker.get_attribute('aria-label')=='Drag & drop or click to select'
 assert page.evaluate("document.activeElement.value==='Draft'")
 print('File picker visible and accessible prompts agree, including after removal')
 # Synthetic feed and detail pictures. All requests stay inside this fixture.
 page.set_viewport_size({'width':410,'height':780})
 page.evaluate("""()=>{
   document.body.innerHTML='<main></main><aside></aside>';
   document.head.insertAdjacentHTML('beforeend','<style>body{font:14px Segoe UI;background:hsl(var(--background));color:hsl(var(--foreground));margin:16px}article{background:hsl(var(--surface-high));margin-bottom:10px;padding:12px}button{padding:0;color:inherit;font:inherit;background:none;border:none;text-align:left}button[data-list-item]{display:block;width:100%}button:not([data-list-item]){margin-top:5px;color:hsl(var(--primary))}p{margin:8px 0}aside{position:absolute;left:-10000px}.object-cover{max-height:128px;object-fit:cover}</style>');
   window.events=[];
   addEventListener('click',()=>events.push('click'));
   chrome.webview.postMessage=m=>events.push(m);
   window.prefs=v=>chrome.webview.message({data:{zephPrefs:'1',dark:'1',feedImages:v,auto:'0',preview:'0'}});
   prefs('1');
   window.picture=(w,h)=>{
     const c=document.createElement('canvas'); c.width=w;c.height=h;
     const g=c.getContext('2d');g.fillStyle='#e7f4ff';g.fillRect(0,0,w,h);
     g.fillStyle='#1560ae';g.fillRect(0,0,w,36);g.fillRect(0,h-36,w,36);
     g.fillStyle='#24715b';g.beginPath();g.arc(w/2,h/2,Math.min(w,h)/4,0,Math.PI*2);g.fill();
     return c.toDataURL();
   };
   window.card=(id,file)=>{
     const c=document.createElement('article');
     c.id=id;c.dataset.testid='push-card';c.dataset.pushType='file';
     c.innerHTML='<button data-list-item><strong>File</strong><div class="mb-2"><p>Sample.png</p></div></button><button>Download</button>';
     c.__reactFiber$test={return:{key:id,memoizedProps:{item:{pushId:id,files:[{fileKey:file,fileName:'Sample.png'}]}}}};
     document.querySelector('main').append(c);
   };
   window.nativePic=id=>{
     const box=document.createElement('div');
     box.className='overflow-hidden';box.innerHTML='<img alt="Sample.png" class="object-cover" loading="lazy">';
     box.firstChild.src=picture(340,710);document.querySelector('#'+id+' .mb-2').prepend(box);
   };
   window.detail=(id,file)=>{
     const i=new Image();i.className='object-contain';i.alt='Sample.png';
     i.src=picture(900,480);
     i.__reactFiber$test={return:{key:file,return:{memoizedProps:{item:{pushId:id,files:[{fileKey:file,fileName:i.alt}]}}}}};
     document.querySelector('aside').replaceChildren(i);
   };
   card('portrait','A');nativePic('portrait');
   card('landscape','B');detail('landscape','B');
   card('unrelated','C');
 }""")
 page.wait_for_selector('#landscape canvas',timeout=3500)
 page.wait_for_function("document.querySelector('#portrait img').naturalWidth===340")
 assert page.evaluate("getComputedStyle(document.querySelector('#portrait img')).objectFit==='contain'")
 assert page.locator('#portrait img').bounding_box()['height']<=240
 assert page.locator('canvas').count()==1
 assert page.evaluate("document.querySelector('canvas').getContext('2d').getImageData(320,170,1,1).data[1]===113")
 page.screenshot(path='feed-sample.png')
 page.evaluate("prefs('0')")
 assert not page.locator('#portrait img').is_visible() and page.locator('canvas').count()==0
 assert page.locator('#portrait p').is_visible() and page.locator('#landscape button').last.is_enabled()
 page.evaluate("prefs('1')")
 page.wait_for_selector('#landscape canvas',timeout=3000)
 page.evaluate("""()=>{
   document.querySelector('aside').replaceChildren();
   const pending=document.createElement('img');
   document.querySelector('#landscape .mb-2').prepend(pending);
   prefs('1');
 }""")
 assert page.locator('#landscape canvas').count()==1
 page.evaluate("""()=>new Promise(resolve=>{
   const img=document.querySelector('#landscape img');
   img.addEventListener('error',()=>{img.remove();prefs('1');resolve(true)},{once:true});
   img.src='data:image/png;base64,AAAA';
 })""")
 assert page.locator('#landscape canvas').count()==1
 page.evaluate("nativePic('landscape')")
 page.wait_for_function("!document.querySelector('canvas')",timeout=3000)
 page.evaluate("detail('unrelated','wrong')")
 page.wait_for_function("document.querySelector('aside img').naturalWidth===900")
 page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
 assert not page.locator('canvas').count()
 page.evaluate("detail('unrelated','C')")
 page.wait_for_selector('#unrelated canvas',timeout=3000)
 page.evaluate("document.querySelector('#unrelated').__reactFiber$test.return.memoizedProps.item.pushId='other';prefs('1')")
 assert not page.locator('canvas').count()
 page.evaluate("document.querySelector('#unrelated').__reactFiber$test.return.memoizedProps.item.pushId='unrelated';prefs('1')")
 assert page.locator('#unrelated canvas').count()==1
 page.evaluate("document.querySelector('#unrelated').__reactFiber$test.return.key='reused';document.querySelector('#unrelated p').textContent='New file'")
 page.wait_for_function("!document.querySelector('canvas')",timeout=3000)
 assert page.evaluate("events.every(s=>['draft-closed','page','ready'].includes(s))"),page.evaluate('events')
 assert not errors,errors
 print('Incoming pictures, no cropping, switch, matching, replacement, stale keys and no clicks passed')
 b.close()
