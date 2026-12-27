'use strict';
// Only explicit menu actions leave the browser, as plain text for the local desktop app.
const host = 'local.zeph.status';
const items = [
  ['link', 'Share link with Zeph Companion'],
  ['image', 'Share image address with Zeph Companion'],
  ['selection', 'Share selected text with Zeph Companion']
];
browser.runtime.onInstalled.addListener(async () => {
  await browser.menus.removeAll();
  for (const [id,title] of items) {
    browser.menus.create({id,title,contexts:[id],documentUrlPatterns:['https://*/*','http://*/*']});
  }
});

let count, delay = 1000, warning, busy = false;
function show() {
  const offline = count === undefined;
  const badge = warning ? '!' : offline ? '×' : count > 99 ? '99+' : count ? String(count) : '';
  const status = offline ? 'Open Zeph Companion. If the badge stays disconnected, go to Settings > Advanced > Browser add-on > Set up.' :
    count ? count + (count === 1 ? ' new file' : ' new files') : 'No new files';
  browser.action.setTitle({title:'Zeph Companion • ' + (warning || status)});
  browser.action.setBadgeText({text:badge});
  browser.action.setBadgeBackgroundColor({color:warning || offline ? '#955300' : '#bf0e3f'});
}
let clear;
function warn(message) {
  warning = message;
  show();
  clearTimeout(clear);
  clear = setTimeout(() => { warning = undefined; show(); }, 6500);
}
function watch() {
  const port = browser.runtime.connectNative(host);
  port.onMessage.addListener(value => {
    if (!Number.isSafeInteger(value) || value < 0) return;
    count = value;
    delay = 1000;
    show();
  });
  port.onDisconnect.addListener(() => {
    count = undefined;
    show();
    setTimeout(watch,delay);
    delay = Math.min(60000, delay * 2);
  });
  port.postMessage('badge');
}
function capture(info) {
  if (info.menuItemId === 'selection') return info.selectionText;
  const value = info.menuItemId === 'link' ? info.linkUrl : info.menuItemId === 'image' ? info.srcUrl : null;
  if (typeof value !== 'string' || !/^https?:\/\//i.test(value) || /[\x00-\x20\x7f]/.test(value)) return;
  try {
    const u = new URL(value);
    if (!u.username && !u.password) return value;
  } catch { /* No draft for an invalid address. */ }
}
browser.menus.onClicked.addListener(async (info,tab) => {
  if (busy || !tab || tab.incognito) return;
  const value = capture(info);
  if (typeof value !== 'string' || !value.trim() || value.includes('\0'))
    return warn('Choose a web link, an image with a web address or selected text.');
  if (new TextEncoder().encode(value).length > 32768) return warn('Select less text and try again.');
  busy = true;
  try {
    const result = await browser.runtime.sendNativeMessage(host,'draft:' + encodeURIComponent(value));
    if (result !== true) warn('Check the desktop inbox. Finish any open draft first.');
    else { warning = undefined; show(); }
  } catch {
    warn('Open Zeph Companion, then check Settings > Advanced > Browser add-on > Set up.');
  } finally { busy = false; }
});
// Register synchronously so Firefox and Zen start this event page on browser startup.
// Loading the page opens the native port once, regardless of which event woke it.
browser.runtime.onStartup.addListener(show);
show();
watch();
