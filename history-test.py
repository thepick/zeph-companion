"""Test history with an offline Zeph feed stub. All requests stay local."""
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True,executable_path=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe')
    page = browser.new_page()
    page.set_default_timeout(12000)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.route('**/*', lambda route: route.fulfill(content_type='text/html', body="""
      <!doctype html><style>article{height:60px}</style><body>
      <div class="px-5"><div class="justify-between"><h1 class="font-display">Streams</h1>
      <div><button aria-label="Notifications"></button><button data-shortcut="new">New</button></div></div>
      <div><input data-shortcut="search"></div></div><main></main>
      <script>
      window.removed=[];window.fail='';window.bad=false;
      const posts=['first','second','older'].map(id=>({pushId:id,type:'file',files:[{fileName:id+'.txt'}]}));
      const api={
        async get(url){
          if(!url.startsWith('/pushes?limit=20&scope=direct'))throw Error();
          if(url.includes('cursor='))return {data:bad?[posts[0]]:posts.slice(2),pagination:{hasMore:false}};
          return {data:[...posts.slice(0,2),{pushId:'other',channelId:'private'}, {pushId:'command',type:'agent.command'}],
            pagination:{hasMore:true,cursor:'next'}};
        },
        async del(url){
          removed.push(url);
          if(url===fail)throw Error();
        }
      };
      const bell=document.querySelector('[aria-label=Notifications]');
      bell.__reactFiber$fixture={memoizedProps:{runtime:{userId:'account',deviceId:'pc',httpClient:api},
        client:{
          setQueriesData({queryKey},update){
            if(queryKey.join('.')!=='pushes.all')throw Error();
            window.cache=update(window.cache);
          },
          invalidateQueries:async()=>{}
        }}};
      window.cache={pages:[{data:posts.slice(0,2)},{data:posts.slice(2)}]};
      for(const item of posts.slice(0,2)){
        const card=document.createElement('article');
        card.dataset.testid='push-card';card.dataset.pushType='file';
        card.innerHTML='<button data-list-item>File</button>';
        card.__reactFiber$fixture={key:item.pushId,memoizedProps:{item}};
        card.querySelector('button').onclick=()=>{throw Error('Selection changed')};
        document.querySelector('main').append(card);
      }
      </script>"""))
    page.add_init_script("""localStorage.setItem('zeph_device_id','pc');
        window.chrome.webview={addEventListener(){},postMessage(){}};""" +
        Path('watch.js').read_text(encoding='utf8'))
    page.goto('https://app.zeph.to/')
    def click(label):
        page.get_by_role('button', name=label, exact=True).click()
    trash=page.locator('.zc-trash')
    card=page.locator('article').first
    button=card.locator('.zc-trash')
    button.wait_for(state='attached')
    card.evaluate("""el=>{
      const fiber=el.__reactFiber$fixture;
      fiber.key='replacement';
      fiber.memoizedProps.item={...posts[0],pushId:fiber.key};
      el.querySelector('.zc-trash').click();
      dispatchEvent(new Event('online'));
    }""")
    assert not page.locator('dialog[open]').count() and not page.evaluate('removed')
    assert button.get_attribute('data-post')=='replacement'
    card.evaluate("""el=>{
      el.__reactFiber$fixture.key='first';
      el.__reactFiber$fixture.memoizedProps.item=posts[0];
      dispatchEvent(new Event('online'));
    }""")
    for item in [{'channelId':'team'}, {'type':'agent.command'}, {'pushId':'stale'}]:
        card.evaluate('''(el,change)=>{
          el.__reactFiber$fixture.memoizedProps.item={...posts[0],...change};
          el.querySelector('.zc-trash').click();
          dispatchEvent(new Event('online'));
        }''',item)
        assert not button.count() and not page.locator('dialog[open]').count()
        assert not page.evaluate('removed')
        card.evaluate('''el=>{
          el.__reactFiber$fixture.memoizedProps.item=posts[0];
          dispatchEvent(new Event('online'));
        }''')
        assert button.count()==1
    trash.last.click()
    click('Delete from Zeph…')
    page.keyboard.press('Escape')
    assert not page.evaluate('removed')
    trash.first.click()
    click('Hide on this PC')
    click('Done')
    page.reload()
    page.locator('.zc-hidden').wait_for(state='attached')
    page.evaluate('bad=true')
    click('Clear inbox')
    click('Restore hidden posts on this PC')
    click('Done')
    assert not page.locator('.zc-hidden').count() and not page.evaluate('removed')
    trash.last.click()
    click('Delete from Zeph…')
    click('Delete 1 post everywhere')
    click('Done')
    assert page.evaluate('removed')==['/pushes/second']
    page.reload()
    page.evaluate("fail='/pushes/second'")
    click('Clear inbox')
    click('Delete all from Zeph…')
    confirm=page.get_by_text('Delete 3 posts everywhere')
    assert confirm.is_disabled()
    page.locator('dialog input').check()
    confirm.click()
    page.get_by_text('Couldn’t finish').wait_for()
    assert page.evaluate('removed')==['/pushes/first','/pushes/second']
    assert page.evaluate('cache.pages.flatMap(p=>p.data.map(x=>x.pushId))')==['second','older']
    click('Done')
    # Zeph can automatically reopen the first cached file unless Close ran.
    page.goto('https://app.zeph.to/?pushId=first')
    page.evaluate("""() => {
      const detail=document.createElement('section');
      detail.className='zc-detail';
      detail.innerHTML='<button aria-label="Close">Close</button>first.txt';
      document.body.append(detail);
      detail.querySelector('button').onclick=()=>{
        history.replaceState(null,'','/');
        detail.replaceChildren();
      };
      addEventListener('popstate',()=>{
        if(!location.search && detail.textContent)history.replaceState(null,'','/?pushId=first');
      });
    }""")
    click('Clear inbox')
    click('Delete all from Zeph…')
    page.locator('dialog input').check()
    click('Delete 3 posts everywhere')
    click('Done')
    assert 'pushId=' not in page.url and not page.locator('.zc-detail').inner_text()
    assert page.evaluate('cache.pages.every(p=>!p.data.length)')
    assert not errors,errors
    print('PASS local hide, reload, duplicate page, restore, cancel, single deletion, direct-only pagination and stop on failure')
    browser.close()
