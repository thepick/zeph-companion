// A separate top-level window leaves the inbox, drafts and file badge alone.
namespace journal::panel {
HWND window{};
ComPtr<ICoreWebView2Controller> controller;
ComPtr<ICoreWebView2> view;
wstring html;
bool opening=false,ready=false;
unsigned instance=0;
std::vector<wstring> messages;
bool visible(){return window&&IsWindowVisible(window);}
void close(){if(window)DestroyWindow(window);}
void update(){
 if(!ready||!view||!window)return;
 if(!unlocked()){close();return;}
 style_frame(window);
 trim();
 wstring data=L"{\"history\":true,\"enabled\":";
 data+=on(L"history")?L"true":L"false";
 data+=L",\"dark\":";data+=prefs::dark()?L"true":L"false";
 const auto state=status();
 data+=L",\"attention\":";data+=state.attention?L"true":L"false";
 data+=L",\"status\":"+prefs::quote(state.text)+L",\"entries\":[";
 for(auto i=entries.rbegin();i!=entries.rend();++i){
  if(i!=entries.rbegin())data+=L",";
  auto body=i->body;
  if(!i->detail.empty()&&detailAllowed(i->kind))
   body=i->kind==L"phone"?i->detail:body+L" · "+i->detail;
  data+=L"{\"id\":\""+std::to_wstring(i->id)+L"\",\"at\":"+std::to_wstring(i->at)+
        L",\"kind\":"+prefs::quote(i->kind)+L",\"title\":"+prefs::quote(i->title)+
        L",\"body\":"+prefs::quote(body)+L",\"fresh\":"+(i->fresh?L"true}":L"false}");
 }
 data+=L"]}";
 view->PostWebMessageAsJson(data.c_str());
}
void resize(){
 if(!window||!controller)return;
 RECT r{};GetClientRect(window,&r);
 if(r.right&&r.bottom)controller->put_Bounds(r);
 controller->NotifyParentWindowPositionChanged();
}
LRESULT CALLBACK proc(HWND h,UINT m,WPARAM a,LPARAM b){
 switch(m){
 case WM_SIZE:case WM_MOVE:resize();return 0;
 case WM_SETFOCUS:if(controller)controller->MoveFocus(COREWEBVIEW2_MOVE_FOCUS_REASON_PROGRAMMATIC);return 0;
 case WM_GETMINMAXINFO:{
  MONITORINFO info{sizeof(info)};
  GetMonitorInfoW(MonitorFromWindow(h,MONITOR_DEFAULTTONEAREST),&info);
  auto r=info.rcWork;int dpi=GetDpiForWindow(h);
  ((MINMAXINFO*)b)->ptMinTrackSize={min(r.right-r.left,MulDiv(400,dpi,96)),min(r.bottom-r.top,MulDiv(380,dpi,96))};
  return 0;
 }
 case WM_SETTINGCHANGE:update();return 0;
 case WM_APP+60:
  if(!messages.empty()&&unlocked()){
   auto cmd=messages.front();messages.erase(messages.begin());
   if(cmd==L"ready"){ready=true;update();}
   else if(cmd==L"settings"){prefs::showHistorySettings=true;prefs::open();}
   else if(cmd==L"close")close();
   else if(ready)command(cmd);
  }
  return 0;
 case WM_APP+61:
  close();MessageBoxW(mainwin,L"Could not open notification history. Try again.",L"Zeph Companion",MB_OK|MB_ICONERROR);return 0;
 case WM_DESTROY:
  ++instance;window=nullptr;ready=opening=false;messages.clear();
  if(controller)controller->Close();controller.Reset();view.Reset();
  return 0;
 }
 return DefWindowProcW(h,m,a,b);
}
void show(){
 if(!prefs::environment||!unlocked()){
  MessageBoxW(mainwin,L"Notification history needs an unlocked Windows session and a running inbox.",L"Zeph Companion",MB_OK);return;
 }
 if(window){ShowWindow(window,IsIconic(window)?SW_RESTORE:SW_SHOW);SetForegroundWindow(window);update();return;}
 WNDCLASSW wc{};wc.hInstance=GetModuleHandleW(nullptr);wc.lpfnWndProc=proc;
 wc.hIcon=LoadIconW(wc.hInstance,MAKEINTRESOURCEW(101));wc.hCursor=LoadCursorW(nullptr,IDC_ARROW);
 wc.hbrBackground=(HBRUSH)(COLOR_WINDOW+1);wc.lpszClassName=L"ZephCompanion.History";
 RegisterClassW(&wc);
 MONITORINFO mi{sizeof(mi)};POINT p{};GetCursorPos(&p);GetMonitorInfoW(MonitorFromPoint(p,MONITOR_DEFAULTTONEAREST),&mi);
 auto r=mi.rcWork;auto size=MulDiv(720,GetDpiForSystem(),96);
 int width=min(r.right-r.left,size),height=min(r.bottom-r.top,size);
 window=CreateWindowExW(0,wc.lpszClassName,L"Notification history — Zeph Companion",WS_OVERLAPPEDWINDOW|WS_CLIPCHILDREN,
  (r.left+r.right-width)/2,(r.top+r.bottom-height)/2,width,height,nullptr,nullptr,wc.hInstance,nullptr);
 if(!window)return;
 style_frame(window);ShowWindow(window,SW_SHOW);SetForegroundWindow(window);
 auto token=++instance;
 if(FAILED(prefs::environment->CreateCoreWebView2Controller(window,Callback<ICoreWebView2CreateCoreWebView2ControllerCompletedHandler>(
  [token](H hr,ICoreWebView2Controller* c)->H{
   if(token!=instance||!window){if(c)c->Close();return S_OK;}
   controller=c;
   if(FAILED(hr)||!c||FAILED(c->get_CoreWebView2(&view))||
      FAILED(localDocument(view.Get(),html,opening,[](ICoreWebView2* source,LPCWSTR value){
       if(window&&source==view.Get()&&messages.size()<64){
        messages.emplace_back(value);PostMessageW(window,WM_APP+60,0,0);
       }
      })))PostMessageW(window,WM_APP+61,0,0);
   else{resize();c->put_IsVisible(TRUE);}
   return S_OK;
  }).Get())))PostMessageW(window,WM_APP+61,0,0);
}
}
namespace journal {void open(){panel::show();}}
API void open_history(){journal::open();}
API void history_page(LPCWSTR page){
 journal::panel::html=page;
 if(journal::store::pending()||!prefs::on(L"history")||!prefs::on(L"historyRemember"))journal::purge();
 else journal::store::removeFile(journal::store::temp);
}
