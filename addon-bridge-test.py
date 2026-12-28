from pathlib import Path
exec(Path("trial.py").read_text(encoding="utf8").split("setup=sp.Popen")[0])
import urllib.parse
log=base/'qa-contents.log'
err=base/'qa-text-error.txt'
for x in (log,err):
 if x.exists():x.unlink()
def host(id="zeph-companion@thepick.local"):
 return sp.Popen([app,root/'status.json',id],stdin=sp.PIPE,stdout=sp.PIPE)
def write(p,s):
 b=json.dumps(s,ensure_ascii=True).encode()
 p.stdin.write(struct.pack('<I',len(b))+b);p.stdin.flush()
def request(s):
 p=host();write(p,s);value=frame(p)
 assert p.wait(6)==0
 return value
assert not root.exists()
run('--trial-install')
try:
 assert not reg(hostkey:=r'Mozilla\NativeMessagingHosts\local.zeph.status','')
 run('--trial-link')
 assert reg(hostkey,'')==str(root/'status.json')
 assert host('wrong@invalid').wait(7)!=0
 p=host()
 write(p,'badge');assert frame(p)==0
 (root/'new-file').write_text('4')
 assert frame(p)==4
 p.stdin.close();assert p.wait(4)==0
 for invalid in ('draft:','draft:%00','draft:%ff','draft:%2','draft:hello%0','draft:raw value','draft:'+'a'*32769,'open:abc','open-inbox:abc','open-inbox '):
  assert request(invalid)==False
 print('Verified opt-in, add-on identity, badge and invalid messages',flush=True)
 assert request('open-inbox') is True
 h=wait(getwindow)
 wait(lambda:w.IsWindowVisible(h))
 assert (root/'new-file').read_text()=='4'

 wait(lambda:'Sign in to receive' in w.GetWindowText(h),45)
 assert request('draft:NotSignedIn')
 wait(lambda:err.exists())
 err.unlink()
 signal(h,73);wait(lambda:'Inbox open' in w.GetWindowText(h))
 signal(h,2);wait(lambda:not w.IsWindowVisible(h))
 (root/'new-file').write_text('7')
 badge=host();write(badge,'badge');assert frame(badge)==7
 assert request('open-inbox') is True
 wait(lambda:w.IsWindowVisible(h) and w.GetForegroundWindow()==h)
 wait(lambda:not (root/'new-file').exists())
 assert frame(badge)==0
 badge.stdin.close();assert badge.wait(5)==0
 signal(h,2);wait(lambda:not w.IsWindowVisible(h))
 print('Toolbar cold launch, signed-out retention, tray restore and badge sync passed',flush=True)
 sample='Zeph sample <b>literal</b> & 100%\nไทย ☃'
 assert request('draft:'+urllib.parse.quote(sample,safe=''))
 wait(lambda:log.exists() or err.exists())
 assert log.read_text().splitlines()==['fixture-text']
 wait(lambda:'Browser draft ready for review' in w.GetWindowText(h))
 assert w.IsWindowVisible(h)
 (root/'new-file').write_text('3')
 assert request('open-inbox') is True
 time.sleep(.7)
 assert (root/'new-file').read_text()=='3' and log.read_text().splitlines()==['fixture-text']
 assert request('draft:https%3A%2F%2Fexample.org')
 wait(lambda:err.exists())
 assert log.read_text().splitlines()==['fixture-text']
 print('Signed-out guard, tray restore, literal UTF-8 text, no Send, second draft protected',flush=True)
 signal(h,9);wait(lambda:not getwindow())
finally:
 run('--trial-remove')
assert not root.exists() and not reg(hostkey,'')
print('Test profile and optional host removed',flush=True)
