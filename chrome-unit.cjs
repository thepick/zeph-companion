// Behavior that a local unpacked extension cannot exercise through the Store.
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
const event = () => ({addListener(fn) { this.fire = fn; }});
const messages = [], timers = [], alarms = [];
let reloads = 0, ports = 0;
const port = {onMessage:event(), onDisconnect:event(), postMessage(m){messages.push(m.command)}};
const chrome = {
  contextMenus:{onClicked:event()},
  action:{onClicked:event(), setTitle(){}, setIcon(){}, setBadgeText(){}, setBadgeBackgroundColor(){}},
  alarms:{onAlarm:event(), create(name){alarms.push(name)}, clear(){}},
  runtime:{onInstalled:event(), onStartup:event(), onUpdateAvailable:event(),
    connectNative(){ports++; return port},
    reload(){reloads++},
    async sendNativeMessage(host,m){
      assert.equal(host,'local.zeph.status');
      messages.push(m.command);
      return true;
    }}
};
const scope = {chrome,URL,TextEncoder,clearTimeout,setTimeout:(fn,ms)=>timers.push([fn,ms])};
vm.runInNewContext(fs.readFileSync('addon/background.js','utf8'),scope);
(async()=>{
  assert.deepEqual(messages,['badge']);
  for (const delay of [1000,2000,4000,8000,16000]) {
    port.onDisconnect.fire();
    const [fn,ms]=timers.shift();
    assert.equal(ms,delay);
    fn();
  }
  port.onDisconnect.fire();
  assert.deepEqual(alarms,['zeph-reconnect']);
  chrome.alarms.onAlarm.fire({name:alarms[0]});
  chrome.alarms.onAlarm.fire({name:alarms[0]});
  assert.equal(ports,7);
  port.onMessage.fire(0);
  const click=(text,incognito=false)=>chrome.contextMenus.onClicked.fire(
    {menuItemId:'selection',selectionText:text},{incognito});
  const before=messages.length;
  await click('private',true);
  await click('é'.repeat(16385));
  await chrome.action.onClicked.fire({incognito:true});
  assert.equal(messages.length,before);
  await click('é'.repeat(16384));
  assert.equal(messages.at(-1),'draft:'+'%C3%A9'.repeat(16384));
  let resolve;
  chrome.runtime.sendNativeMessage=()=>new Promise(done=>{resolve=done});
  const busy=click('sample');
  chrome.runtime.onUpdateAvailable.fire();
  assert.equal(reloads,0);
  resolve(true);
  await busy;
  scope.applyUpdate();
  assert.equal(reloads,1);
  console.log('PASS Chrome alarm retry, duplicate wake, incognito, UTF-8 boundary and deferred update');
})();
