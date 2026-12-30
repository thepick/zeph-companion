// Typed boundary to the Microsoft COM SDK. App state and lifecycle live in Rust.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <commctrl.h>
#include <shellapi.h>
#include <shlobj.h>
#include <wrl.h>
#include <string>
#include "WebView2.h"
using namespace Microsoft::WRL;
using std::wstring;
using H=HRESULT;
#define API extern "C"
constexpr wchar_t home[]=L"https://app.zeph.to/";
static ComPtr<ICoreWebView2Controller> controller;
static ComPtr<ICoreWebView2> web;

static HWND mainwin;
static void event(int n,H error=S_OK){if(mainwin)PostMessageW(mainwin,WM_APP+1,n,error);}
static bool trusted(const wchar_t* s){return s&&!wcsncmp(s,home,_countof(home)-1);}
#include "prefs.inc"
#include "panel.inc"
#include "downloads.inc"
#include "permission.inc"
#include "mirror.inc"
#include "notification-history.inc"
#include "history-panel.inc"
API BOOL update_idle(BOOL requested){
 return (requested || (!IsWindowVisible(prefs::wnd)&&!journal::panel::visible())) && (!prefs::wnd || IsWindowEnabled(prefs::wnd)) &&
        IsWindowEnabled(mainwin) && prefs::messages.empty() && prefs::saving.empty() && !download_request::pending;
}
static void link(const wchar_t* s,BOOL user){
 if(user&&s&&!wcsncmp(s,L"https://",8)&&!wcspbrk(s,L"\"\\\r\n\t "))
  ShellExecuteW(mainwin,L"open",s,nullptr,nullptr,SW_SHOWNORMAL);
}
API void size_view(){
 if(!controller)return;
 RECT r{};GetClientRect(mainwin,&r);
 if(r.right&&r.bottom)controller->put_Bounds(r);
 controller->NotifyParentWindowPositionChanged();
}
API void focus_view(){if(controller&&IsWindowVisible(mainwin))controller->MoveFocus(COREWEBVIEW2_MOVE_FOCUS_REASON_PROGRAMMATIC);}
API void close_view(){
 journal::suspend();
 mirror::stop();
 download_request::cancel();
 if(prefs::wnd)DestroyWindow(prefs::wnd);
 prefs::environment.Reset();
 mainwin=nullptr;if(controller)controller->Close();
 web.Reset();controller.Reset();
}
API BOOL show_downloads(){
 ComPtr<ICoreWebView2_9> view;
 return web&&SUCCEEDED(web.As(&view))&&SUCCEEDED(view->OpenDefaultDownloadDialog());
}
API void navigate(){if(web)web->Navigate(home);}
#include "chunks.inc"
static BOOL post_to_site(const wstring& message){
 if(!web)return FALSE;
 LPWSTR source=nullptr;web->get_Source(&source);
 bool ok=trusted(source);CoTaskMemFree(source);
 if(!ok)return FALSE;
 return SUCCEEDED(web->PostWebMessageAsString(message.c_str()));
}
API BOOL draft_text(LPCWSTR value){return value&&*value&&post_to_site(wstring(L"draft:")+value);}
API void open_inbox(){post_to_site(L"open-inbox");}
#ifdef QA
// Isolated Trial profile only. Load a synthetic inbox without contacting Zeph.
static bool phone_fixture(){
 return std::filesystem::is_regular_file(std::filesystem::path(prefs::installRoot)/L"fixture"/L"mirror.html");
}
static H start_phone_fixture(){
 ComPtr<ICoreWebView2_3> mapping;
 ComPtr<ICoreWebView2_13> view;ComPtr<ICoreWebView2Profile> base;ComPtr<ICoreWebView2Profile4> profile;
 auto folder=std::filesystem::path(prefs::installRoot)/L"fixture";
 if(FAILED(web.As(&mapping))||FAILED(mapping->SetVirtualHostNameToFolderMapping(L"app.zeph.to",
    folder.c_str(),COREWEBVIEW2_HOST_RESOURCE_ACCESS_KIND_DENY))||
    FAILED(web.As(&view))||FAILED(view->get_Profile(&base))||FAILED(base.As(&profile)))return E_FAIL;
 return profile->SetPermissionState(COREWEBVIEW2_PERMISSION_KIND_NOTIFICATIONS,home,COREWEBVIEW2_PERMISSION_STATE_DENY,
  Callback<ICoreWebView2SetPermissionStateCompletedHandler>([](H result)->H{
   if(FAILED(result))event(7,result);
   else if(web)web->Navigate(L"https://app.zeph.to/mirror.html");
   return S_OK;
  }).Get());
}
API void stack_test_area(int height);
API void test_panel(int id){
 if(id>=100&&id<=129&&web&&phone_fixture()){
  if(id==120)journal::clockOffset+=3600000;
  else if(id==121)journal::clockOffset+=86400000;
  else if(id==122)journal::tick();
  else if(id==123)prefs::set(L"history",L"0");
  else if(id==124)prefs::set(L"historyNames",L"0");
  else if(id==125)prefs::set(L"historyMessages",L"0");
  else if(id==126)prefs::set(L"historyRemember",L"0");
  else if(id==127)prefs::set(L"history",L"1");
  else if(id==128)prefs::set(L"alerts",L"0");
  else web->ExecuteScript((L"window.historyTest("+std::to_wstring(id)+L")").c_str(),nullptr);
  return;
 }
 if(id==93||id==94||id==99)stack_test_area(id==99?100:id==93?285:0);
 if(id>=95&&id<=98)prefs::set(L"corner",std::to_wstring(id-95));
 if(id>=90&&id<=92&&prefs::ready&&prefs::ui){
  // Drive the embedded settings controls, including their real save path.
  const wchar_t* command=id==90?LR"JS((()=>{
   document.querySelectorAll('nav button')[1].click();
   document.getElementById('timingTab').click();
   for(const [key,value] of [['phoneSeconds','2'],['seconds','4']]){
    const select=document.getElementById(key);
    select.value='custom';select.dispatchEvent(new Event('change'));
    const input=document.getElementById(key+'Value');
    input.value=value;input.closest('.durationEdit').querySelector('button').click();
   }
  })())JS":id==91?L"document.getElementById('testPhone').click()":L"document.getElementById('test').click()";
  prefs::ui->ExecuteScript(command,nullptr);
 }
 if(id>=85&&id<=89&&web&&phone_fixture()){
  if(id==87)prefs::set(L"phonePreview",prefs::on(L"phonePreview")?L"0":L"1");
  else if(id==88)prefs::set(L"phone",prefs::on(L"phone")?L"0":L"1");
  else web->ExecuteScript((L"window.firePhone("+std::to_wstring(id)+L")").c_str(),nullptr);
 }
 if(id==84)prefs::action(L"action:reset");
 if(id==83)prefs::set(L"auto",prefs::on(L"auto")?L"0":L"1");
 if(id==82&&web&&prefs::safeFolder(prefs::opt[L"folder"])){
  web->ExecuteScript(
  LR"JS((()=>{const link=document.createElement('a');link.download='zeph-fixture.zip';link.href=URL.createObjectURL(new Blob([Uint8Array.from(atob("UEsDBBQAAAAAAAWjm12yoK34DgAAAA4AAAAIAAAAdGVzdC50eHRsb2NhbCBaSVAgdGVzdFBLAQIUABQAAAAAAAWjm12yoK34DgAAAA4AAAAIAAAAAAAAAAAAAACAAQAAAAB0ZXN0LnR4dFBLBQYAAAAAAQABADYAAAA0AAAAAAA="),c=>c.charCodeAt(0))],{type:'application/zip'}));link.click();setTimeout(()=>URL.revokeObjectURL(link.href),60000);})())JS",nullptr);}
 if(id==79)prefs::notice(L"Zeph Companion",L"1 new file in Zeph",true);
 if(id==80)prefs::notice(L"Download complete",L"School-trip-photos_very-long-filename-without-spaces_for-the-December-class_2026-12-27_02.code-workspace",true,true);
 if(id==81)prefs::notice(L"Download skipped",L"Check the download folder or enable Rename duplicates.",true);
 if(id==78&&prefs::ready&&prefs::ui)prefs::ui->ExecuteScript(
  LR"JS((()=>{document.querySelectorAll('nav button')[2].click();document.getElementById('feedImages').click();})())JS",nullptr);
 if(id==77)prefs::set(L"theme",prefs::dark()?L"1":L"2");
 if(id==74&&prefs::ready&&prefs::ui)prefs::ui->ExecuteScript(
  LR"JS((()=>{document.querySelector('nav button').click();document.getElementById('front').click();document.getElementById('menu').click();})())JS",nullptr);
 if(id==75&&web&&prefs::safeFolder(prefs::opt[L"folder"]))web->ExecuteScript(
  LR"JS((()=>{const link=document.createElement('a');link.download='zeph-fixture.txt';link.href=URL.createObjectURL(new Blob(['test data'],{type:'text/plain'}));document.body.appendChild(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(link.href),120000);})())JS",nullptr);
 if(id==76&&prefs::ready&&prefs::ui)prefs::ui->ExecuteScript(
  LR"JS((()=>{document.querySelectorAll('nav button')[2].click();document.getElementById('rename').click()})())JS",nullptr);
}
API void simulated_inbox(){
 if(web)web->ExecuteScript(LR"JS((()=>{
   const old=document.querySelector('[data-testid="compose-sheet"]');
   if(old){old.remove();return;}
   history.replaceState(null,'','/');let b=document.createElement('button');b.dataset.shortcut='new';b.hidden=true;document.body.append(b);
   b.addEventListener('click',()=>{
     const sheet=document.createElement('div');sheet.dataset.testid='compose-sheet';
     sheet.innerHTML='<textarea aria-describedby="compose-kind"></textarea><button>Send</button>';
     const field=sheet.firstElementChild;
     field.addEventListener('input',()=>window.chrome.webview.postMessage(
       field.value==='Zeph sample <b>literal</b> & 100%\nไทย ☃'?'fixture-text':
       field.value==='Zeph sample <b>literal</b> & 100% ไทย ☃'?'fixture-chrome':
       field.value==='https://example.org/zeph?q=1&b=two'?'fixture-link':
       field.value==='https://example.org/icon.png'?'fixture-image':'fixture-mismatch'));
     sheet.lastElementChild.onclick=()=>window.chrome.webview.postMessage('fixture-submit');
     document.body.append(sheet);
   });
   window.addEventListener('drop',async e=>{
     e.preventDefault();e.stopImmediatePropagation();
     window.chrome.webview.postMessage('qa:drop-'+e.dataTransfer.files.length);
     const files=[...e.dataTransfer.files],sheet=document.createElement('div');sheet.dataset.testid='compose-sheet';
     for(const f of files){
       try{if(await f.text()!=='sample '+f.name){window.chrome.webview.postMessage('qa:content mismatch '+f.name+' size '+f.size);return;}}
       catch(e){window.chrome.webview.postMessage('qa:'+e.name+' '+f.name+' size '+f.size);return;}
       const row=document.createElement('div');
       row.innerHTML='<svg></svg><div><p class="truncate"></p><p></p></div><button aria-label="Remove"></button>';
       row.querySelector('p').textContent=f.name;sheet.appendChild(row);
     }
     const more=document.createElement('div');more.setAttribute('role','button');
     more.setAttribute('aria-label','Drag & drop or click to select');
     more.innerHTML='<div><p>Drag &amp; drop or click to select</p><p>Limit</p></div>';
     sheet.appendChild(more);
     const send=document.createElement('button');send.textContent='Send';sheet.appendChild(send);
     document.body.appendChild(sheet);
     queueMicrotask(()=>{
     if(more.getAttribute('aria-label')!=='Add more files'||
        !getComputedStyle(sheet.querySelector('p + p'),'::after').content.includes('Attached')||
        !getComputedStyle(more.querySelector('p'),'::after').content.includes('Add more files')) {
       window.chrome.webview.postMessage('qa:missing attachment cues');return;
     }
     window.chrome.webview.postMessage('fixture-'+files.length);
     });
   },true);
 })())JS",nullptr);
}
API void simulate(){
 if(web)web->ExecuteScript(LR"JS((()=>{const el=document.createElement('div');el.setAttribute('data-sonner-toaster','');el.innerHTML='<div data-sonner-toast><div data-title>New File received</div><button data-button>Open</button></div>';document.body.append(el);setTimeout(()=>el.remove(),100)})())JS",nullptr);
}
#endif
static void fixture_message(LPCWSTR msg){
#ifdef QA
 if(!wcscmp(msg,L"fixture-text")||!wcscmp(msg,L"fixture-chrome")||!wcscmp(msg,L"fixture-link")||!wcscmp(msg,L"fixture-image")||!wcscmp(msg,L"fixture-submit")||!wcscmp(msg,L"fixture-mismatch"))
  std::wofstream(std::filesystem::path(prefs::installRoot).parent_path()/L"qa-contents.log",std::ios::app)<<msg<<std::endl;
 if(!wcscmp(msg,L"fixture-5"))event(71);
 if(!wcsncmp(msg,L"qa:",3))SetWindowTextW(mainwin,msg);
#endif
}
static H setup_view(ICoreWebView2Controller* c,const wstring& script){
 controller=c;
 H hr=c->get_CoreWebView2(&web);if(FAILED(hr))return hr;
 ComPtr<ICoreWebView2Settings> settings;
 if(FAILED(hr=web->get_Settings(&settings)))return hr;
 settings->put_AreHostObjectsAllowed(FALSE);
 settings->put_IsStatusBarEnabled(FALSE);
 settings->put_IsWebMessageEnabled(TRUE);
 settings->put_AreDevToolsEnabled(FALSE);
 prefs::downloads();
 download_request::install();
 mirror::start();
 EventRegistrationToken t{};
 if(FAILED(hr=web->add_NavigationStarting(Callback<ICoreWebView2NavigationStartingEventHandler>(
  [](ICoreWebView2*,ICoreWebView2NavigationStartingEventArgs* a)->H{
   download_request::cancel();
   cancel_files();LPWSTR url=nullptr;BOOL user=FALSE;a->get_Uri(&url);a->get_IsUserInitiated(&user);
   if(!trusted(url)){a->put_Cancel(TRUE);link(url,user);}else{journal::suspend();mirror::reset();event(1);}
   CoTaskMemFree(url);return S_OK;
 }).Get(),&t)))return hr;
 if(FAILED(hr=web->add_NewWindowRequested(Callback<ICoreWebView2NewWindowRequestedEventHandler>(
  [](ICoreWebView2* v,ICoreWebView2NewWindowRequestedEventArgs* a)->H{
   LPWSTR url=nullptr,source=nullptr;BOOL user=FALSE;a->get_Uri(&url);a->get_IsUserInitiated(&user);v->get_Source(&source);
   // Keep Zeph's provider popup in the same browser session with its opener.
   // The popup gets no native message handler or page script from this app.
   const wstring target=url?url:L"";
   bool auth=trusted(source)&&user&&(target.find(L"https://accounts.google.com/")==0||
        target.find(L"https://appleid.apple.com/")==0||target.find(L"https://account.apple.com/")==0||
        target==L"about:blank"||target.empty());
   CoTaskMemFree(source);
   if(!auth){
    a->put_Handled(TRUE);
    if(user&&trusted(url))v->Navigate(url);else link(url,user);
   }
   CoTaskMemFree(url);return S_OK;
 }).Get(),&t)))return hr;
 if(FAILED(hr=web->add_WebMessageReceived(Callback<ICoreWebView2WebMessageReceivedEventHandler>(
  [](ICoreWebView2* v,ICoreWebView2WebMessageReceivedEventArgs* a)->H{
   LPWSTR url=nullptr,msg=nullptr,current=nullptr;
   a->get_Source(&url);v->get_Source(&current);
   if(trusted(url)&&trusted(current)&&SUCCEEDED(a->TryGetWebMessageAsString(&msg))&&msg){
    if(!wcsncmp(msg,L"phone:",6)){
     // The COM string accessor stops at an embedded NUL.
     LPWSTR json=nullptr;
     if(SUCCEEDED(a->get_WebMessageAsJson(&json))&&json&&!wcsstr(json,L"\\u0000"))mirror::receive(msg,current);
     CoTaskMemFree(json);
    }
    else if(!wcsncmp(msg,L"history-revoke:",15)){
     if(prefs::on(L"history")&&msg+15==std::to_wstring(journal::generation())){
      journal::reset();mirror::reset();prefs::sync();
     }
    }
    else if(!wcsncmp(msg,L"history-context:",16)){
     if(mirror::inbox(current)&&mirror::inbox(url)&&wcsnlen(msg,1051)<=1050)journal::context(msg);
    }
    else if(!wcscmp(msg,L"file")){journal::incoming(1);event(3,1);}
    else if(!wcsncmp(msg,L"files:",6)&&msg[6]>=L'1'&&msg[6]<=L'5'&&!msg[7]){journal::incoming(msg[6]-L'0');event(3,msg[6]-L'0');}
    else if(!wcscmp(msg,L"push")){journal::incoming(0);event(4);}
    else if(!wcscmp(msg,L"ready")){prefs::sync();event(2);}
    else if(!wcscmp(msg,L"offline")){mirror::reset();event(5);}
    else if(!wcscmp(msg,L"login")){journal::reset();mirror::reset();event(8);}
    else if(!wcscmp(msg,L"page"))event(9);
    else if(!wcscmp(msg,L"occupied-ui"))event(10);
    else if(!wcscmp(msg,L"text-staged"))event(18);
    else if(!wcscmp(msg,L"text-blocked"))event(19);
    else if(!wcscmp(msg,L"draft-open"))event(17,1);
    else if(!wcscmp(msg,L"draft-closed"))event(17,0);
    else if(!wcsncmp(msg,L"attached:",9)&&msg[9]>=L'1'&&msg[9]<=L'5'&&!msg[10])event(15,msg[9]-L'0');
    else if(!prefs::site(msg)){attachment_message(msg);fixture_message(msg);}
   }
   CoTaskMemFree(current);CoTaskMemFree(url);CoTaskMemFree(msg);return S_OK;
 }).Get(),&t)))return hr;
 if(FAILED(hr=web->add_NavigationCompleted(Callback<ICoreWebView2NavigationCompletedEventHandler>(
  [](ICoreWebView2*,ICoreWebView2NavigationCompletedEventArgs* a)->H{
   BOOL ok=FALSE;a->get_IsSuccess(&ok);COREWEBVIEW2_WEB_ERROR_STATUS s{};a->get_WebErrorStatus(&s);
   // A failed or canceled navigation can leave the previous inbox alive.
   if(!ok&&download_request::active())prefs::sync();
   if(!ok&&s!=COREWEBVIEW2_WEB_ERROR_STATUS_OPERATION_CANCELED)event(6,(H)s);
   if(ok)focus_view();return S_OK;
 }).Get(),&t)))return hr;
 web->add_ProcessFailed(Callback<ICoreWebView2ProcessFailedEventHandler>(
  [](ICoreWebView2*,ICoreWebView2ProcessFailedEventArgs* a)->H{
   COREWEBVIEW2_PROCESS_FAILED_KIND k{};a->get_ProcessFailedKind(&k);
   journal::suspend();mirror::reset();
   if(k==COREWEBVIEW2_PROCESS_FAILED_KIND_BROWSER_PROCESS_EXITED)event(7,E_FAIL);
   else if(k==COREWEBVIEW2_PROCESS_FAILED_KIND_RENDER_PROCESS_EXITED)event(6);
   else if(download_request::active())prefs::sync();
   return S_OK;
 }).Get(),&t);
 size_view();controller->put_IsVisible(TRUE);
 LPCWSTR injected=script.c_str();
#ifdef QA
 wstring testScript;
 if(phone_fixture()){
  testScript=L"window.WebSocket=class extends EventTarget{constructor(){super();this.url='wss://ws.zeph.to/'}};"+script;
  injected=testScript.c_str();
 }
#endif
 return web->AddScriptToExecuteOnDocumentCreated(injected,
  Callback<ICoreWebView2AddScriptToExecuteOnDocumentCreatedCompletedHandler>(
    [](H result,LPCWSTR)->H{
#ifdef QA
     if(SUCCEEDED(result)&&phone_fixture()){
      result=start_phone_fixture();
      if(SUCCEEDED(result))return S_OK;
     }
#endif
     if(FAILED(result))event(7,result);else navigate();return S_OK;
    }).Get());
}
API H init_view(HWND w,LPCWSTR dll,LPCWSTR data,LPCWSTR js){
 mainwin=w;
 auto loader=LoadLibraryExW(dll,nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32);
 if(!loader)return HRESULT_FROM_WIN32(GetLastError());
 auto create=reinterpret_cast<decltype(&CreateCoreWebView2EnvironmentWithOptions)>(GetProcAddress(loader,"CreateCoreWebView2EnvironmentWithOptions"));
 if(!create)return E_NOINTERFACE;
 wstring script(js);
 return create(nullptr,data,nullptr,Callback<ICoreWebView2CreateCoreWebView2EnvironmentCompletedHandler>(
  [script](H r,ICoreWebView2Environment* env)->H{
   if(!mainwin)return S_OK;
   if(FAILED(r)||!env){event(7,r);return S_OK;}

   prefs::environment=env;
   env->QueryInterface(IID_PPV_ARGS(&bufferEnv));
   H hr=env->CreateCoreWebView2Controller(mainwin,Callback<ICoreWebView2CreateCoreWebView2ControllerCompletedHandler>(
    [script](H r,ICoreWebView2Controller* c)->H{
     if(!mainwin)return S_OK;
     if(FAILED(r)||!c){event(7,r);return S_OK;}
     H h=setup_view(c,script);if(FAILED(h))event(7,h);return S_OK;
    }).Get());
   if(FAILED(hr))event(7,hr);return S_OK;
  }).Get());
}

