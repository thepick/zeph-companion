"""Use only with build.ps1 -QA and a dedicated Chrome for Testing profile."""
from pathlib import Path
import tempfile,contextlib
from playwright.sync_api import sync_playwright
exec(Path('trial.py').read_text(encoding='utf8').split('setup=sp.Popen')[0])
ext=Path(sys.argv[1] if len(sys.argv)>1 else 'Chrome-unpacked').resolve()
browser=Path(sys.argv[2]) if len(sys.argv)>2 else None
assert (ext/'manifest.json').is_file()
chrome_key=r'Google\Chrome\NativeMessagingHosts\local.zeph.status'
chrome_file=root/'chrome-host.json'
def enable(on=True):
    sp.run([app,'--enable-chrome' if on else '--disable-chrome'],check=True,timeout=8)
    assert reg(chrome_key,'')==(str(chrome_file) if on else None)
@contextlib.contextmanager
def registration():
    # QA redirects application writes to a sandbox. Expose just the test host to Chrome.
    path='Software\\'+chrome_key
    hive=winreg.HKEY_CURRENT_USER
    for h in (hive,winreg.HKEY_LOCAL_MACHINE):
        for view in (winreg.KEY_WOW64_32KEY,winreg.KEY_WOW64_64KEY):
            try:
                with winreg.OpenKey(h,path,0,winreg.KEY_READ|view):
                    raise RuntimeError('Refusing to touch existing Chrome registration')
            except FileNotFoundError: pass
    with winreg.CreateKey(hive,path) as k:
        winreg.SetValueEx(k,'',0,winreg.REG_SZ,str(chrome_file))
        try: yield
        finally:
            if winreg.QueryValueEx(k,'')[0]==str(chrome_file):
                winreg.DeleteValue(k,'')
                if winreg.QueryInfoKey(k)[:2]==(0,0): winreg.DeleteKey(hive,path)
def native(*args):
    return sp.Popen([app,*args],stdin=sp.PIPE,stdout=sp.PIPE)
def send(p,value):
    data=json.dumps(value,separators=(',',':')).encode()
    p.stdin.write(struct.pack('<I',len(data))+data)
    p.stdin.flush()
def rejects(*args):
    p=native(*args)
    send(p,{'command':'badge'})
    assert p.wait(4)!=0
def chrome_test():
    with tempfile.TemporaryDirectory(dir=base.parent,ignore_cleanup_errors=True) as tmp,sync_playwright() as pw:
        ctx=pw.chromium.launch_persistent_context(tmp,headless=False,no_viewport=True,executable_path=browser,
            args=['--no-first-run','--disable-sync','--disable-default-apps','--window-size=940,660',
                  '--force-renderer-accessibility',f'--disable-extensions-except={ext}',f'--load-extension={ext}'])
        try:
            page=ctx.pages[0]
            page.set_default_timeout(6000)
            worker=ctx.service_workers[0] if ctx.service_workers else ctx.wait_for_event('serviceworker',timeout=10000)
            print('Chrome',ctx.browser.version,worker.url,flush=True)
            assert worker.url==origin+'background.js'
            def status():return worker.evaluate('async()=>[await chrome.action.getTitle({}),await chrome.action.getBadgeText({}),connected,count,lastIcon]')
            def check(f,timeout=10):
                for _ in range(timeout*5):
                    value=status()
                    if f(value):return value
                    page.wait_for_timeout(200)
                raise AssertionError(value)
            print('connected',check(lambda v:v[3]==0 and v[1]=='' and 'No new files' in v[0]),flush=True)
            page.goto('chrome://extensions/?id='+origin.split('/')[2])
            page.wait_for_timeout(650)
            page.locator('#pin-to-toolbar').click()
            def serve(route):
                if route.request.url.endswith('icon.png'):
                    return route.fulfill(path=ext/'icon.png',content_type='image/png')
                route.fulfill(content_type='text/html; charset=utf-8',body="""<!doctype html><title>Local Zeph fixture</title>
                    <a href="https://example.org/zeph?q=1&amp;b=two">Example link</a>
                    <pre>Zeph sample &lt;b&gt;literal&lt;/b&gt; &amp; 100%
ไทย ☃</pre><img width="80" src="/icon.png">""")
            page.route('**/*',serve)
            page.goto('https://example.org/test')
            pid=next(p['id'] for p in ctx.browser.new_browser_cdp_session().send('SystemInfo.getProcessInfo')['processInfo'] if p['type']=='browser')
            def find():
                found=[]
                def observe(hwnd,_):
                    if win32process.GetWindowThreadProcessId(hwnd)[1]==pid and 'Local Zeph fixture' in w.GetWindowText(hwnd):
                        found.append(hwnd)
                w.EnumWindows(observe,None)
                return found[0] if found else None
            hwnd=wait(find)
            def invoke(pattern):
                proc=sp.run(['powershell.exe','-NoProfile','-File','chrome-invoke.ps1',str(pid),pattern],capture_output=True,timeout=20,creationflags=sp.CREATE_NO_WINDOW)
                if proc.returncode:print(proc.stdout,proc.stderr,flush=True)
                proc.check_returncode()
                import win32api
                x,y=map(int,proc.stdout.split(b'TARGET ')[-1].split())
                assert win32process.GetWindowThreadProcessId(w.WindowFromPoint((x,y)))[1]==pid
                saved=w.GetCursorPos()
                try:
                    win32api.SetCursorPos((x,y))
                    assert win32process.GetWindowThreadProcessId(w.WindowFromPoint((x,y)))[1]==pid
                    win32api.mouse_event(2,0,0)
                    win32api.mouse_event(4,0,0)
                finally:win32api.SetCursorPos(saved)
            # Use a real on-screen capture after the toolbar has repainted.
            # Chrome's async setIcon(path) can trail the title and count.
            page.mouse.click(350,200)
            for n in (1,12,109,0):
                (root/'new-file').write_text(str(n))
                label='99+' if n>99 else str(n or '')
                check(lambda v:v[3]==n and v[4]==label and v[1]=='')
                page.wait_for_timeout(2000 if n in (12,0) else 500)
                print('badge',status(),flush=True)
                assert status()[1]==''
                if n in (12,0):capture(hwnd,'chrome-test-'+str(n))
            # The API can report zero while Chrome still shows the old image.
            # Compare the red badge pixels in the top-right toolbar region.
            def red_pixels(n):
                with Image.open(f'chrome-test-{n}.png') as shot:
                    strip=shot.crop((shot.width//2,0,shot.width,shot.height//5)).convert('RGB')
                    return sum(freq for freq,(r,g,b) in strip.getcolors(strip.width*strip.height)
                               if r>150 and g<90 and g<b<135)
            assert red_pixels(12)>red_pixels(0)+8, 'Visible badge did not clear'
            print('PASS toolbar screenshot comparison after 99+ cleared',flush=True)
            if '--badges-only' in sys.argv:return
            enable(False)
            print('offline',check(lambda v:v[1]=='×'),flush=True)
            enable()
            print('reconnected',check(lambda v:v[3]==0 and v[1]==''),flush=True)
            invoke('^Zeph Companion')
            h=wait(getwindow)
            wait(lambda:w.IsWindowVisible(h))
            print('PASS cold start on toolbar click with no unread files',flush=True)
            wait(lambda:'Sign in to receive' in w.GetWindowText(h),45)
            signal(h,73)
            wait(lambda:'Inbox open' in w.GetWindowText(h))
            def hide():
                signal(h,2)
                wait(lambda:not w.IsWindowVisible(h))
                page.bring_to_front()
            hide()
            (root/'new-file').write_text('7')
            check(lambda v:v[3]==7)
            invoke('^Zeph Companion')
            wait(lambda:w.IsWindowVisible(h))
            check(lambda v:v[3]==0 and v[1]=='')
            print('PASS tray restore and badge clear',flush=True)
            log=base/'qa-contents.log'
            expected=[]
            worker.evaluate("""() => chrome.contextMenus.onClicked.addListener(info => {
                if (info.menuItemId==='selection') globalThis.testSelection=info.selectionText;
            })""")
            for tag,caption,kind in [('a','link','link'),('img','image address','image'),('pre','selected text','text')]:
                if expected:
                    signal(h,73)
                    page.wait_for_timeout(900)
                hide()
                el=page.locator(tag)
                if tag=='pre':
                    el.evaluate('el=>window.getSelection().selectAllChildren(el)')
                el.click(button='right',position={'x':12,'y':8})
                page.wait_for_timeout(450)
                invoke('^Share '+caption+' with Zeph Companion')
                if tag=='pre':
                    supplied=worker.evaluate('globalThis.testSelection')
                    sample=el.text_content()
                    assert supplied in (sample,sample.replace('\n',' '))
                    expected.append('fixture-text' if sample==supplied else 'fixture-chrome')
                    print('Chrome preserved line breaks:',sample==supplied,flush=True)
                else:
                    expected.append('fixture-'+kind)
                wait(lambda:log.exists() and len(log.read_text().splitlines())>=len(expected))
                wait(lambda:'Browser draft ready for review' in w.GetWindowText(h))
                page.wait_for_timeout(450)
                assert log.read_text().splitlines()==expected,log.read_text()
                print('PASS real context menu, exact draft and no Send:',kind,flush=True)
        finally:
            if getwindow():
                signal(getwindow(),9)
                wait(lambda:not getwindow())
            ctx.close()
assert not reg(chrome_key,'')
for f in ('qa-contents.log','qa-text-error.txt'):
    (base/f).unlink(missing_ok=True)
run('--trial-install')
try:
    assert not chrome_file.exists()
    enable()
    descriptor=json.loads(chrome_file.read_bytes())
    origin,store=descriptor['allowed_origins']
    assert store=='chrome-extension://ejiepohheonokemckhoggofjoifdhlpp/'
    chrome_file.write_text(json.dumps(dict(descriptor,allowed_origins=[origin])),encoding='utf8')
    run('--trial-install')
    assert json.loads(chrome_file.read_bytes())==descriptor
    assert descriptor['path']==str(app) and descriptor['type']=='stdio'
    parent='--parent-window=0'
    rejects(origin+'other',parent)
    rejects(store+'other',parent)
    rejects(origin,'--parent-window=1')
    rejects(origin,parent,'extra')
    enable(False)
    rejects(origin,parent)
    rejects(store,parent)
    enable()
    for identity in (origin,store):
        p=native(identity,parent)
        send(p,{'command':'badge'})
        assert frame(p)==0
        p.stdin.close();assert p.wait(4)==0
    for bad in ('open-inbox',{'command':'open-inbox','other':1},{'command':'draft:%00'},{'command':'draft:'+'a'*32769}):
        p=native(origin,parent)
        send(p,bad)
        if p.wait(5)==0:assert frame(p) is False
        assert not getwindow()
    (root/'chrome-host.647.tmp').write_bytes(b'partial')
    print('PASS desktop opt-in, exact origin, arguments and badge',flush=True)
    if '--host-only' not in sys.argv:
        with registration():chrome_test()
finally:
    if getwindow():
        signal(getwindow(),9)
        wait(lambda:not getwindow())
    run('--trial-remove')
    assert not root.exists() and not reg(chrome_key,'')
    print('Removed trial installation',flush=True)
