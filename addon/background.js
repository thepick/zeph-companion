'use strict';
// Only explicit menu actions share content. Toolbar activation sends a fixed command.
const worker = typeof document === 'undefined' && typeof chrome !== 'undefined';
const api = worker ? chrome : browser;
const menus = worker ? api.contextMenus : api.menus;
const setup = worker ? 'Enable Chrome in Zeph Companion Desktop using the local setup instructions.' :
  'Open Zeph Companion, then check Settings > Advanced > Browser add-on > Set up.';
const host = 'local.zeph.status';
function message(command) {
  return worker ? {command} : command;
}
function request(command) {
  return api.runtime.sendNativeMessage(host, message(command));
}
const items = [
  ['link', 'Share link with Zeph Companion'],
  ['image', 'Share image address with Zeph Companion'],
  ['selection', 'Share selected text with Zeph Companion']
];
api.runtime.onInstalled.addListener(async () => {
  await menus.removeAll();
  for (const [id,title] of items) {
    menus.create({id,title,contexts:[id],documentUrlPatterns:['https://*/*','http://*/*']});
  }
});

let count, delay = 1000, warning, busy = false;
// Match the Windows tray count using the same 256 px artwork.
let logo, lastIcon, revision = 0;
async function numberedIcon(label) {
  if (!logo) {
    const url = api.runtime.getURL('icon.png');
    if (worker) {
      logo = await createImageBitmap(await (await fetch(url)).blob());
    } else {
      logo = new Image();
      logo.src = url;
    }
  }
  if (!worker) await logo.decode();
  const size = 256;
  const canvas = worker ? new OffscreenCanvas(size, size) : document.createElement('canvas');
  canvas.width = canvas.height = size;
  const ctx = canvas.getContext('2d');
  ctx.drawImage(logo, 0, 0, size, size);
  if (label) drawCount(ctx, size, label);
  return iconPixels(ctx, size);
}
function drawCount(ctx, size, label) {
  const fontPercent = label.length === 1 ? 63 : label.length === 2 ? 58 : 46;
  const heightPercent = label.length === 1 ? 61 : label.length === 2 ? 58 : 54;
  const h = Math.round(size * heightPercent / 100);
  ctx.font = 'bold ' + Math.round(size * fontPercent / 100) + 'px "Segoe UI", sans-serif';
  const m = ctx.measureText(label);
  const ink = m.actualBoundingBoxRight + m.actualBoundingBoxLeft;
  const w = Math.max(h, Math.min(size, ink + size * 0.23));
  ctx.fillStyle = '#d51c39';
  ctx.beginPath();
  ctx.roundRect(size - w, 0, w, h, h / 2);
  ctx.fill();
  ctx.fillStyle = '#fff';
  ctx.translate(size - w / 2, 0);
  // Leave room at the sides if a fallback font has wider numerals.
  ctx.scale(Math.min(1, (w - size * 0.16) / ink), 1);
  ctx.fillText(label, (m.actualBoundingBoxLeft - m.actualBoundingBoxRight) / 2,
    (h + m.actualBoundingBoxAscent - m.actualBoundingBoxDescent) / 2);
}
function iconPixels(ctx, size) {
  // Average the covered pixels explicitly. Firefox can use a low-quality
  // sampling filter when a canvas is reduced to a 16 px toolbar icon.
  const pixels = ctx.getImageData(0, 0, size, size).data;
  const imageData = {};
  for (const n of [16, 20, 24, 32, 48, 64]) {
    const image = imageData[n] = new ImageData(n, n);
    const edge = i => Math.round(i * size / n);
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      const x0 = edge(x), x1 = edge(x + 1), y0 = edge(y), y1 = edge(y + 1);
      let r = 0, g = 0, b = 0, a = 0;
      for (let j = y0; j < y1; j++) for (let i = x0; i < x1; i++) {
        const p = (j * size + i) * 4, alpha = pixels[p + 3];
        r += pixels[p] * alpha;
        g += pixels[p + 1] * alpha;
        b += pixels[p + 2] * alpha;
        a += alpha;
      }
      if (a) image.data.set([r / a, g / a, b / a, a / ((x1 - x0) * (y1 - y0))], (y * n + x) * 4);
    }
  }
  return {imageData};
}
async function paint(label, alert) {
  const current = ++revision;
  try {
    // Setting a path after ImageData can leave Chrome showing the old count.
    // Submit the unbadged logo through the same pixel path when clearing it.
    const icon = (worker || label) ? await numberedIcon(label) : {path:'icon.png'};
    if (current !== revision) return;
    await api.action.setIcon(icon);
    if (current !== revision) return;
    await api.action.setBadgeText({text:alert});
  } catch {
    if (current !== revision) return;
    // If canvas isn't available, keep the exact count in the tooltip
    // and let the browser draw its standard badge.
    lastIcon = undefined;
    await api.action.setIcon({path:'icon.png'}).catch(() => {});
    if (current === revision) await api.action.setBadgeText({text:alert || label});
  }
}
function show() {
  const offline = count === undefined;
  const alert = warning && !warning.keepCount ? '!' : offline ? '×' : '';
  const label = alert || !count ? '' : count > 99 ? '99+' : String(count);
  const status = offline ? setup :
    count ? count + (count === 1 ? ' new file' : ' new files') : 'No new files';
  const title = warning ? warning.message : status + ' • Open desktop inbox';
  api.action.setTitle({title:'Zeph Companion • ' + title});
  if (lastIcon === (alert || label)) return;
  lastIcon = alert || label;
  api.action.setBadgeBackgroundColor({color:alert ? '#955300' : '#d51c39'});
  paint(label, alert).catch(() => { lastIcon = undefined; });
}
let clear;
function warn(message, keepCount = false) {
  warning = {message, keepCount: keepCount && count > 0};
  show();
  clearTimeout(clear);
  clear = setTimeout(() => { warning = undefined; show(); }, 6500);
}
const retry = 'zeph-reconnect';
let connected = false;
function watch() {
  if (connected) return;
  connected = true;
  let port;
  function disconnected() {
    connected = false;
    count = undefined;
    show();
    // A suspended worker loses its timers. Use an alarm for longer retries.
    if (worker && delay >= 30000) api.alarms.create(retry, {when: Date.now() + delay});
    else setTimeout(watch, delay);
    delay = Math.min(60000, delay * 2);
  }
  try { port = api.runtime.connectNative(host); }
  catch { disconnected(); return; }
  port.onMessage.addListener(value => {
    if (!Number.isSafeInteger(value) || value < 0) return;
    if (worker && count === undefined) api.alarms.clear(retry);
    count = value;
    if (!count && warning?.keepCount) warning = undefined;
    delay = 1000;
    show();
  });
  port.onDisconnect.addListener(() => {
    if (worker) void api.runtime.lastError;
    disconnected();
  });
  port.postMessage(message('badge'));
}
// A successful request only opens the app. The desktop badge port confirms any count change.
let opening = false, pendingUpdate = false;
function applyUpdate() {
  if (pendingUpdate && !opening && !busy) {
    pendingUpdate = false;
    api.runtime.reload();
  }
}
if (worker) {
  api.alarms.onAlarm.addListener(alarm => { if (alarm.name === retry) watch(); });
  api.runtime.onUpdateAvailable.addListener(() => { pendingUpdate = true; applyUpdate(); });
}
api.action.onClicked.addListener(async (tab, info) => {
  if (opening || !tab || tab.incognito || (info?.button ?? 0) !== 0) return;
  opening = true;
  try {
    const opened = await request('open-inbox');
    if (opened !== true) return warn('Couldn’t open Zeph. Update the Windows app and try again.', true);
    warning = undefined;
    show();
    if (count) setTimeout(() => {
      if (count && !warning) warn('Bring the Zeph inbox to the front to clear the local file count.', true);
    }, 1800);
  } catch {
    warn(setup, true);
  } finally { opening = false; applyUpdate(); }
});
function capture(info) {
  if (info.menuItemId === 'selection') return info.selectionText;
  const value = info.menuItemId === 'link' ? info.linkUrl : info.menuItemId === 'image' ? info.srcUrl : null;
  if (typeof value !== 'string' || !/^https?:\/\//i.test(value) || /[\x00-\x20\x7f]/.test(value)) return;
  try {
    const u = new URL(value);
    if (!u.username && !u.password) return value;
  } catch { /* No draft for an invalid address. */ }
}
menus.onClicked.addListener(async (info,tab) => {
  if (busy || !tab || tab.incognito) return;
  const value = capture(info);
  if (typeof value !== 'string' || !value.trim() || value.includes('\0'))
    return warn('Choose a web link, an image with a web address or selected text.');
  if (new TextEncoder().encode(value).length > 32768) return warn('Select less text and try again.');
  busy = true;
  try {
    const result = await request('draft:' + encodeURIComponent(value));
    if (result !== true) warn('Check the desktop inbox. Finish any open draft first.');
    else { warning = undefined; show(); }
  } catch {
    warn(setup);
  } finally { busy = false; applyUpdate(); }
});
// Register listeners synchronously before connecting to the desktop.
// Loading the page opens the native port once, regardless of which event woke it.
api.runtime.onStartup.addListener(show);
show();
watch();
