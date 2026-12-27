const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const event=()=>({addListener(f){this.f=f}}),msgs=[],items=[],badges=[];
let title='';
const port={onMessage:event(),onDisconnect:event(),postMessage:x=>msgs.push(x)};
const browser={menus:{onClicked:event(),create:o=>items.push(o.id),removeAll:async()=>{}},runtime:{onStartup:event(),onInstalled:event(),connectNative:h=>{assert.equal(h,'local.zeph.status');return port},sendNativeMessage:async(h,v)=>{assert.equal(h,'local.zeph.status');msgs.push(v);return true}},action:{setTitle(o){title=o.title},setBadgeText:o=>badges.push(o.text),setBadgeBackgroundColor(){}}};
const m=JSON.parse(fs.readFileSync('addon/manifest.json','utf8'));
const gecko=m.browser_specific_settings.gecko;
assert.equal(gecko.id,'zeph-companion@thepick.local');
assert.equal(gecko.update_url,'https://raw.githubusercontent.com/thepick/zeph-companion/main/updates.json');
assert.deepEqual(m.permissions,['menus','nativeMessaging']);assert(!m.host_permissions&&!m.commands&&!m.content_scripts);
if(process.argv.includes('--release')){
 const xpi=fs.readFileSync('Zeph-Companion.xpi');
 const hash=require('node:crypto').createHash('sha256').update(xpi).digest('hex');
 const feed=JSON.parse(fs.readFileSync('updates.json','utf8')).addons[gecko.id].updates;
 assert.equal(feed.length,1);
 const [offer]=feed;
 assert.equal(offer.version,m.version);
 assert.equal(offer.update_hash,'sha256:'+hash);
 assert.equal(offer.applications.gecko.strict_min_version,gecko.strict_min_version);
 assert.match(offer.update_link,/^https:\/\/raw\.githubusercontent\.com\/thepick\/zeph-companion\/[a-f0-9]{40}\/Zeph-Companion\.xpi$/);
 console.log('PASS: GitHub add-on feed, signed package hash and version');
}
vm.runInNewContext(fs.readFileSync('addon/background.js','utf8'),{browser,URL,TextEncoder,clearTimeout,setTimeout:()=>{}});
(async()=>{
 assert.match(title,/Open Zeph Companion.*Settings > Advanced > Browser add-on > Set up/);
 assert.equal(typeof browser.runtime.onStartup.f,'function','Register the MV3 startup event');
 await browser.runtime.onStartup.f();
 assert.deepEqual(msgs,['badge'],'One native connection on startup');
 await browser.runtime.onInstalled.f();
 assert.deepEqual(items,['link','image','selection']);assert.deepEqual(msgs,['badge']);
 port.onMessage.f(3);assert.equal(badges.at(-1),'3');
 // A startup event may arrive after the native host has already reported a count.
 await browser.runtime.onStartup.f();
 assert.equal(badges.at(-1),'3');assert.equal(title,'Zeph Companion • 3 new files');
 assert.deepEqual(msgs,['badge']);
 port.onMessage.f(107);assert.equal(badges.at(-1),'99+');
 port.onMessage.f(0);assert.equal(badges.at(-1),'');
 const click=(menuItemId,data,incognito=false)=>browser.menus.onClicked.f({menuItemId,...data},{incognito});
 for(const [key,field,value] of [['link','linkUrl','https://example.com/page?name=1&test=%20'],['image','srcUrl','https://example.org/img.png'],['selection','selectionText','<b>hello</b>\nไทย % ☃']]){
  await click(key,{[field]:value});assert.equal(msgs.at(-1),'draft:'+encodeURIComponent(value));
 }
 await click('page',{pageUrl:'https://example.com/'});await click('link',{linkUrl:'https://user:password@example.com/'});
 await click('link',{linkUrl:'javascript:void(0)'});await click('image',{srcUrl:'data:image/svg+xml,x'});
 await click('selection',{selectionText:'ignored'},true);await click('selection',{selectionText:'a'.repeat(32769)});
 assert.equal(msgs.length,4);
 console.log('PASS: only three menus, explicit payloads only, no tab, private context, size and URL checks, file badges');
})();
