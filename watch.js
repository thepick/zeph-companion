(() => {
  if (window !== window.top || location.origin !== 'https://app.zeph.to') return;
  const emit = kind => window.chrome.webview.postMessage(kind);
  const inbox = () => location.pathname === '/' && navigator.onLine &&
    document.querySelector('button[data-shortcut="new"]');
  const busy = () => document.querySelector('[data-testid="compose-sheet"],[role="dialog"],[aria-modal="true"],dialog[open]');
  // Only settings selected by the local host enter the inbox. No authority to save
  // settings, supply a local path, choose an arbitrary selector, or submit a draft.
  let options={highlight:'1'}, highlightStyle, localName='', known=[],lastList='';
  const label=x=>typeof x==='string'&&x.length<=120&&!/[\u0000-\u001f]/.test(x)?x.trim():'';
  function applyAppearance(){
    if(document.documentElement){
      document.documentElement.classList.toggle('zc-feed-images',options.feedImages==='1');
      refreshImages();
    }
    if(highlightStyle){highlightStyle.disabled=options.highlight==='0';labelPicker()}
    if(options.dark!==undefined&&document.documentElement)
      document.documentElement.classList.toggle('dark',options.dark==='1');
  }
  // An explicit browser share may only fill an empty Zeph draft.
  let preparing=false;
  async function prepareText(raw){
    const value=raw.replace(/\r\n?/g,'\n');
    const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
    const button=inbox();
    if(!button||button.disabled||busy()||!value.trim()||value.length>32768)return false;
    let touched=false;
    const mark=e=>{if(e.isTrusted)touched=true};
    const events=['input','pointerdown','keydown','compositionstart','change'];
    const selector='textarea[aria-describedby="compose-kind"]';
    for(const name of events)document.addEventListener(name,mark,true);
    try{
      button.click();
      let field;
      for(let i=0;i<45&&!touched;i++){
        await delay(50);
        const fields=document.querySelectorAll(selector);
        if(fields.length===1&&fields[0].getClientRects().length){field=fields[0];break;}
      }
      if(!field)return false;
      await delay(360);
      const sheet=field.closest('[data-testid="compose-sheet"],[role="dialog"]');
      if(!inbox()||touched||!sheet||!field.isConnected||field.disabled||field.readOnly||field.value||
         !field.getClientRects().length||document.querySelectorAll(selector).length!==1||
         (field.maxLength>=0&&value.length>field.maxLength)||
         sheet.querySelector('p.truncate + p')||
         [...sheet.querySelectorAll('input[type=file]')].some(f=>f.files?.length))return false;
      const setter=Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set;
      setter.call(field,value);
      field.dispatchEvent(new Event('input',{bubbles:true}));
      await delay(160);
      if(!field.isConnected||field.value!==value)return false;
      if(!touched)field.focus();
      return true;
    }finally{for(const name of events)document.removeEventListener(name,mark,true);}
  }
  window.chrome.webview.addEventListener('message',e=>{
    if(typeof e.data==='string'&&e.data.startsWith('draft:')){
      if(preparing)return;
      preparing=true;
      prepareText(e.data.slice(6)).catch(()=>false).then(ok=>{
        preparing=false;emit(ok?'text-staged':'text-blocked');
      });
      return;
    }
    if(e.data==='open-inbox'){
      if(navigator.onLine&&!busy()&&!preparing&&roster.current()&&
         /^\/(notifications|settings|channels)(\/|$)/.test(location.pathname)&&
         !document.querySelector('form:focus-within,textarea:focus,[contenteditable=true]:focus'))
        replaceView(new URL('/',location.origin));
      return;
    }
    if(typeof e.data?.phoneActive==='string'||typeof e.data?.phoneClosed==='string'){
      if(options.phoneGeneration===e.data.phoneGeneration)phone.acknowledge(e.data);
      return;
    }
    if(e.data?.zephPrefs!=='1')return;
    if(options.phoneGeneration!==e.data.phoneGeneration)phone.clear();
    options=e.data;applyAppearance();historyIdentity();
  });
  function publish(){
    const list=[localName,...known].join('\n');
    if(list!==lastList){lastList=list;emit('devices:'+list);}
  }
  // Only the inbox has a resizable pair. Leave Zeph's single-pane view intact.
  const panes=(()=>{
    const key='zeph-companion.inboxSplit';
    let left,right,pair,frame,grip,observer,drag,ratio,header;
    try{
      const saved=Number(localStorage.getItem(key));
      if(saved>0&&saved<1)ratio=saved;
    }catch{}
    function save(){
      try{if(ratio)localStorage.setItem(key,String(ratio));else localStorage.removeItem(key)}catch{}
    }
    function layout(desired){
      const space=pair.clientWidth-grip.offsetWidth;
      if(space<2)return;
      const low=Math.min(300,Math.floor(space*.44));
      const high=Math.max(low,space-360);
      const normal=Math.min(480,Math.max(380,innerWidth*.24));
      const target=desired??(ratio?ratio*space:normal);
      const width=Math.min(high,Math.max(low,Math.round(target)));
      if(desired!==undefined)ratio=width/space;
      left.style.setProperty('--zc-width',width+'px');
      for(const [attr,value] of [['min',low],['max',high],['now',width]])grip.setAttribute('aria-value'+attr,value);
      grip.setAttribute('aria-valuetext',width+' pixels wide');
    }
    function finish(cancel){
      if(!drag)return;
      const {id,original}=drag;drag=null;
      pair.classList.remove('zc-drag');
      if(grip.hasPointerCapture(id))grip.releasePointerCapture(id);
      if(cancel){ratio=original;layout()}else save();
    }
    function clear(){
      if(!pair)return;
      observer.disconnect();finish(true);grip.remove();
      frame.classList.remove('zc-frame');pair.classList.remove('zc-pair');
      left.classList.remove('zc-stream');left.style.removeProperty('--zc-width');
      right.classList.remove('zc-detail');
      frame.style.removeProperty('--zc-list-left');
      frame.style.removeProperty('--zc-list-width');
      left=right=pair=frame=grip=observer=header=null;
    }
    function identify(line){
      const stream=line?.closest('section.overflow-y-auto');
      const group=stream?.parentElement;
      const sections=group?.querySelectorAll(':scope > section');
      return group?.matches('.flex.items-stretch.overflow-hidden')&&sections.length===2&&sections[0]===stream&&sections[1].classList.contains('overflow-y-auto')?group:null;
    }
    function sync(line){
      const group=identify(line);
      if(!group){clear();return null}
      const sections=group.querySelectorAll(':scope > section'),stream=sections[0];
      if(header===line&&left===stream&&pair===group&&right===sections[1]&&grip?.parentNode===pair)return pair;
      clear();
      left=stream;right=sections[1];pair=group;frame=group.parentElement;
      frame.classList.add('zc-frame');pair.classList.add('zc-pair');
      left.classList.add('zc-stream');right.classList.add('zc-detail');
      grip=document.createElement('div');grip.className='zc-grip';grip.tabIndex=0;
      grip.setAttribute('role','separator');grip.setAttribute('aria-orientation','vertical');
      grip.setAttribute('aria-label','Streams width');
      grip.title='Drag to resize Streams. Use the arrow keys to adjust or double-click to reset.';
      grip.addEventListener('pointerdown',e=>{
        if(e.button!==0||!e.isPrimary||drag||busy())return;
        e.preventDefault();grip.focus({preventScroll:true});grip.setPointerCapture(e.pointerId);
        drag={id:e.pointerId,x:e.clientX,width:left.offsetWidth,original:ratio};
        pair.classList.add('zc-drag');
      });
      grip.addEventListener('pointermove',e=>{
        if(drag?.id===e.pointerId)layout(drag.width+e.clientX-drag.x);
      });
      grip.addEventListener('pointerup',e=>{if(drag?.id===e.pointerId)finish(false)});
      for(const name of ['pointercancel','lostpointercapture'])grip.addEventListener(name,e=>{if(drag?.id===e.pointerId)finish(true)});
      function reset(){finish(true);ratio=undefined;layout();save()}
      grip.addEventListener('dblclick',reset);
      grip.addEventListener('keydown',e=>{
        if(e.key==='Tab')return;
        e.stopPropagation();
        if(e.key==='Escape'){finish(true);return}
        if(drag||e.altKey||e.ctrlKey||e.metaKey)return;
        const step=e.shiftKey?48:12;
        const delta={ArrowLeft:-step,ArrowRight:step,Home:-Infinity,End:Infinity}[e.key];
        if(e.key==='Enter'){e.preventDefault();reset()}
        if(typeof delta==='number'){e.preventDefault();layout(left.offsetWidth+delta);save()}
      });
      right.before(grip);
      // The Streams heading shares both edges with search and the cards.
      // Follow the actual content box, including compact padding and scrollbars.
      header=line;
      function align(){
        const box=line.getBoundingClientRect();
        if(!box.width)return;
        frame.style.setProperty('--zc-list-left',(box.left-frame.getBoundingClientRect().left)+'px');
        frame.style.setProperty('--zc-list-width',box.width+'px');
      }
      observer=new ResizeObserver(entries=>{
        if(pair!==group||header!==line)return;
        if(entries.some(e=>e.target===pair))layout();
        align();
      });
      observer.observe(pair);observer.observe(line);layout();align();
      return pair;
    }
    function intact(line,host){
      return pair?pair.isConnected&&pair.parentNode===frame&&left.parentNode===pair&&left.contains(line)&&grip.parentNode===pair&&right.parentNode===pair&&host.parentNode===frame:
        host.parentNode===line.parentNode&&!identify(line);
    }
    return {sync,clear,intact,isDivider:target=>target===grip};
  })();
  // Device presence stays in the inbox. No second login or socket.
  // Zeph may return a last-seen timestamp without a live status.
  const roster=(()=>{
    let rows=[],owner='',socket,live=false,paused=false,seq=0,accepted=0,cutoff=0;
    const changes=new Map();
    let host,root,details,summary,strip,list,notice,manage,refresh,timer,anchor,attempted=false,socketId='';
    const current=()=>localStorage.getItem('zeph_device_id')||'';
    function reset(){
      phone.clear(true);
      cutoff=accepted=++seq;
      clearTimeout(timer);timer=undefined;attempted=false;
      if(owner&&location.pathname!=='/login')emit('devices:\n');
      socketId='';owner='';rows=[];changes.clear();socket=undefined;live=paused=false;
      localName='';known=[];lastList='';
      host?.remove();host=anchor=undefined;panes.clear();
    }
    function start(){
      const id=current();
      if((owner&&owner!==id)||(socketId&&socketId!==id))reset();
      return ++seq;
    }
    function invalidate(){
      phone.clear(true);
      paused=true;live=false;cutoff=++seq;changes.clear();
      for(const r of rows)r.online=null;
      render();
    }
    function connect(ws){
      if((owner&&owner!==current())||(socketId&&socketId!==current()))reset();
      if(socket&&socket!==ws)invalidate();
      socket=ws;
      const id=socketId=current();
      ws.addEventListener('open',()=>{
        if(socket!==ws||!id||id!==current()||!navigator.onLine)return;
        if(paused)invalidate();
        paused=false;live=true;render();
      });
      ws.addEventListener('close',()=>{if(socket===ws)invalidate()});
    }
    function event(ws,type,data){
      if(socket!==ws||!socketId||socketId!==current()||!navigator.onLine)return;
      if(paused&&type==='pong'){paused=false;live=true;render()}
      if(!live||!data?.deviceId)return;
      if(type!=='device.online'&&type!=='device.offline')return;
      const id=data.deviceId;
      if(typeof id!=='string'||(!changes.has(id)&&changes.size>=256))return;
      const online=type==='device.online';
      const row=rows.find(r=>r.id===id);
      const previous=changes.get(id);
      // Only an actual connection transition advances the local clock.
      const wasOnline=row?.online??previous?.online;
      const seen=online||wasOnline?Date.now():row?.seen||previous?.seen||0;
      changes.set(id,{online,seen,seq:++seq});
      if(row){row.online=online;row.seen=seen;render()}
    }
    function snapshot(devices,id,start){
      if(!id||id!==current()||start<accepted||location.pathname==='/login'||!Array.isArray(devices))return;
      const valid=devices.filter(d=>typeof d?.deviceId==='string'&&d.deviceId);
      if(!valid.some(d=>d.deviceId===id)||new Set(valid.map(d=>d.deviceId)).size!==valid.length){
        accepted=start;rows=[];changes.clear();known=[];localName='';emit('devices:\n');lastList='';render();return;
      }
      accepted=start;owner=id;
      const prior=new Map(rows.map(r=>[r.id,r.seen]));
      rows=valid.map(d=>{
        const change=changes.get(d.deviceId);
        const newer=change&&(change.seq>start||typeof d.isOnline!=='boolean');
        if(change&&!newer)changes.delete(d.deviceId);
        const online=newer?change.online:start>cutoff&&typeof d.isOnline==='boolean'?d.isOnline:null;
        const stamp=typeof d.lastSeenAt==='string'&&/^\d{4}-\d\d-\d\dT/.test(d.lastSeenAt)?Date.parse(d.lastSeenAt):NaN;
        const reported=stamp>0&&stamp<=Date.now()?stamp:0;
        const kind=label(d.type);
        const name=label(d.nickname);
        return {id:d.deviceId,self:d.deviceId===id,name,kind,online,
          seen:Math.max(reported,prior.get(d.deviceId)||0,change?.seen||0)};
      }).sort((a,b)=>Number(b.self)-Number(a.self));
      for(const [k,v] of changes)if(v.seq<=start&&!rows.some(r=>r.id===k))changes.delete(k);
      localName=rows[0].name;
      known=rows.filter(r=>!r.self&&r.kind&&r.name).map(r=>r.name);
      publish();render();
    }
    function element(tag,cls,text){
      const el=document.createElement(tag);
      el.className=cls;el.textContent=text;return el;
    }
    function render(){
      if(!host)return;
      const now=Date.now();
      const offline=!navigator.onLine||paused;
      const compact=[],full=[],description=[];
      let online=0,unknown=0;
      const ordered=[...rows].sort((a,b)=>Number(b.self)-Number(a.self)||Number(b.online===true)-Number(a.online===true));
      for(const r of ordered){
        const up=offline?null:r.self&&live?true:r.online;
        const kind=({android:'Android',ios:'iOS',web:'Web',windows:'Windows',chrome:'Chrome'})[r.kind.toLowerCase()]||r.kind;
        const name=r.name||(r.self?'This PC':kind||'Device');
        const phone=kind==='Android'||kind==='iOS';
        // A backgrounded mobile app may still receive pushes.
        const down=!phone&&up===false;
        const state=up===true?'Online':down?'Offline':'Unknown';
        if(up===true)online++;
        if(state==='Unknown')unknown++;
        const dot=element('span','dot '+(up===true?'online':down?'offline':phone?'mobile':'unknown'),'');
        dot.setAttribute('aria-hidden','true');
        const small=element('span','mini','');
        small.append(dot,element('b','',r.self?'This PC':name),element('span','state',state));
        const exact=up!==true&&r.seen&&r.seen<=now?'Last seen '+new Date(r.seen).toLocaleString('en-US',{month:'short',day:'numeric',year:'numeric',hour:'numeric',minute:'2-digit'}):'';
        small.title=name+' · '+state+(exact?' · '+exact:'');
        if(compact.length<3)compact.push(small);
        const entry=element('div',r.self?'entry self':'entry','');
        const left=element('div','info','');
        left.append(element('strong','',name));
        const extra=[r.self&&name!=='This PC'?'This PC':!r.self&&kind!==name?kind:''];
        if(extra.some(Boolean))left.append(element('small','',extra.filter(Boolean).join(' · ')));
        const status=element('span',up===true?'status active':'status',state);
        if(exact)status.title=exact;
        status.prepend(dot.cloneNode(true));entry.append(left,status);full.push(entry);
        description.push(name+(r.self?' (this PC)':'')+' '+state);
      }
      if(rows.length>3)compact.push(element('span','extra','+'+(rows.length-3)));
      if(!rows.length)compact.push(element('span','empty',offline?'Disconnected':'Waiting for Zeph'));
      const scroll=list.scrollTop;
      strip.replaceChildren(...compact);list.replaceChildren(...full);
      list.scrollTop=scroll;
      root.querySelector('.count').textContent=!rows.length||offline?'':unknown===rows.length?'Status unknown':
        online+' online'+(unknown?' · '+unknown+' unknown':'');
      summary.setAttribute('aria-label',['Devices',...description].join(', '));
      notice.textContent=offline?'Live status unavailable. Reconnect to Zeph to see updates.':
        !rows.length?'Zeph hasn’t returned the device list yet.':!live?'Showing the latest device list. Waiting for live updates.':'';
    }
    // A warm launch can skip the list GET. Ask Zeph's own active device
    // query once if needed, without reading the persistent cache or tokens.
    async function refreshList(){
      if(!host?.isConnected||location.pathname!=='/'||!current()||busy()||!navigator.onLine||refresh.disabled)return;
      attempted=true;
      const button=refresh,initial=accepted;
      button.disabled=true;button.textContent='Refreshing…';
      try{
        let node=fiber(anchor);
        const queryKey=['devices','all'];
        for(let i=0;node&&i<100;i++,node=node.return){
          const client=node.memoizedProps?.client;
          if(typeof client?.getQueryState!=='function'||typeof client.refetchQueries!=='function'||!client.getQueryState(queryKey))continue;
          await client.refetchQueries({queryKey,exact:true,type:'active'},{cancelRefetch:false});
          break;
        }
      }catch{/* Keep the last known list when Zeph is unavailable. */}
      finally{
        if(refresh===button&&host?.isConnected){
          button.disabled=false;button.textContent='Refresh';
          if(accepted===initial)notice.textContent='Couldn’t refresh. Check Manage devices.';
        }
      }
    }
    function build(){
      host=document.createElement('div');host.id='zc-devices';
      root=host.attachShadow({mode:'open'});
      root.innerHTML=`
        <style>
        :host{display:block;min-width:0;margin-top:9px;position:relative;z-index:12;container-type:inline-size;font:13px/1.35 "Segoe UI Variable Text","Segoe UI",sans-serif;color:hsl(var(--foreground));text-align:left}
        :host(.wide){flex:none;margin:0;border-bottom:1px solid hsl(var(--border));background:hsl(var(--card))}
        *{box-sizing:border-box}
        details{background:hsl(var(--card));border-radius:6px}
        summary,.entry,.status,.mini,.strip,a{display:flex;align-items:center;gap:7px;min-width:0}
        summary{cursor:pointer;min-height:36px;padding:7px 10px;list-style:none;user-select:none;font-weight:600}
        :host(.wide) summary{min-height:42px;padding-inline:var(--zc-list-left,20px) 20px}
        summary:hover,a:hover{background:hsl(var(--surface-high))}
        summary:focus-visible,a:focus-visible{outline:2px solid hsl(var(--primary));outline-offset:-2px}
        svg,.dot,.status,.state{flex:none}
        svg,a{color:hsl(var(--primary))}
        .chevron{color:hsl(var(--muted-foreground))}
        details[open] .chevron{transform:rotate(180deg)}
        .count{font-size:12px;font-weight:500;color:hsl(var(--muted-foreground));flex:none}
        .active{font-weight:600;color:var(--zc-online,#087357)}
        .strip{flex:1;gap:16px;margin:0 10px}
        .mini,.status{gap:6px;font-size:13px}
        .mini+.mini{border-left:1px solid hsl(var(--border));padding-left:16px}
        .state{font-size:12px;color:hsl(var(--muted-foreground));font-weight:400}
        .online~.state{color:var(--zc-online,#087357)}
        b{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-weight:550;unicode-bidi:isolate}
        .panel{position:absolute;top:calc(100% + 3px);left:0;width:100%;max-height:60vh;overflow:auto;overscroll-behavior:contain;background:hsl(var(--card));border:1px solid hsl(var(--border));border-radius:8px;box-shadow:0 6px 22px #0003}
        :host(.wide) .panel{left:var(--zc-list-left,20px);width:var(--zc-list-width,calc(100% - 40px))}
        @container (max-width:760px){.state{display:none}}
        @container (max-width:560px){
          .count,.heading{display:none}
          .strip{gap:7px;margin:0}
          .mini,.status{font-size:12px;gap:4px}
          .mini+.mini{padding-left:7px}
          .mini:first-child{flex:none}
        }
        @container (max-width:300px){.icon{display:none}.mini:first-child{flex:0 1 auto}}
        .dot{display:inline-grid;place-items:center;width:8px;height:8px;border-radius:50%;color:hsl(var(--muted-foreground))}
        .online{background:var(--zc-online,#087357)}
        .offline{border:1.5px solid currentColor}
        .mobile{background:var(--zc-mobile,#c48b00)}
        .status{max-width:60%;line-height:1.3}
        .state{white-space:nowrap}
        .unknown::before{content:'?'}
        .unknown{font:700 12px/8px "Segoe UI",sans-serif}
        .entry{justify-content:space-between;gap:14px;padding:7px 12px;border-top:1px solid hsl(var(--border))}
        .list{max-height:min(43vh,340px);overflow:auto;overscroll-behavior:contain}
        .self{background:hsl(var(--primary) / .085)}
        .self small{font-weight:600;color:hsl(var(--primary))}
        .info{min-width:0;overflow-wrap:anywhere}
        strong{display:block;font-weight:600;unicode-bidi:isolate}
        small,.note,.empty,.extra{color:hsl(var(--muted-foreground));font-size:12px;font-weight:400}
        small{display:block;margin-top:2px}
        .note{padding:8px 12px;border-top:1px solid hsl(var(--border))}
        .note:empty{display:none}
        footer{display:flex;justify-content:space-between;align-items:center;border-top:1px solid hsl(var(--border))}
        a,button{font:inherit;border:0;background:none;padding:8px 12px;cursor:pointer;color:hsl(var(--primary));text-decoration:none;font-weight:600;border-radius:6px}
        button:hover{background:hsl(var(--surface-high))}
        button:focus-visible{outline:2px solid hsl(var(--primary));outline-offset:-3px}
        button:disabled{color:hsl(var(--muted-foreground));cursor:default}
        a:hover{text-decoration:underline}
        @media(forced-colors:active){.mobile{border:2px solid CanvasText;forced-color-adjust:none;background:Canvas}.online{background:CanvasText;forced-color-adjust:none}summary:focus-visible,a:focus-visible{outline-color:Highlight}}
        </style>
        <details><summary><svg class="icon" aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 17H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v2M9 17v4m-4 0h7"/><rect x="15" y="10" width="7" height="11" rx="1.5"/></svg><span class="heading">Devices</span><span class="strip"></span><span class="count"></span><svg aria-hidden="true" class="chevron" width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="m3 6 5 5 5-5"/></svg></summary>
        <div class="panel"><div class="list"></div><div class="note"></div><footer><a href="/settings/devices">Manage devices<span aria-hidden="true">→</span></a><button type="button">Refresh</button></footer></div></details>`;
      details=root.querySelector('details');summary=root.querySelector('summary');
      strip=root.querySelector('.strip');list=root.querySelector('.list');notice=root.querySelector('.note');
      refresh=root.querySelector('button');refresh.addEventListener('click',refreshList);
      manage=root.querySelector('a');
      manage.addEventListener('click',e=>{if(busy()||e.ctrlKey||e.shiftKey||e.metaKey)e.preventDefault()});
      manage.addEventListener('auxclick',e=>e.preventDefault());
      root.addEventListener('keydown',e=>{
        if(e.key==='Escape'&&details.open){e.preventDefault();details.open=false;summary.focus()}
        e.stopPropagation();
      });
      render();
    }
    function dismiss(e){
      if(details?.open&&e.target!==host&&!panes.isDivider(e.target))details.open=false;
    }
    addEventListener('pointerdown',dismiss,true);
    addEventListener('focusin',dismiss,true);
    addEventListener('keydown',e=>{
      if(details?.open&&panes.isDivider(e.target)&&e.key==='Escape'&&!e.defaultPrevented)details.open=false;
    },true);
    function sync(){
      if(!document.documentElement)return;
      if(location.pathname==='/login'||(owner&&owner!==current())||(socketId&&socketId!==current())){
        if(owner||host||socket)reset();
        return;
      }
      if(location.pathname!=='/'){
        if(details)details.open=false;
        host?.remove();panes.clear();return;
      }
      if(!rows.length&&!timer&&!attempted&&current()&&navigator.onLine&&!busy()){
        timer=setTimeout(()=>{timer=undefined;if(!rows.length)refreshList()},2000);
      }
      if(host?.isConnected&&anchor?.isConnected&&panes.intact(anchor,host))return;
      const line=document.querySelector('h1.font-display')?.parentElement;
      if(!line?.classList.contains('justify-between')||!line.parentElement?.classList.contains('px-5')){
        host?.remove();panes.clear();return;
      }
      if(!host)build();else if(!host.isConnected)render();
      anchor=line;
      details.open=false;
      const pair=panes.sync(line);
      host.classList.toggle('wide',!!pair);
      if(pair)pair.before(host);else line.after(host);
    }
    addEventListener('offline',invalidate);
    addEventListener('online',render);
    addEventListener('storage',e=>{if(e.key==='zeph_device_id'||e.key===null)sync()});
    function connected(ws){
      return socket===ws&&live&&!paused&&!!socketId&&socketId===current()&&navigator.onLine;
    }
    return {sync,snapshot,connect,event,start,current,connected};
  })();
  // The app already loads its device list. Observe only that response, without
  // sending IDs, authentication or keys to the host.
  if(typeof window.fetch==='function'){
    const original=window.fetch;
    window.fetch=function(...args){
      const request=original.apply(this,args);
      const url=typeof args[0]==='string'?args[0]:args[0]?.url;
      const endpoint='https://api.zeph.to/v1/devices';
      if(url===endpoint&&(args[1]?.method||args[0]?.method||'GET')==='GET'){
        const id=roster.current(),start=roster.start();
        request.then(res=>{
          if(!res.ok||res.url!==endpoint)return;
          return res.clone().json().then(json=>roster.snapshot(json?.data,id,start));
        }).catch(()=>{});
      }
      return request;
    };
  }
  const radio='[role="radiogroup"][aria-labelledby="compose-target-label"] button[role="radio"]';
  function targets(sheet){
    return Array.from(sheet.querySelectorAll(radio)).filter(b=>b.querySelector?.('span[aria-hidden="true"]'));
  }
  function targetName(b){return label(b.querySelector('span.truncate')?.textContent);}
  function choose(sheet){
    const buttons=targets(sheet);
    if(buttons.length){known=buttons.map(targetName).filter(Boolean);publish();}
    const wanted=options.remember==='1'?options.last:options.recipient;
    const choices=buttons.filter(b=>targetName(b)===wanted);
    if(wanted&&choices.length===1&&!choices[0].disabled){
      if(choices[0].getAttribute('aria-checked')!=='true')choices[0].click();
    }else{
      const group=sheet.querySelector?.('[aria-labelledby="compose-target-label"]');
      if(group&&!group.parentNode.querySelector('[data-zeph-unavailable]')){
        const warning=document.createElement('p');
        warning.dataset.zephUnavailable='1';warning.setAttribute('role',wanted?'alert':'status');
        warning.textContent=wanted?'Preferred device unavailable. Check the destination before sending.':
          'Where should these files go? Check the selected destination above.';
        warning.style.cssText='font-size:13px;margin:0 0 8px;font-weight:500';
        group.addEventListener('click',()=>warning.remove(),{once:true});
        group.after(warning);
      }
    }
  }
  addEventListener('click',e=>{
    if(!e.isTrusted||options.remember!=='1')return;
    const b=e.target.closest?.(radio),sheet=b?.closest('[data-testid="compose-sheet"]');
    if(!sheet)return;
    const name=targets(sheet).includes(b)?targetName(b):'';
    setTimeout(()=>{if(b.getAttribute('aria-checked')==='true')emit('chosen:'+name);},0);
  },true);
  // Zeph keys each feed row by its push ID. Only use a matching visible card
  // for a fresh push, and stop if Zeph changes its renderer or action labels.
  function fiber(el){
    const key=Object.keys(el).find(k=>k.startsWith('__reactFiber$'));
    return key&&el[key];
  }
  function cardKey(card){
    let node=fiber(card);
    for(let i=0;node&&i<5;i++,node=node.return)if(node.key!=null)return node.key;
    return null;
  }
  // Reuse only decoded detail pictures when Zeph omits the feed thumbnail.
  // Match both the transfer and file. Never use a filename as an identifier.
  const cardSelector='[data-testid="push-card"][data-push-type="file"]';
  const detailSelector='img.object-contain[alt][src]';
  const fallback=new WeakMap();
  function itemFor(el){
    let node=fiber(el);
    for(let i=0;node&&i<14;i++,node=node.return){
      const item=node.memoizedProps?.item;
      if(item?.pushId&&Array.isArray(item.files))return item;
    }
  }
  function matchesFile(card,id,key){
    const item=itemFor(card);
    return cardKey(card)===id&&item?.pushId===id&&item.files.some(f=>f.fileKey===key);
  }
  function hasPicture(card){
    const img=card.querySelector('button[data-list-item] img');
    return img?.complete&&img.naturalWidth>0;
  }
  function drawPreview(img){
    if(!img.complete||!img.naturalWidth||!img.naturalHeight||img.closest(cardSelector))return;
    const item=itemFor(img),key=fiber(img)?.return?.key;
    if(!key||!item?.files.some(f=>f.fileKey===key&&f.fileName===img.alt))return;
    const cards=Array.from(document.querySelectorAll(cardSelector)).filter(c=>cardKey(c)===item.pushId);
    if(cards.length!==1)return;
    const card=cards[0],button=card.querySelector('button[data-list-item]');
    const slot=button?.querySelector('div.mb-2');
    if(!slot||button.querySelector('canvas')||hasPicture(card)||!matchesFile(card,item.pushId,key))return;
    const canvas=document.createElement('canvas');
    const ratio=Math.min(1,640/img.naturalWidth,480/img.naturalHeight);
    canvas.width=Math.max(1,Math.round(img.naturalWidth*ratio));
    canvas.height=Math.max(1,Math.round(img.naturalHeight*ratio));
    const ctx=canvas.getContext('2d');
    if(!ctx)return;
    ctx.drawImage(img,0,0,canvas.width,canvas.height);
    canvas.setAttribute('aria-hidden','true');
    canvas.dataset.zcPicture='';
    fallback.set(canvas,{id:item.pushId,key});
    slot.prepend(canvas);
  }
  function refreshImages(){
    const enabled=options.feedImages==='1'&&location.pathname==='/';
    for(const canvas of document.querySelectorAll('canvas[data-zc-picture]')){
      const card=canvas.closest(cardSelector),meta=fallback.get(canvas);
      if(!enabled||!card||!meta||!matchesFile(card,meta.id,meta.key)||hasPicture(card))canvas.remove();
    }
    if(enabled)for(const img of document.querySelectorAll(detailSelector))drawPreview(img);
  }
  let imageFrame=0;
  function queueImages(){
    if(!imageFrame&&options.feedImages==='1'&&window.requestAnimationFrame)
      imageFrame=window.requestAnimationFrame(()=>{imageFrame=0;refreshImages()});
  }
  addEventListener('load',e=>{if(e.target?.matches?.(detailSelector)||e.target?.closest?.(cardSelector))queueImages()},true);
  // Zeph's card click also dismisses the push. Preview through its existing
  // deep link instead, without reading the file or adding a Back entry.
  function replaceView(url){
    history.replaceState(history.state,'',url);
    window.dispatchEvent(new PopStateEvent('popstate',{state:history.state}));
  }
  const streamBell=()=>document.querySelector('h1.font-display ~ div button[aria-label="Notifications"]');
  const inStream=()=>location.pathname==='/'&&navigator.onLine&&streamBell()&&!busy();
  let incoming;
  function followFile(data){
    incoming=null;
    if(marking||!document.documentElement||!inStream()||data.channelId||
       typeof data.pushId!=='string'||!roster.current())return;
    const params=new URLSearchParams(location.search);
    if(params.get('q')||params.get('channel')||params.get('tab')==='channels'||
       (params.has('type')&&params.get('type')!=='file'))return;
    incoming={id:data.pushId,owner:roster.current(),url:location.href,until:Date.now()+15000};
    revealFile();
  }
  function revealFile(){
    if(!incoming)return;
    const {id,owner,url,until}=incoming;
    if(Date.now()>until||location.href!==url||!inStream()||owner!==roster.current()||
       document.activeElement?.matches('input,textarea,[contenteditable="true"]')){
      incoming=null;return;
    }
    const stream=document.querySelector('.zc-stream');
    const matches=Array.from((stream||document).querySelectorAll(cardSelector)).filter(c=>cardKey(c)===id);
    if(matches.length!==1)return;
    const card=matches[0];
    const row=card.querySelector('button[data-list-item]');
    if(!row)return;
    if(document.activeElement?.matches('[data-testid="push-card"] button[data-list-item]'))
      row.focus({preventScroll:true});
    if(!stream){
      // In a one-pane window opening details would cover the list.
      incoming=null;
      card.scrollIntoView({block:'center',behavior:'instant'});
      document.querySelector('.zc-arrival')?.classList.remove('zc-arrival');
      card.classList.add('zc-arrival');
      return;
    }
    if(row.getAttribute('aria-current')!=='true'){
      if(!incoming.routed){
        incoming.routed=true;
        const next=new URL(location.href);
        next.searchParams.set('pushId',id);
        incoming.url=next.href;
        replaceView(next);
      }
      return;
    }
    incoming=null;
    stream.scrollTop=0;
    if(card.getBoundingClientRect().bottom>stream.getBoundingClientRect().bottom)
      card.scrollIntoView({block:'nearest',behavior:'instant'});
    const detail=document.querySelector('.zc-detail');
    if(detail){
      detail.scrollTop=0;
      for(const body of detail.querySelectorAll('.overflow-y-auto'))body.scrollTop=0;
    }
  }

  // Use the same signed-in client and query cache as Zeph without switching views.
  function streamContext(){
    const bell=location.pathname==='/'&&streamBell();
    const device=roster.current();
    if(!bell||!device)return;
    let node=fiber(bell),client,api,user;
    for(let n=0;node&&n<100;n++,node=node.return){
      const props=node.memoizedProps;
      if(props?.client?.invalidateQueries)client=props.client;
      const runtime=props?.runtime;
      if(runtime?.httpClient&&runtime.userId&&runtime.deviceId===device){
        api=runtime.httpClient;user=runtime.userId;
      }
    }
    if(client&&user)
      return {api,client,bell,user,key:JSON.stringify([user,device])};
  }
  // Local history is scoped to the signed-in inbox. Device alone is only
  // sufficient for temporary entries. No stored data comes back to the site.
  let lastHistoryIdentity='',historyDevice='';
  function historyIdentity(){
    const gen=options.historyGeneration;
    if(!gen){lastHistoryIdentity=historyDevice='';return}
    if(location.pathname==='/login'){lastHistoryIdentity=historyDevice='';return}
    let device='',user='';
    try{device=label(roster.current())}catch{}
    if(historyDevice&&historyDevice!==device){
      historyDevice=lastHistoryIdentity='';
      emit('history-revoke:'+gen);
      return;
    }
    if(!inbox())return;
    historyDevice=device;
    try{
      const ctx=streamContext();
      if(device&&ctx){
        const current=ctx.client.getQueryData?.(['auth','me'])?.userId;
        if(!current||current===ctx.user)user=label(ctx.user);
      }
      device=encodeURIComponent(device);
      user=encodeURIComponent(user);
    }catch{user='';device=''}
    const id=gen+':'+device+':'+user;
    if(id===lastHistoryIdentity)return;
    lastHistoryIdentity=id;
    emit('history-context:'+id);
  }
  addEventListener('storage',e=>{if(!e.key||e.key==='zeph_device_id')historyIdentity()});
  let marking=false;
  for(const type of ['pointerdown','keydown','wheel'])addEventListener(type,e=>{
    if(e.isTrusted)incoming=null;
  },true);
  function readError(message){
    const hint=document.createElement('div');
    hint.className='zc-read-error';hint.setAttribute('role','alert');
    hint.textContent=message;
    document.body.append(hint);
    setTimeout(()=>hint.remove(),6000);
  }
  async function markRead(button){
    if(marking||!button.isConnected||button.disabled||!inStream())return;
    document.querySelector('.zc-read-error')?.remove();
    const source=streamContext();
    if(typeof source?.api.post!=='function'){
      readError('Open Notifications to mark all as read.');
      return;
    }
    incoming=null;
    marking=true;
    button.setAttribute('aria-busy','true');
    button.setAttribute('aria-disabled','true');
    const same=()=>{
      if(location.pathname==='/')return source.key===streamContext()?.key;
      if(location.pathname==='/login')return false;
      const user=source.client.getQueryData?.(['auth','me'])?.userId;
      return !!user&&source.key===JSON.stringify([user,roster.current()]);
    };
    let saved=false;
    try{
      const result=await source.api.post('/pushes/dismiss-all',{});
      if(!same())return;
      const stamp=result?.data?.dismissedAllAt;
      if(typeof stamp!=='string'||!Number.isFinite(Date.parse(stamp)))throw Error();
      saved=true;
      // The account query updates Zeph’s read cutoff. Keep newer arrivals intact.
      await Promise.all([['auth','me'],['pushes']].map(queryKey=>
        source.client.invalidateQueries({queryKey},{throwOnError:true})));
    }catch{
      if(same())readError(saved?'Marked as read. Reload Zeph to refresh the list.':
        'Couldn’t confirm Mark all as read. Check Notifications and try again.');
    }finally{
      marking=false;
      button.removeAttribute('aria-busy');
      button.removeAttribute('aria-disabled');
      streamActions();
    }
  }
  function streamActions(){
    if(!document.documentElement)return;
    revealFile();
    if(location.pathname!=='/')return;
    const bell=streamBell();
    if(!bell)return;
    const line=bell.parentElement.parentElement;
    let button=line.querySelector('.zc-mark-read');
    if(!button){
      button=document.createElement('button');
      button.type='button';button.className='zc-mark-read';
      button.title='Mark all as read';button.setAttribute('aria-label',button.title);
      button.innerHTML='<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m2 12 5 5L17 6M12 16l2 2 9-10"/></svg><span>Mark all as read</span>';
      button.addEventListener('click',e=>{
        if(e.isTrusted&&e.detail<=1)markRead(button);
      });
      bell.parentElement.before(button);
    }
    const disabled=!navigator.onLine||!bell.querySelector('span');
    if(disabled&&document.activeElement===button)bell.focus({preventScroll:true});
    if(button.disabled!==disabled)button.disabled=disabled;
  }
  // Direct Streams only. Reuse the feed's own client and Query cache, as
  // Zeph does for its detail trash button. Never access downloads or tokens.
  const streamHistory=(()=>{
    const cardSel='[data-testid="push-card"]';
    const valid=id=>typeof id==='string'&&/^[A-Za-z0-9_:-]{1,180}$/.test(id);
    const direct=item=>item&&!item.channelId&&!/^agent\./.test(item.type)&&valid(item.pushId);
    let key='',hidden=new Set(),modal,redirect='';
    function feed(){
      const source=streamContext();
      if(source&&typeof source.api.get==='function'&&typeof source.api.del==='function')
        return {...source,key:'zeph-companion.hidden.'+source.key};
    }
    function save(ids){
      if(!key)throw Error();
      if(ids.size)localStorage.setItem(key,JSON.stringify([...ids]));
      else localStorage.removeItem(key);
      hidden=ids;
    }
    function selectNext(removed){
      const url=new URL(location.href);
      if(!removed.has(url.searchParams.get('pushId'))){redirect='';return}
      const next=Array.from(document.querySelectorAll(cardSel)).find(c=>{
        const id=cardKey(c);return valid(id)&&!removed.has(id)&&!hidden.has(id);
      });
      const select=next&&document.querySelector('.zc-stream');
      if(select)url.searchParams.set('pushId',cardKey(next));
      else url.searchParams.delete('pushId');
      if(redirect===url.href)return;
      redirect=url.href;
      // Zeph automatically reopens the first cached post on a bare URL change.
      // Its own Close action also records that the user cleared the selection.
      const close=!select&&document.querySelector('.zc-detail button[aria-label="Close"]');
      if(close)close.click();
      else replaceView(url);
    }
    function button(text,cls,action){
      const b=document.createElement('button');
      b.type='button';b.textContent=text;b.className=cls;
      b.addEventListener('click',e=>{
        e.stopPropagation();
        if(e.isTrusted&&e.detail<=1&&b.isConnected&&!b.disabled)action(b);
      });
      return b;
    }
    function open(trigger,item){
      const source=feed();
      if(!source||source.key!==key||busy()||modal||marking)return;
      const single=!!item,original=location.href;
      const box=modal=document.createElement('dialog');
      box.className='zc-history-dialog';box.setAttribute('aria-labelledby','zc-history-title');
      const heading=document.createElement('h2');heading.id='zc-history-title';
      const desc=document.createElement('p');desc.setAttribute('aria-live','polite');
      const actions=document.createElement('div');
      box.append(heading,desc,actions);
      let running=false,stop=false;
      const same=()=>box.open&&modal===box&&source.key===feed()?.key&&location.href===original;
      function close(){
        if(running){stop=true;desc.textContent='Stopping after this post…';return}
        box.close();box.remove();modal=null;
        if(trigger.isConnected&&trigger.getClientRects().length)trigger.focus({preventScroll:true});
        else document.querySelector('.zc-clear')?.focus({preventScroll:true});
      }
      box.oncancel=e=>{e.preventDefault();close()};
      box.addEventListener('keydown',e=>e.stopPropagation());
      function screen(title,text,choices=[],dismiss='Cancel'){
        heading.textContent=title;desc.textContent=text;
        const cancel=button(dismiss,'zc-cancel',close);
        actions.replaceChildren(...choices,cancel);
        if(box.open)cancel.focus({preventScroll:true});
      }
      function done(title,text,choices=[]){screen(title,text,choices,'Done')}
      function local(ids){
        const before=hidden;
        try{save(ids)}catch{done('Couldn’t save changes','Check local storage and try again.');return}
        sync();
        done(ids.size?'Hidden on this PC':'History restored',
          ids.size?'Your posts are still in Zeph. Use Clear inbox to restore hidden posts.':'Your hidden posts are visible again.',
          [button('Undo','',()=>{if(feed()?.key!==source.key)return;
            try{save(before);sync();close()}catch{done('Couldn’t undo','Check local storage and try again.')}
          })]);
      }
      async function remove(ids){
        if(!same()||!navigator.onLine)return close();
        running=true;
        const removed=new Set();
        screen('Deleting from Zeph','Waiting for Zeph…',[],'Stop');
        try{
          for(const id of ids){
            if(stop||!same()||!navigator.onLine)break;
            desc.textContent='Deleting post '+(removed.size+1)+' of '+ids.size+'…';
            await source.api.del('/pushes/'+id);
            removed.add(id);
          }
        }catch{/* An interrupted request may have reached Zeph. Never retry automatically. */}
        running=false;
        if(source.key!==feed()?.key)return close();
        if(removed.size){
          try{save(new Set([...hidden].filter(id=>!removed.has(id))))}catch{}
          if(incoming&&removed.has(incoming.id))incoming=null;
          redirect='';
          selectNext(removed);
          // Drop only confirmed posts, even if the subsequent refresh fails.
          try{
            source.client.setQueriesData?.({queryKey:['pushes','all']},cache=>
              cache?.pages?{...cache,pages:cache.pages.map(page=>({
                ...page,data:page.data.filter(post=>!removed.has(post.pushId))
              }))}:cache);
          }catch{/* Always show the confirmed result and refresh, even if Zeph changes its cache. */}
        }
        const complete=removed.size===ids.size;
        done(complete?'Deleted from Zeph':stop?'Deletion stopped':'Couldn’t finish',
          'Zeph confirmed '+removed.size+' of '+ids.size+' deletions. '+
          (complete?'Downloaded files are unchanged.':'Refresh your inbox before trying again.'));
        try{
          await source.client.invalidateQueries({queryKey:['pushes']},{throwOnError:true});
        }catch{desc.textContent+=' Reload Zeph to refresh the list.'}
      }
      function restore(){
        return hidden.size?[button('Restore hidden posts on this PC','',()=>{
          if(same())local(new Set());
        })]:[];
      }
      function confirm(ids){
        if(!same())return close();
        const label=ids.size===1?'1 post':ids.size+' posts';
        const erase=button('Delete '+label+' everywhere','zc-danger',()=>remove(ids));
        screen('Delete '+label+' from Zeph?',
          (single?'This removes the whole post and all its attachments. ':'This includes hidden posts and all attachments. ')+
          'It affects every synced device and can’t be undone. Downloaded files stay on disk.',
          [erase]);
        erase.disabled=true;
        if(single){
          // A rapid second click on the previous choice cannot confirm it.
          setTimeout(()=>{erase.disabled=false},500);
        }else{
          const check=document.createElement('input'),ack=document.createElement('label');
          check.type='checkbox';ack.append(check,'I want to delete the entire inbox.');
          check.onchange=()=>{erase.disabled=!check.checked};
          erase.before(ack);
        }
      }
      function choices(ids){
        if(!same())return close();
        const title=single?'Remove post':'Clear inbox';
        const n=ids.size,visible=[...ids].some(id=>!hidden.has(id));
        const name=single&&(item.files?.[0]?.fileName||item.title||item.url||item.body||item.type);
        const text=single?String(name).slice(0,160)+(item.files?.length>1?' · '+item.files.length+' files in this post':''):
          n+' direct '+(n===1?'post':'posts')+' across all dates, including hidden posts. Channels are excluded.';
        const list=[];
        if(visible)list.push(button(single?'Hide on this PC':'Hide all on this PC','',()=>{
          if(same())local(new Set([...hidden,...ids]));
        }));
        if(!single)list.push(...restore());
        if(n)list.push(button(single?'Delete from Zeph…':'Delete all from Zeph…','zc-danger',()=>confirm(ids)));
        screen(title,text,list);
      }
      document.body.append(box);
      screen('Clear inbox','Counting posts…');box.showModal();
      if(single){choices(new Set([item.pushId]));return}
      const params=new URL(original).searchParams;
      if(params.get('q')||params.get('type')||params.get('channel')||params.get('tab')==='channels'){
        done('Clear inbox','Clear your search and select All to manage the entire inbox.',restore());return;
      }
      if(!navigator.onLine){done('Clear inbox','Reconnect to Zeph to load all posts.',restore());return}
      // Freeze every page before confirmation. Never delete by position,
      // include later arrivals, or silently treat a partial page as all.
      (async()=>{
        const ids=new Set(),cursors=new Set();
        let cursor='';
        for(;;){
          if(!same())return;
          const data=await source.api.get('/pushes?limit=20&scope=direct'+(cursor?'&cursor='+encodeURIComponent(cursor):''));
          if(!same())return;
          if(!Array.isArray(data?.data)||typeof data.pagination?.hasMore!=='boolean')throw Error();
          for(const entry of data.data){
            if(entry?.channelId||/^agent\./.test(entry?.type))continue;
            if(!direct(entry)||ids.has(entry.pushId))throw Error();
            ids.add(entry.pushId);
          }
          if(!data.pagination.hasMore)break;
          cursor=data.pagination.cursor;
          if(!cursor||typeof cursor!=='string'||cursors.has(cursor)||cursors.size>=500)throw Error();
          cursors.add(cursor);desc.textContent=ids.size+' posts found. Counting…';
        }
        choices(ids);
      })().catch(()=>{if(same())done('Couldn’t load the full inbox','Nothing was removed. Check your connection and try again.',restore())});
    }
    function sync(){
      if(!document.documentElement)return;
      const source=feed();
      if(!source){
        if(modal&&location.pathname!=='/'){modal.close();modal.remove();modal=null}
        return;
      }
      if(key!==source.key){
        if(modal){modal.close();modal.remove();modal=null}
        key=source.key;hidden=new Set();redirect='';
        try{
          const stored=JSON.parse(localStorage.getItem(key)||'[]');
          if(Array.isArray(stored))hidden=new Set(stored.filter(valid));
        }catch{/* An unreadable preference must never hide a post. */}
      }
      const line=source.bell.parentElement.parentElement;
      const search=line.parentElement.querySelector('input[data-shortcut="search"]')?.parentElement;
      const clear=line.parentElement.querySelector('.zc-clear')||button('Clear inbox','zc-clear',b=>open(b));
      if(search&&search.getClientRects().length){
        if(clear.parentNode!==search)search.append(clear);
      }else if(clear.parentNode!==line.parentElement)line.after(clear);
      for(const card of document.querySelectorAll(cardSel)){
        const id=cardKey(card);
        const row=card.querySelector(':scope > button[data-list-item],:scope > button[data-zc-row]');
        const existing=card.querySelector(':scope > .zc-trash');
        if(!valid(id)||!row){existing?.remove();continue;}
        const hide=hidden.has(id);
        card.classList.toggle('zc-hidden',hide);
        if(hide&&row.hasAttribute('data-list-item')){
          row.removeAttribute('data-list-item');row.setAttribute('data-zc-row','');
        }else if(!hide&&row.hasAttribute('data-zc-row')){
          row.removeAttribute('data-zc-row');row.setAttribute('data-list-item','true');
        }
        if(hide||!postFor(card,id)){existing?.remove();continue;}
        if(existing?.dataset.post===id)continue;
        existing?.remove();
        const trash=button('','zc-trash',b=>{
          if(cardKey(card)!==id)return;
          const post=postFor(card,id);
          if(post)open(b,post);
        });
        trash.dataset.post=id;
        trash.title='Remove post';trash.setAttribute('aria-label','Remove post');
        trash.innerHTML='<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7m4-7v7"/></svg>';
        card.append(trash);
      }
      const selected=new URLSearchParams(location.search).get('pushId');
      document.querySelector('.zc-detail')?.classList.toggle('zc-concealed',hidden.has(selected));
      const none=hidden.size&&!document.querySelector('[data-testid="push-card"]:not(.zc-hidden)');
      let hint=line.parentElement.querySelector('.zc-empty');
      if(none&&!hint){
        hint=document.createElement('p');hint.className='zc-empty';
        hint.textContent='Posts are hidden on this PC. Use Clear inbox to restore them.';
        line.parentElement.append(hint);
      }else if(!none&&hint)hint.remove();
      selectNext(hidden);
    }
    function postFor(card,id){
      let n=fiber(card);
      for(let i=0;n&&i<10;i++,n=n.return){
        const post=n.memoizedProps?.item;
        if(post?.pushId===id)return direct(post)?post:null;
      }
    }
    window.matchMedia?.('(min-width:768px)').addEventListener('change',sync);
    return {sync};
  })();
  function receive(data){
    const files=Array.isArray(data.files)?data.files:[];
    if(options.preview==='1'&&label(files[0]?.fileName))emit('preview:'+label(files[0].fileName));
    if(options.auto!=='1'||!files.length||files.length>5||typeof data.pushId!=='string')return;
    const until=Date.now()+12000;
    const account=localStorage.getItem('zeph_device_id');
    if(!account||account===data.senderDeviceId)return;
    const attempt=()=>{
      if(options.auto!=='1'||account!==localStorage.getItem('zeph_device_id'))return;
      if(Date.now()>until){emit('auto-missed');return;}
      if(inbox()){
        const cards=Array.from(document.querySelectorAll('[data-testid="push-card"][data-push-type="file"]'))
          .filter(card=>cardKey(card)===data.pushId);
        if(cards.length===1){
          const action=files.length===1?'Download':'Download All';
          const buttons=Array.from(cards[0].querySelectorAll('button[type="button"]'))
            .filter(b=>!b.hasAttribute('data-list-item')&&b.textContent.trim()===action);
          if(buttons.length===1&&!buttons[0].disabled){
            buttons[0].click();return;
          }
        }
      }
      setTimeout(attempt,250);
    };
    setTimeout(attempt,150);
  }
  function labelPicker(){
    const sheet=document.querySelector('[data-testid="compose-sheet"]');
    const picker=sheet?.querySelector('div[role="button"]:is([aria-label="Drag & drop or click to select"],[data-zc-picker])');
    if(!picker)return;
    const attached=options.highlight!=='0'&&sheet.querySelector('svg + div > p.truncate + p');
    const next=attached?'Add more files':'Drag & drop or click to select';
    if(picker.getAttribute('aria-label')!==next){
      picker.toggleAttribute('data-zc-picker',!!attached);
      picker.setAttribute('aria-label',next);
    }
  }
  let completedSheet;
  function activity(){
    const sheet=document.querySelector('[data-testid="compose-sheet"]');
    if(!sheet){completedSheet=undefined;return;}
    labelPicker();
    if(sheet!==completedSheet&&Array.from(sheet.querySelectorAll('.text-success')).some(el=>el.textContent.trim()==='Upload complete')){
      completedSheet=sheet;if(options.complete==='1')emit('upload-done');
    }
  }
  addEventListener('DOMContentLoaded',()=>{emit('prefs-ready');applyAppearance();},{once:true});

  // Only decorate the file rows and add-file control in Zeph's own draft.
  // Keep its attachments, file picker, recipient and submit controls intact.
  const row='div:has(> svg + div > p.truncate + p):has(> button[aria-label])';
  addEventListener('DOMContentLoaded', () => {
    const sheet='[data-testid="compose-sheet"]';
    // Zeph ships a zero radius and some unstyled controls. Keep full-bleed
    // panes, round avatars and switches intact, independent of file highlights.
    const appearance=document.createElement('style');
    appearance.textContent=`
      .zc-frame {display:flex;flex-direction:column;min-height:0}
      .zc-frame > .zc-pair {flex:1 1 0%;min-height:0;height:auto}
      .zc-pair > section.zc-stream {flex:0 0 var(--zc-width,380px);width:var(--zc-width,380px);min-width:0;border-right:none;container:zcstream / inline-size}
      .zc-pair > section.zc-detail {flex:1 1 0%;min-width:0;container:zcdetail / inline-size}
      .zc-detail > .mx-auto.flex.h-full.w-full.flex-col {max-width:none}
      .zc-stream [data-testid="push-card"][data-push-type="link"] .flex > span.shrink-0.text-xs.font-medium {min-width:0;flex-shrink:1;overflow-wrap:anywhere}
      .zc-detail .selectable-text,.zc-stream [data-testid="push-card"] p {overflow-wrap:anywhere}
      .zc-detail :is(img,video) {max-width:100%}
      .zc-stream [data-testid="push-card"] .flex:has(>button:not([data-list-item])) {flex-wrap:wrap}
      .zc-pair .zc-grip {position:relative;width:10px;flex:none;cursor:col-resize;touch-action:none;user-select:none;outline:none}
      .zc-grip::before,.zc-grip::after {position:absolute;content:"";left:50%;transform:translateX(-50%);background:hsl(var(--border))}
      .zc-grip::before {top:0;bottom:0;width:1px}
      .zc-grip::after {top:calc(50% - 20px);height:40px;width:4px;border-radius:3px;background:hsl(var(--muted-foreground))}
      .zc-grip:is(:hover,:focus-visible)::before,.zc-drag .zc-grip::before {background:hsl(var(--primary));width:2px}
      .zc-grip:is(:hover,:focus-visible)::after,.zc-drag .zc-grip::after {background:hsl(var(--primary));width:6px}
      .zc-drag,.zc-drag * {cursor:col-resize;user-select:none}
      .zc-clear,.zc-trash {color:hsl(var(--muted-foreground));border-radius:var(--zc-control);cursor:pointer}
      .zc-clear {flex:none;font-size:12px;font-weight:600;padding:4px 6px;white-space:nowrap}
      .zc-clear:hover,.zc-trash:hover {color:hsl(var(--foreground));background:hsl(var(--card))}
      [data-testid="push-card"]:has(> .zc-trash) {position:relative}
      [data-testid="push-card"]:has(> .zc-trash) > button[data-list-item] {padding-right:29px}
      .zc-trash {position:absolute;right:5px;top:6px;width:32px;height:32px;display:grid;place-items:center}
      .zc-hidden,.zc-concealed > * {display:none!important}
      .zc-empty {margin:12px 0;font-size:13px;color:hsl(var(--muted-foreground))}
      .zc-history-dialog label {display:flex;align-items:center;gap:9px;font-size:13px;padding:6px 0 10px}
      .zc-history-dialog input {appearance:auto;width:16px;height:16px;flex:none;accent-color:hsl(var(--primary))}
      .zc-history-dialog button:disabled {cursor:default;opacity:.55}
      .zc-history-dialog {position:fixed;inset:0;margin:auto;background:hsl(var(--card));color:hsl(var(--foreground));width:min(370px,calc(100% - 32px));max-height:90vh;overflow:auto;border:1px solid hsl(var(--border));border-radius:12px;padding:22px;font:14px/1.45 "Segoe UI",sans-serif;box-shadow:0 12px 48px #0003}
      .zc-history-dialog::backdrop {background:#07162d66}
      .zc-history-dialog h2 {font-size:19px;font-weight:650;margin:0}
      .zc-history-dialog p {overflow-wrap:anywhere;margin:6px 0 18px;color:hsl(var(--muted-foreground))}
      .zc-history-dialog > div {display:grid;gap:7px}
      .zc-history-dialog button {border-radius:var(--zc-control);padding:9px;background:hsl(var(--surface-high));font-weight:600;cursor:pointer}
      .zc-history-dialog .zc-danger {color:#ae2130;background:#ffeded}
      .dark .zc-history-dialog .zc-danger {color:#ffb6bc;background:#50212b}
      .zc-history-dialog .zc-cancel {background:transparent;color:hsl(var(--muted-foreground))}
      .zc-history-dialog button:enabled:hover {filter:brightness(.94);text-decoration:underline}
      :is(.zc-clear,.zc-trash,.zc-history-dialog button):focus-visible {outline:2px solid hsl(var(--primary));outline-offset:1px}
      .zc-mark-read {display:flex;margin-left:auto;align-self:center;align-items:center;justify-content:center;min-height:36px;min-width:36px;padding-inline:5px;white-space:nowrap;color:hsl(var(--primary));font-size:12px;font-weight:600;border-radius:var(--zc-control)}
      .zc-mark-read:enabled:hover {background:hsl(var(--surface-high))}
      .zc-mark-read:focus-visible {outline:2px solid hsl(var(--ring));outline-offset:1px}
      .zc-read-error {position:fixed;z-index:2147483646;bottom:16px;left:50%;transform:translateX(-50%);max-width:calc(100vw - 32px);width:max-content;padding:10px 14px;border:1px solid hsl(var(--border));border-radius:var(--zc-control);font-size:13px;background:hsl(var(--card));color:hsl(var(--foreground))}
      .zc-mark-read:disabled,.zc-mark-read[aria-busy] {color:hsl(var(--muted-foreground));opacity:.65;cursor:default}
      .zc-mark-read svg {display:none}
      .zc-arrival {outline:2px solid hsl(var(--primary));outline-offset:-2px}
      @container zcstream (max-width:374px) {
        .zc-mark-read span {display:none}
        .zc-mark-read svg {display:block}
        .zc-stream .zc-mark-read + div {gap:3px}
      }
      .zc-stream > .px-5 {padding-inline:clamp(12px,calc(10cqi - 18px),20px)}
      @container zcstream (max-width:355px) {
        .zc-stream [data-testid="push-card"] .p-4 {padding:12px}
        .zc-stream .scrollbar-hide {gap:3px}
        .zc-stream button[aria-pressed] > span {padding-inline:7px}
      }
      @container zcdetail (max-width:430px) {
        .zc-detail .px-6 {padding-inline:14px}
        .zc-detail .flex:has(>p.truncate) {min-width:0}
      }
      @media (forced-colors:active) {
        .zc-grip::before,.zc-grip::after {background:CanvasText;forced-color-adjust:none}
        .zc-grip:focus-visible {outline:2px solid Highlight;outline-offset:-2px}
      }
      html:root {--radius:8px;--zc-control:calc(var(--radius) - 2px)}
      :is([data-testid="push-card"],[data-testid="compose-sheet"],[role="dialog"],[role="menu"],[role="listbox"],[role="alertdialog"],dialog) {border-radius:var(--radius)}
      :is(button.press-scale,button.w-full.justify-center,button.bg-primary,button.bg-secondary,button[aria-current],button[role="radio"],button[role="tab"],[role="menuitem"],[role="option"],input:not([type]),input:is([type="text"],[type="search"],[type="email"],[type="password"]),textarea,select,${sheet} button,${sheet} [role="button"],${sheet} ${row}):not(.rounded-full,[role="switch"],[data-list-item]) {border-radius:var(--zc-control)}
      div.bg-surface-high:has(> input[data-shortcut="search"]),
      div.flex.items-center.justify-center:is(.h-8.w-8,.h-9.w-9,.h-10.w-10):not(.rounded-full):has(> svg:only-child) {border-radius:var(--zc-control)}
      [data-testid="push-card"] > button[data-list-item] {border-radius:inherit}
      html:not(.zc-feed-images) ${cardSelector} button[data-list-item] :is(img,canvas[data-zc-picture]),
      html:not(.zc-feed-images) ${cardSelector} button[data-list-item] div.overflow-hidden:has(> img:only-child) {display:none}
      html.zc-feed-images ${cardSelector} button[data-list-item] :is(img,canvas[data-zc-picture]) {
        display:block;width:100%;height:auto;max-height:240px;object-fit:contain;
        background:hsl(var(--surface-low));border-radius:var(--zc-control)
      }
      html.zc-feed-images ${cardSelector} button[data-list-item] canvas[data-zc-picture] {
        margin-bottom:6px;pointer-events:none
      }
      html.zc-feed-images ${cardSelector} button[data-list-item]:has(canvas[data-zc-picture]) img {
        position:absolute;opacity:0;pointer-events:none;width:1px;height:1px
      }
      @media (forced-colors:none) {
        html:root {
          color-scheme:light;--background:220 43% 97%;--foreground:215 45% 15%;--card:0 0% 100%;--card-foreground:var(--foreground);
          --surface:var(--background);--surface-low:212 45% 94%;--surface-high:214 56% 91%;--surface-highest:215 88% 88%;
          --popover:var(--card);--popover-foreground:var(--foreground);--muted-foreground:215 20% 39%;
          --border:214 28% 82%;--primary:215 81% 43%;--primary-foreground:0 0% 100%;--ring:var(--primary);
        }
        html:root.dark {
          color-scheme:dark;--zc-online:#63dbac;--zc-mobile:#ffcf42;--background:220 21% 11%;--foreground:219 78% 96%;--card:215 21% 16%;--surface-low:219 28% 10%;
          --surface-high:214 21% 21%;--surface-highest:215 49% 26%;--muted-foreground:215 25% 76%;
          --border:217 21% 30%;--primary:213 100% 76%;--primary-foreground:219 28% 10%;
        }
      }
    `;
    document.head?.appendChild(appearance);
    const file=sheet+' '+row;
    const more=sheet+':has(svg + div > p.truncate + p) div[role="button"][data-zc-picker]';
    const style=document.createElement('style');
    style.textContent=`
      ${file} {background:#e2f6ec;color:#114933;box-shadow:inset 0 0 0 1px #84c7a5;padding:12px 14px}
      ${file} > svg {color:#087149;width:21px;height:21px}
      ${file} > div > p.truncate {color:#103e2d;font-size:15px;line-height:21px;font-weight:600}
      ${file} > div > p.truncate + p {color:#305948;font-size:13px;line-height:20px}
      ${file} > div > p.truncate + p::after {content:"✓ Attached";margin-left:14px;color:#06613b;font-weight:600;white-space:nowrap}
      ${file} > button {color:#24563f}
      ${file} > button:hover {color:#9c2222}
      ${more} {flex-direction:row;justify-content:center;padding:12px 8px;background:#f2f7ff;border:1px dashed #719cda;color:#164e9e}
      ${more}:hover {background:#e3efff;border-color:#175ab2}
      ${more} > svg {color:#175ab2;width:21px;height:21px}
      ${more} > div > p:first-child {font-size:0;line-height:0}
      ${more} > div > p:first-child::after {content:"Add more files";font-size:14px;line-height:20px;font-weight:600}
      ${more} > div > p + p {color:#395579;margin-top:2px}
      html.dark ${file} {background:#163a33;color:#d6f7eb;box-shadow:inset 0 0 0 1px #347360}
      html.dark ${file} > div > p.truncate {color:#edfff9}
      html.dark ${file} > div > p.truncate + p {color:#b7decf}
      html.dark ${file} > svg,html.dark ${file} > button,html.dark ${file} > div > p.truncate + p::after {color:#63dbac}
      html.dark ${file} > button:hover {color:#ff979c}
      html.dark ${more} {background:#202731;border-color:#5582bc;color:#aed1fc}
      html.dark ${more}:hover {background:#213c61;border-color:#87bdff}
      html.dark ${more} > svg {color:#87bdff}
      html.dark ${more} > div > p + p {color:#b2bfd1}
      @media (forced-colors:active) { ${file} {outline:1px solid CanvasText} }
    `;
    document.head?.appendChild(style);highlightStyle=style;applyAppearance();
  }, {once:true});
  // Equivalent to dropping a file onto the inbox. Zeph owns the draft and Send button.
  let batch, confirmed;
  function matches(sheet, names) {
    const rows = Array.from(sheet.querySelectorAll(row+' > div > p.truncate'), p=>p.textContent);
    return names.every(name=>{
      const i=rows.indexOf(name);
      if (i<0) return false;
      rows.splice(i,1);
      return true;
    });
  }
  const reset = () => { if (batch) clearTimeout(batch.timer); batch = undefined; };
  window.chrome.webview.addEventListener('sharedbufferreceived', async e => {
    const part = e.additionalData;
    const buffer = e.getBuffer();
    const reply = name => emit(name+':'+part.id);
    try {
      if (!(Date.now()<part.expires)) throw Error();
      if (!inbox() || busy()) {reset();return reply('occupied');}
      if (part.seq===0) {
        reset();
        batch={id:part.id,seq:0,files:[],parts:[],offset:0};
      }
      if (!batch || part.id!==batch.id || part.seq!==batch.seq ||
          part.index!==batch.files.length || part.count>5 || part.count<1 ||
          part.offset!==batch.offset || part.length>buffer.byteLength ||
          part.length+part.offset>part.size) throw Error();
      clearTimeout(batch.timer);
      batch.timer=setTimeout(reset,19000);
      batch.parts.push(new Blob([buffer.slice(0,part.length)]));
      batch.seq++;batch.offset+=part.length;
      if (batch.offset===part.size) {
        const type=({'png':'image/png','jpg':'image/jpeg','jpeg':'image/jpeg','pdf':'application/pdf','txt':'text/plain','gif':'image/gif','webp':'image/webp','mp4':'video/mp4','zip':'application/zip','csv':'text/csv'})[part.name.split('.').pop().toLowerCase()] || 'application/octet-stream';
        batch.files.push(new File(batch.parts,part.name,{type}));
        batch.parts=[];batch.offset=0;
      }
      if (batch.files.length<part.count) return emit('chunk:'+part.id+':'+part.seq);
      const files=batch.files;reset();
      const dt=new DataTransfer();
      for (const file of files) dt.items.add(file);
      if (!(Date.now()<part.expires)) throw Error();
      window.dispatchEvent(new DragEvent('drop',{dataTransfer:dt,bubbles:true,cancelable:true}));
      const names=files.map(f=>f.name);
      for (let i=0;i<40;i++) {
        const sheet=document.querySelector('[data-testid="compose-sheet"]');
        if (sheet && matches(sheet,names)) {
          confirmed={sheet,names};
          choose(sheet);
          reply('staged');
          status();
          return;
        }
        await new Promise(resolve=>setTimeout(resolve,100));
      }
      reply('file-error');
    } catch {reset();reply('file-error');}
    finally {window.chrome.webview.releaseBuffer(buffer);}
  });
  // Zeph decrypts the notification. Require a fresh rendered banner and toast.
  // The React key is notificationKey + "_" + render time. Never infer identity
  // from a translated label, an app name, or the next toast alone.
  const phone=(()=>{
    const banner='div.mx-5.mb-2.flex.items-center.gap-3.border';
    const lifetime=4000, recent=new Map();
    const pending=new Map(),active=new Map(),used=new WeakSet();
    let serial=0,cleanup,watch;
    function unwatch(){
      if(watch?.permission)watch.permission.removeEventListener('change',sync);
      clearInterval(watch?.fallback);
      watch=undefined;
    }
    async function watchPermission(item){
      // A persistent popup can outlast all DOM activity. Querying never prompts.
      try{
        const permission=await navigator.permissions.query({name:'notifications'});
        if(item!==watch)return;
        permission.addEventListener('change',sync);
        item.permission=permission;
      }catch{
        if(item!==watch)return;
        item.fallback=setInterval(sync,1000);
      }
      sync();
    }
    function acknowledge({phoneActive,phoneClosed}){
      if(phoneClosed){
        for(const [key,id] of active)if(id===phoneClosed)active.delete(key);
        if(!active.size)unwatch();
        return;
      }
      for(const [key,item] of recent){
        if(item.id===phoneActive){
          active.set(key,phoneActive);
          if(!watch)watchPermission(watch={});
          return;
        }
      }
    }
    function cancel(key){
      clearTimeout(pending.get(key)?.expiry);
      pending.delete(key);
    }
    function clear(notify=false){
      for(const key of pending.keys())cancel(key);
      clearTimeout(cleanup);
      if(notify&&(active.size||recent.size))emit('phone:reset:'+options.phoneGeneration);
      unwatch();
      active.clear();
      recent.clear();
    }
    function allowed(ws){
      return options.phone==='1'&&options.phoneGeneration&&roster.connected(ws)&&
        inbox()&&window.Notification?.permission==='denied';
    }
    function text(value,limit){
      return typeof value==='string'&&value.length<=limit&&
        !/[\u0000-\u001f\u007f-\u009f\u2028-\u202e\u2066-\u2069\ud800-\udfff]/u.test(value)?value.trim():'';
    }
    // Zeph renders title || body. Its banner component selects a single
    // {id, notification} snapshot from the store, even for encrypted posts.
    // Stay on this row's ancestor path. Never look up a message by sender.
    function details(row,key,app,value,posted){
      const id=cardKey(row);
      let found=posted;
      try{
        let node=fiber(row);
        for(let i=0;node&&i<18;i++,node=node.return){
          let hook=node.memoizedState;
          for(let j=0;hook&&j<96;j++,hook=hook.next){
            const selected=hook.memoizedState;
            if(selected?.id!==id||!selected.notification)continue;
            const n=selected.notification;
            if(found&&(found.title!==n.title||found.body!==n.body||found.appName!==n.appName||
               found.notificationKey!==n.notificationKey))return value;
            found=n;
          }
        }
        if(!found||found.notificationKey!==key||found.appName!==app||
           (found.title||found.body)!==value||typeof found.body!=='string')return value;
        const title=typeof found.title==='string'?found.title.trim():'';
        const body=found.body.trim();
        if(!body)return value;
        return title&&title!==body&&title!==app?title+'\n'+body:body;
      }catch{return value}
    }
    function multiline(raw){
      const s=raw.replace(/\r\n?|\u2028|\u2029/g,'\n').replace(/\t/g,' ')
        .replace(/[\u0000-\u0009\u000b-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069\ud800-\udfff]/gu,'').trim();
      if(s.length<=65536)return s;
      return s.slice(0,65535).replace(/[\ud800-\udbff]$/,'')+'…';
    }
    function event(ws,data){
      if(data?.subtype!=='mirror'||!roster.connected(ws))return;
      const key=data.notification?.notificationKey;
      if(typeof key!=='string'||!key.length||key.length>512)return;
      const now=Date.now();
      for(const [id,item] of recent)if(now-item.time>30000)recent.delete(id);
      const previous=recent.get(key);
      if(data.action==='removed'){
        cancel(key);
        const id=active.get(key)||previous?.id;
        if(id)emit('phone:close:'+options.phoneGeneration+':'+id);
        if(active.delete(key)&&!active.size)unwatch();
        // Quarantine canceled keys against a late decryption.
        if(previous?.id)recent.delete(key);
        return;
      }
      if(data.action!=='posted'||!allowed(ws)||active.has(key))return;
      if(previous||recent.size>=128){cancel(key);return}
      const item={time:now};
      recent.set(key,item);
      clearTimeout(cleanup);
      cleanup=setTimeout(()=>recent.clear(),30000);
      const posted=options.phonePreview==='1'&&!data.encrypted?data.notification:null;
      pending.set(key,{ws,item,posted,old:new Set(document.querySelectorAll(banner+','+selector)),
        expiry:setTimeout(()=>cancel(key),lifetime)});
    }
    function sync(){
      if(!recent.size&&!active.size)return;
      if(!inbox()||window.Notification?.permission!=='denied'){clear(true);return}
      if(!pending.size)return;
      const now=Date.now();
      const rows=Array.from(document.querySelectorAll(banner)).filter(row=>
        row.matches(':has(> button[type="button"] + button[aria-label])'));
      const toasts=Array.from(document.querySelectorAll(selector)).filter(t=>
        !used.has(t)&&!t.querySelector('button[data-button]'));
      const candidates=[];
      for(const [key,{ws,item,old}] of pending){
        if(!allowed(ws)||now<item.time||now-item.time>lifetime){cancel(key);continue}
        const matches=rows.filter(row=>{
          if(old.has(row))return false;
          const id=cardKey(row);
          if(typeof id!=='string'||!id.startsWith(key+'_'))return false;
          const stamp=id.slice(key.length+1);
          return /^\d{13}$/.test(stamp)&&Number(stamp)>=item.time&&Number(stamp)<=now;
        });
        if(matches.length>1){cancel(key);continue}
        if(!matches.length)continue;
        const lines=matches[0].querySelectorAll(':scope > button:first-child > div > p.truncate');
        if(lines.length!==2)continue;
        const app=text(lines[0].textContent,96);
        if(!app)continue;
        const preview=options.phonePreview==='1';
        const value=preview?lines[1].textContent:'';
        const eligible=toasts.filter(t=>!old.has(t)&&
          t.querySelector('[data-title]')?.textContent.trim()===app&&
          (!preview||value===(t.querySelector('[data-description]')?.textContent||'')));
        if(eligible.length)candidates.push({key,item,app,value,eligible,row:matches[0]});
      }
      // Identical same-app alerts can arrive in one DOM update. Accept only
      // complete groups, one fresh toast per keyed row. Never share a toast.
      const groups=new Map();
      for(const c of candidates){
        // App names cannot contain tabs. Keep previews local to this scan.
        const signature=c.app+'\t'+c.value;
        if(!groups.has(signature))groups.set(signature,[]);
        groups.get(signature).push(c);
      }
      for(const group of groups.values()){
        // Later posts exclude more preexisting elements. Match the most
        // constrained first, and wait for any still-rendering siblings.
        group.sort((a,b)=>a.eligible.length-b.eligible.length);
        const available=new Set(group.flatMap(c=>c.eligible));
        if(available.size!==group.length)continue;
        for(const c of group){
          const toast=c.eligible.find(t=>available.has(t));
          if(!toast)break;
          available.delete(toast);
        }
        if(available.size)continue;
        for(const c of group)c.matched=true;
        for(const c of group)for(const t of c.eligible)used.add(t);
      }
      for(const {key,item,app,value,matched,row} of candidates){
        if(!matched)continue;
        const short=text(value,240);
        const full=options.phonePreview==='1'?multiline(details(row,key,app,value,pending.get(key)?.posted)):'';
        cancel(key);
        // Assign serials at emission: decryption can finish out of order.
        item.id=String(++serial);
        // Keep the original history preview separate from popup-only text.
        emit('phone:post:'+options.phoneGeneration+':'+item.id+':'+item.time+':'+app+'\t'+short+
          (full&&full!==short?'\t'+full:'')+'\n');
      }
    }
    addEventListener('pagehide',()=>clear(true));
    addEventListener('popstate',()=>clear(true));
    return {event,sync,clear,acknowledge};
  })();
  // Encrypted toasts omit the attachment count. Observe the same incoming
  // event as the Zeph inbox. This creates no new socket.
  const received = new Set();
  const expectedToasts = [];
  if (window.WebSocket) {
    window.WebSocket = class extends window.WebSocket {
      constructor(...args) {
        super(...args);
        const zephSocket=this.url?.startsWith('wss://ws.zeph.to/');
        if(zephSocket)roster.connect(this);
        this.addEventListener('message', event => {
          if ((event.origin !== 'wss://ws.zeph.to' && !(zephSocket&&event.origin==='')) || typeof event.data !== 'string'
              || !/push\.new|device\.(?:online|offline)|pong|ephemeral/.test(event.data)) return;
          try {
            const {type, data} = JSON.parse(event.data);
            historyIdentity();
            if(type==='ephemeral'){phone.event(this,data);return}
            if(type!=='push.new'){roster.event(this,type,data);return}
            if (data?.type !== 'file' || !data.pushId ||
                !data.senderDeviceId || data.senderDeviceId === localStorage.getItem('zeph_device_id')) return;
            if (data.isEncrypted || !data.title) {
              if (expectedToasts.length >= 64) expectedToasts.shift();
              expectedToasts.push(Date.now()+5000);
            }
            if (received.has(data.pushId)) return;
            received.add(data.pushId);
            receive(data);
            followFile(data);
            if (received.size > 256) received.delete(received.values().next().value);
            const count = Array.isArray(data.files) ? data.files.length : 0;
            emit('files:'+(count >= 1 && count <= 5 ? count : 1));
          } catch { /* The normal Zeph notification remains the fallback. */ }
        });
      }
    };
  }
  const seen = new WeakSet();
  const selector = '[data-sonner-toaster] [data-sonner-toast]';
  const observer = new MutationObserver(() => {
    status();activity();queueImages();
    phone.sync();
    for (const item of document.querySelectorAll(selector)) {
      if (seen.has(item)) continue;
      const title = item.querySelector('[data-title]')?.textContent;
      if (!title || item.querySelector('button[data-button]')?.textContent !== 'Open') continue;
      seen.add(item);
      if (title === 'New File received') {
        while (expectedToasts.length && expectedToasts[0]<Date.now()) expectedToasts.shift();
        if (expectedToasts.length) { expectedToasts.shift(); continue; }
      }
      if (/^New (File|Text|Link|Clipboard|Push|Hook|Webhook|Agent) received$/.test(title))
        emit(title === 'New File received' ? 'file' : 'push');
    }
  });
  observer.observe(document, {childList:true, subtree:true, characterData:true, attributes:true, attributeFilter:['disabled','aria-disabled','aria-current']});
  let last,occupied=false;
  function status() {
    historyIdentity();
    roster.sync();streamActions();streamHistory.sync();
    const open=!!busy();
    if(open!==occupied){occupied=open;emit(open?'draft-open':'draft-closed');}
    let state = location.pathname === '/login' ? 'login' :
      !navigator.onLine ? 'offline' :
      inbox() ? (open ? 'occupied-ui' : 'ready') : 'page';
    if (confirmed) {
      const {sheet,names}=confirmed;
      if (state!=='occupied-ui'||sheet!==document.querySelector('[data-testid="compose-sheet"]')||!matches(sheet,names)) {
        confirmed=undefined;
      } else if (Array.from(sheet.querySelectorAll('button')).some(b=>
          b.textContent.trim()==='Send'&&!b.disabled&&b.getAttribute?.('aria-disabled')!=='true')) {
        state='attached:'+names.length;
      }
    }
    if (last !== state) { last = state; if(state==='login'){known=[];localName='';lastList='';} emit(state); }
  }
  addEventListener('online', status);
  addEventListener('offline', status);
  addEventListener('DOMContentLoaded', status, {once:true});
})();
