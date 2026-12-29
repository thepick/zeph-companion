const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict"),test=require("node:test");
const script=fs.readFileSync(__dirname+"/watch.js","utf8");
function app(origin="https://app.zeph.to", frame=false) {
 const events=[],items=[],listeners={};
 let callback,logged=false;
 const window={chrome:{webview:{postMessage:v=>events.push(v),addEventListener:(k,v)=>listeners[k]=v}}};window.top=frame?{}:window;
 const ctx={window,Blob,File,clearTimeout,setTimeout:()=>{},clearInterval,setInterval:()=>{},
  location:{origin,pathname:"/login"},navigator:{onLine:true},addEventListener:(k,v)=>listeners[k]=v,
  MutationObserver:class{constructor(f){callback=f}observe(){}},
  document:{body:{appendChild(){}},createElement:()=>({remove(){},addEventListener(k,f){this.change=f}}),querySelectorAll:()=>items,querySelector:s=>logged&&s.includes("data-shortcut")?{}:null}};
 window.WebSocket=class{addEventListener(k,fn){this[k]=fn}};ctx.localStorage={getItem:key=>key==="zeph_device_id"?"me":null}; vm.runInNewContext(script,ctx);
 return {events,ctx,listeners,run:callback,login(){logged=true;ctx.location.pathname="/";callback()},
 add(title,action="Open"){items.push({querySelector:k=>({textContent:k==="[data-title]"?title:action})})}};
}
test("no untrusted hosts or subframes",()=>{
 for(const url of ["http://app.zeph.to","https://app.zeph.to.invalid","https://example.com"])assert.equal(app(url).run,undefined);
 assert.equal(app(undefined,true).run,undefined);
});
test("login, inbox, connectivity and sign-out",()=>{
 const a=app();a.listeners.DOMContentLoaded();a.run();a.login();a.ctx.navigator.onLine=false;a.listeners.offline();a.ctx.navigator.onLine=true;a.listeners.online();a.ctx.location.pathname="/login";a.run();
 assert.deepEqual(a.events,["login","ready","offline","ready","login"]);
});
test('five attachments arrive in order, multiple chunks and empty file included', async()=>{
 const a=app();a.login();
 const received=[];let drops=0,released=0;
 a.ctx.window.chrome.webview.releaseBuffer=()=>released++;
 const send={textContent:"Send",disabled:false};
 const sheet={querySelector:()=>null,querySelectorAll:s=>s==='button'?[send]:received.map(f=>({textContent:f.name}))};
 a.ctx.document.querySelector=s=>s.includes("data-shortcut")?{}:drops?sheet:null;
 a.ctx.DataTransfer=class{items={add:f=>received.push(f)}};
 a.ctx.DragEvent=class{};
 a.ctx.window.dispatchEvent=()=>{drops++};
 let seq=0;
 async function part(index,name,size,offset,data,count=5,id=1){
   const b=Uint8Array.from(data).buffer;
   await a.listeners.sharedbufferreceived({getBuffer:()=>b,additionalData:{id,seq:seq++,index,count,size,offset,name,length:b.byteLength,expires:Date.now()+15000}});
 }
 await part(0,'A & B.txt',4,0,[1,2,3]);await part(0,'A & B.txt',4,3,[4]);
 await part(1,'ไทย.txt',0,0,[]);await part(2,'test.txt',1,0,[7]);await part(3,'test.txt',1,0,[8]);
 assert.equal(drops,0);await part(4,'test#5',1,0,[9]);
 assert.equal(drops,1);assert.ok(a.events.includes('staged:1'));assert.equal(released,6);
 assert.equal(a.events.at(-1),'attached:5');
 assert.deepEqual(received.map(f=>f.size),[4,0,1,1,1]);
 assert.deepEqual([...new Uint8Array(await received[0].arrayBuffer())],[1,2,3,4]);
 seq=0;await part(0,'no',0,0,[],1,2);assert.equal(a.events.at(-1),'occupied:2');assert.equal(drops,1);
 send.disabled=true;a.run();assert.equal(a.events.at(-1),'occupied-ui');
 send.disabled=false;a.run();assert.equal(a.events.at(-1),'attached:5');
 received.splice(2,1);a.run();assert.equal(a.events.at(-1),'occupied-ui');
 drops=0;a.run();assert.equal(a.events.at(-1),'ready');
});
test('six files, incomplete sequence and signed-out inbox rejected',async()=>{
 const a=app();a.login();let releases=0;a.ctx.window.chrome.webview.releaseBuffer=()=>releases++;
 const send=(id,count,seq)=>a.listeners.sharedbufferreceived({getBuffer:()=>new ArrayBuffer(1),additionalData:{id,count,seq,index:0,size:1,length:1,offset:0,name:'a',expires:Date.now()+15000}});
 await send(1,6,0);await send(2,2,1);a.ctx.location.pathname='/login';await send(3,1,0);
 assert.equal(releases,3);assert.deepEqual(a.events.slice(-3),['file-error:1','file-error:2','occupied:3']);
});

test("incoming English alerts only and no content forwarding",()=>{
 const a=app();a.login();a.add("File sent");a.add("New File received","Undo");a.add("private message");a.run();
 a.add("New File received");a.run();a.run();a.add("New Text received");a.run();
 assert.deepEqual(a.events,["ready","file","push"]);
});
test("attachment count from incoming Zeph events, dedup and toast fallback",()=>{
 const a=app();a.login();
 const socket=new a.ctx.window.WebSocket();
 function push(pushId,senderDeviceId,count,origin="wss://ws.zeph.to"){
  socket.message({origin,data:JSON.stringify({type:"push.new",data:{pushId,senderDeviceId,type:"file",files:Array(count).fill({fileName:"private.txt"})}})});
 }
 push('bad','remote',3,'wss://example.com');push('self','me',5);
 push('1','remote',3);push('1','remote',3);
 a.add("New File received");a.add("New File received");a.add("New File received");a.run();
 push('2','remote',2);push('3','remote',1);push('4','remote',0);
 assert.deepEqual(a.events,['ready','files:3','file','files:2','files:1','files:1']);
});

test('phone alerts stay silent before opt-in and never become file or push events',()=>{
 const a=app();a.login();
 a.ctx.window.Notification={permission:'denied'};
 const Socket=a.ctx.window.WebSocket;
 const ws=new Socket();
 const data=JSON.stringify({type:'ephemeral',data:{subtype:'mirror',action:'posted',
  notification:{notificationKey:'private-test-id',appName:'Sample',title:'PRIVATE'}}});
 ws.message({origin:'wss://ws.zeph.to',data});
 a.run();
 assert.deepEqual(a.events,['ready']);
 a.listeners.message({data:{zephPrefs:'1',phone:'1',phoneGeneration:'1'}});
 ws.message({origin:'wss://example.com',data});
 ws.message({origin:'wss://ws.zeph.to',data});
 a.run();
 assert.deepEqual(a.events,['ready']); // No active socket or matching new banner.
});
test('auto-download and filename previews require opt-in and a uniquely matched incoming row',()=>{
 const a=app();a.login();
 const jobs=[],clicks=[];
 a.ctx.setTimeout=fn=>jobs.push(fn);
 const toggle=(auto,preview='0')=>a.listeners.message({data:{zephPrefs:'1',auto,preview}});
 const card=key=>({'__reactFiber$fixture':{key},querySelectorAll:()=>['Download','Send'].map(textContent=>({textContent,hasAttribute:()=>false,click:()=>clicks.push([key,textContent])}))});
 const cards=['other','new','dup','dup','later'].map(card);
 a.ctx.document.querySelectorAll=s=>s.includes('push-card')?cards:[];
 const s=new a.ctx.window.WebSocket();
 const push=(pushId,senderDeviceId='remote')=>s.message({origin:"wss://ws.zeph.to",data:JSON.stringify({type:"push.new",data:{pushId,senderDeviceId,type:"file",files:[{fileName:"report.txt"}]}})});
 push('old');assert.equal(jobs.length,0);assert.deepEqual(a.events,['ready','files:1']);
 toggle('1','1');push('new','me');push('new');push('new');assert.equal(jobs.length,1);
 jobs.shift()();assert.deepEqual(clicks,[['new','Download']]);assert.ok(a.events.includes('preview:report.txt'));
 push('dup');jobs.shift()();push('later');toggle('0');jobs.splice(0).forEach(f=>f());assert.equal(clicks.length,1);
 toggle('1');a.ctx.localStorage.getItem=()=>null;push('other');assert.equal(jobs.length,0);
});
test('Explorer attachments select only one matching destination and never click Send',async()=>{
 for(const [names,wanted,last,expected] of [[['Phone','PC'],'Phone','',['Phone']],[['PC','PC'],'PC','',[]],[['Phone'],'Work','',[]],[['Phone','PC'],'Phone','PC',['PC']]]){
  const a=app(),clicked=[];a.login();
  a.listeners.message({data:{zephPrefs:'1',recipient:wanted,last,remember:last?'1':'0'}});
  const radio=names.map(name=>({querySelector:()=>({textContent:name}),getAttribute:()=>false,click:()=>clicked.push(name)}));
  const sheet={querySelector:()=>null,querySelectorAll:s=>s==='button'?[{textContent:'Send',click:()=>clicked.push('Send')}]:s.includes('radiogroup')?radio:[{textContent:'note.txt'}]};
  let drop=false;
  a.ctx.document.querySelector=s=>s.includes('data-shortcut')?{}:drop?sheet:null;
  a.ctx.window.dispatchEvent=()=>{drop=true};a.ctx.DataTransfer=class{items={add(){}}};a.ctx.DragEvent=class{};
  a.ctx.window.chrome.webview.releaseBuffer=()=>{};
  await a.listeners.sharedbufferreceived({getBuffer:()=>new ArrayBuffer(1),additionalData:{id:1,count:1,seq:0,index:0,size:1,length:1,offset:0,name:'note.txt',expires:Date.now()+15000}});
  assert.deepEqual(clicked,expected);assert.equal(a.events.at(-1),'attached:1');
  a.ctx.navigator.onLine=false;a.listeners.offline();assert.ok(a.events.includes('draft-open'));assert.ok(!a.events.includes('draft-closed'));
  drop=false;a.run();assert.ok(a.events.includes('draft-closed'));
 }
});
