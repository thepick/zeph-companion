from playwright.sync_api import sync_playwright
from settings_fixture import settings_fixture
with sync_playwright() as pw:
 b,page,errors=settings_fixture(pw)
 def call(x): return page.evaluate(x)
 def sel(i):page.locator('nav button').nth(i).click()
 def frame(w,h):page.set_viewport_size(dict(width=w,height=h))
 def update(o):page.evaluate('o=>chrome.webview.fn({data:{...fixture,saved:false,...o}})',o)
 dest='Teaching computer – shared library 03'
 for w in [320,332,385,400,435,520,565,566,590,640,760,761,940,1300]:
  frame(w,540)
  update(dict(devices=[dest[:-1]+'1',dest[:-1]+'2'],recipient=dest,seconds='0',history='1',dark='1' if w%2==0 else '0'))
  for i,tab in [(0,None),(1,'alerts'),(1,'timing'),(1,'history'),(2,None),(3,None)]:
   sel(i)
   if tab:
    page.locator('#'+tab+'Tab').click()
   problems=call('''() => {
    const problems=[],q=s=>document.querySelector(s);
    const groups=[...document.querySelectorAll('.group')].filter(g=>g.offsetWidth),main=q('main');
    if(!groups.length)problems.push('no groups visible');
    if(q('#tabs').scrollWidth>q('#tabs').clientWidth)problems.push('tabs overflow');
    const rect=e=>e.getBoundingClientRect();
    const rights=new Set();
    if(main.scrollWidth>main.clientWidth)problems.push('page overflow');
    for(let g of groups){
     if(rect(g).left!==rect(groups[0]).left||rect(g).right!==rect(groups[0]).right)problems.push('card drift');
     for(let row of g.querySelectorAll('.row')){
      if(!row.offsetWidth)continue;
      let c=row.lastElementChild;rights.add(rect(c).right);
      if(row.scrollWidth>row.clientWidth)problems.push(c.id+' overflow');
      if(c.tagName==='BUTTON'&&c.ariaLabel&&!c.ariaLabel.includes(c.textContent))problems.push(c.id+' label');
      if(c.classList.contains('timing'))c=c.querySelector('select');
      if(c.tagName==='SELECT'&&c.id!=='recipient'){
       let ctx=document.createElement('canvas').getContext('2d'),s=getComputedStyle(c);
       ctx.font=s.fontWeight+' '+s.fontSize+' '+s.fontFamily;
       for(let o of c.options)if(ctx.measureText(o.text).width+parseFloat(s.paddingLeft)+parseFloat(s.paddingRight)+22>rect(c).width)problems.push(c.id+' clip '+o.text)
      }
     }
    }
    if(rights.size>1)problems.push('drift '+[...rights]);
    return problems;
   }''')
   assert not problems,(w,i,tab,problems)
   if i==2:
    assert page.locator('#hint-recipient').inner_text()=='Unavailable — '+dest
    page.locator('#recipient').focus()
    if w in [332,566,940]:page.screenshot(path=f'new-dest-{w}.png')
   if i==3:
    if w<=565:assert 'Connected' in page.locator('#support').inner_text()
    page.locator('#pair').click()
    assert page.get_by_role('button',name='Install in Zen').is_visible()
    assert page.get_by_role('button',name='Install in Firefox').is_visible()
    if w==940:page.screenshot(path='new-addon.png')
   if i==0 and w in [332,940]:page.screenshot(path=f'new-general-{w}.png')
 print('All four pages passed at 14 widths',flush=True)
 frame(940,670)
 sel(2)
 update(dict(remember='1',last='Missing phone',recipient='Office PC'))
 assert page.locator('#hint-remember').inner_text()=='Unavailable — Missing phone'
 assert page.locator('#hint-recipient').inner_text()=='Default paused. Office PC'
 update(dict(alerts='0'))
 page.locator('#transferAlerts').click()
 assert call('document.activeElement.id')=='alerts'
 assert page.locator('#complete').is_disabled() and 'Turn on' in page.locator('#hint-complete').inner_text()
 page.locator('#timingTab').click()
 update(dict(monitor='2'))
 call("chrome.webview.fn({data:{failed:'monitor'}})")
 assert 'Screen 2' in page.locator('#save').inner_text()
 page.locator('#dismiss').click()
 update(dict(showAddon='1'))
 assert page.locator('#browsers').is_visible() and call('document.activeElement.id')=='pair'
 sel(3)
 update(dict(weekly='1'))
 call("chrome.webview.fn({data:{failed:'weekly'}})")
 assert 'Weekly' in page.locator('#save').inner_text()
 page.locator('#dismiss').click()
 frame(332,540)
 update(dict(updates='0',checking='1',updateText='Checking GitHub for a newer version…'))
 assert page.locator('#checkUpdate').is_disabled()
 update(dict(updates='0',checking='0',updateText='Version 2026.12.27.2359 is available. Turn on automatic updates to install it, or download it from GitHub.'))
 assert page.locator('#checkUpdate').is_enabled() and not page.locator('#updates').is_checked()
 assert 'available' in page.locator('#hint-checkUpdate').inner_text()
 assert call("document.querySelector('main').scrollWidth<=document.querySelector('main').clientWidth")
 frame(660,600)
 page.locator('#checkUpdate').scroll_into_view_if_needed()
 page.screenshot(path='new-updates.png')
 sel(0)
 update(dict(start='0',saved=True))
 assert 'Saved' in page.locator('#save').inner_text()
 update(dict(start='1'))
 call("chrome.webview.fn({data:{failed:'start'}})")
 assert 'Current value is “On”' in page.locator('#save').inner_text()
 assert page.locator('#start').is_checked()
 page.wait_for_timeout(2210)
 assert page.get_by_text('✓ Saved').count()==0 and page.locator('#dismiss').is_visible()
 page.screenshot(path='new-error.png')
 page.locator('#dismiss').click()
 update(dict(saved=True))
 call("chrome.webview.fn({data:{msg:'Could not save this change. Check the app folder.'}})")
 update({})
 assert 'Could not save' in page.locator('#save').inner_text() and page.get_by_text('✓ Saved').count()==0
 page.emulate_media(forced_colors='active',reduced_motion='reduce')
 assert call("getComputedStyle(document.querySelector('#start')).transitionDuration")=='0s'
 page.screenshot(path='new-contrast.png')
 assert not errors,errors
 print('Save rollback, visibility, disabled hints, browser setup and motion passed')
 b.close()
