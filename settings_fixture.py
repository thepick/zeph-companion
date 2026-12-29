"""Offline Edge page shared by the settings interaction and layout checks."""
from pathlib import Path

def settings_fixture(pw):
 b=pw.chromium.launch(executable_path=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',headless=True)
 page=b.new_page(viewport={"width":940,"height":705})
 errors=[]
 page.on("pageerror", lambda error: errors.append(str(error)))
 page.add_init_script("""let s={dark:'0',version:'2026.12.27.1820',online:'1',status:'Connected',device:'Home PC',devices:['Android Phone','Office PC'],screens:2,folder:'C:\\\\Users\\\\Example\\\\Downloads',start:'1',close:'1',front:'1',open:'0',menu:'1',theme:'0',alerts:'1',preview:'0',phone:'0',phonePreview:'0',phoneSeconds:'5',seconds:'5',badge:'1',disconnect:'1',rename:'1',feedImages:'1',auto:'0',highlight:'1',complete:'1',recipient:'',history:'0',historyHours:'24',historyLimit:'200',historyRemember:'1',historyPhone:'1',historyFiles:'1',historySystem:'1',historyMessages:'0',historyNames:'0'};
 window.fixture=s; window.chrome.webview={addEventListener(k,fn){this.fn=fn},postMessage(m){let [mode,k,v]=m.split(':');if(mode==='set'){s[k]=v;if(k==='theme')s.dark=v==='2'?'1':'0';s.saved=true}this.fn({data:{...s}})}}""")
 page.goto(Path('settings.html').resolve().as_uri())
 return b,page,errors
