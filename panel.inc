// Local documents have no browser commands, external navigation, or popups.
// Only the controller which owns this window may enqueue actions for it.
static H localDocument(ICoreWebView2* ui,const wstring& html,bool& opening,
                        void (*receive)(ICoreWebView2*,LPCWSTR)){
 H hr;
 ComPtr<ICoreWebView2Settings> settings;
 if(FAILED(hr=ui->get_Settings(&settings)))return hr;
 settings->put_AreHostObjectsAllowed(FALSE);settings->put_AreDevToolsEnabled(FALSE);
 settings->put_AreDefaultContextMenusEnabled(FALSE);settings->put_IsStatusBarEnabled(FALSE);
 settings->put_IsWebMessageEnabled(TRUE);
 EventRegistrationToken t{};
 if(FAILED(hr=ui->add_NavigationStarting(Callback<ICoreWebView2NavigationStartingEventHandler>(
 [&opening](ICoreWebView2*,ICoreWebView2NavigationStartingEventArgs* a)->H{
  LPWSTR uri=nullptr;a->get_Uri(&uri);
  // NavigateToString starts a data navigation with an about:blank document origin.
  bool allow=opening&&uri&&(!wcscmp(uri,L"about:blank")||!wcsncmp(uri,L"data:text/html",14));
  opening=false;CoTaskMemFree(uri);
  if(!allow)a->put_Cancel(TRUE);return S_OK;
 }).Get(),&t)))return hr;
 if(FAILED(hr=ui->add_NewWindowRequested(Callback<ICoreWebView2NewWindowRequestedEventHandler>(
 [](ICoreWebView2*,ICoreWebView2NewWindowRequestedEventArgs* a)->H{a->put_Handled(TRUE);return S_OK;}
 ).Get(),&t)))return hr;
 if(FAILED(hr=ui->add_WebMessageReceived(Callback<ICoreWebView2WebMessageReceivedEventHandler>(
 [receive](ICoreWebView2* view,ICoreWebView2WebMessageReceivedEventArgs* a)->H{
  LPWSTR src=nullptr,s=nullptr;
  if(SUCCEEDED(a->get_Source(&src))&&src&&!wcscmp(src,L"about:blank")&&
     SUCCEEDED(a->TryGetWebMessageAsString(&s))&&s&&wcslen(s)<512)receive(view,s);
  CoTaskMemFree(src);CoTaskMemFree(s);return S_OK;
 }).Get(),&t)))return hr;
 opening=true;
 return ui->NavigateToString(html.c_str());
}
namespace prefs {
std::vector<wstring> messages;
void resize(){
 if(!panel||!wnd)return;
 RECT r{};GetClientRect(wnd,&r);
 if(r.right&&r.bottom)panel->put_Bounds(r);
 panel->NotifyParentWindowPositionChanged();
}
void failed(HWND h);
LRESULT CALLBACK panelProc(HWND h,UINT m,WPARAM a,LPARAM b){
 switch(m){
 case WM_CLOSE:ShowWindow(h,SW_HIDE);return 0;
 case WM_APP+61:failed(h);return 0;
 case WM_SIZE:case WM_MOVE:resize();return 0;
 case WM_SHOWWINDOW:if(panel)panel->put_IsVisible((BOOL)a);break;
 case WM_SETFOCUS:if(panel)panel->MoveFocus(COREWEBVIEW2_MOVE_FOCUS_REASON_PROGRAMMATIC);break;
 case WM_GETMINMAXINFO:{auto l=(MINMAXINFO*)b;int dpi=GetDpiForWindow(h);if(!dpi)dpi=GetDpiForSystem();
  MONITORINFO mi{sizeof(mi)};GetMonitorInfoW(MonitorFromWindow(h,MONITOR_DEFAULTTONEAREST),&mi);
  auto r=mi.rcWork;
  l->ptMinTrackSize={min(r.right-r.left,MulDiv(400,dpi,96)),min(r.bottom-r.top,MulDiv(380,dpi,96))};return 0;}
 case WM_SETTINGCHANGE:case WM_DISPLAYCHANGE:sync();snapshot();break;
 case WM_APP+60:
  if(!messages.empty()){wstring s=messages.front();messages.erase(messages.begin());action(s);}
  return 0;
 case WM_DESTROY:
  if(panel)panel->Close();panel.Reset();ui.Reset();wnd=nullptr;ready=opening=false;messages.clear();return 0;
 }
 return DefWindowProcW(h,m,a,b);
}
void failed(HWND h){
 MessageBoxW(h,L"Settings could not open. Close and reopen Zeph Companion.",L"Zeph Companion",MB_OK|MB_ICONERROR);
 if(h==wnd)DestroyWindow(h);
}
H startPanel(ICoreWebView2Controller* c){
 panel=c;resize();H hr=c->get_CoreWebView2(&ui);if(FAILED(hr))return hr;
 return localDocument(ui.Get(),html,opening,[](ICoreWebView2* view,LPCWSTR s){
  if(wnd&&view==ui.Get()&&messages.size()<64){
   messages.emplace_back(s);PostMessageW(wnd,WM_APP+60,0,0);
  }
 });
}
void open(){
 if(wnd){ShowWindow(wnd,IsIconic(wnd)?SW_RESTORE:SW_SHOW);SetForegroundWindow(wnd);snapshot();return;}
 if(!environment||!web){MessageBoxW(mainwin,L"Zeph is still starting. Try again shortly.",L"Zeph Companion",MB_OK);return;}
 WNDCLASSW wc{};wc.hInstance=GetModuleHandle(nullptr);wc.lpfnWndProc=panelProc;
 wc.hIcon=LoadIconW(wc.hInstance,MAKEINTRESOURCEW(101));wc.hCursor=LoadCursorW(nullptr,IDC_ARROW);
 wc.hbrBackground=(HBRUSH)(COLOR_WINDOW+1);wc.lpszClassName=L"ZephCompanion.Settings";
 RegisterClassW(&wc);
 MONITORINFO mi{sizeof(mi)};POINT p{};GetCursorPos(&p);GetMonitorInfoW(MonitorFromPoint(p,MONITOR_DEFAULTTONEAREST),&mi);
 RECT r=mi.rcWork;int dpi=GetDpiForSystem();
 int width=min(r.right-r.left,MulDiv(960,dpi,96)),height=min(r.bottom-r.top,MulDiv(775,dpi,96));
 wnd=CreateWindowExW(0,wc.lpszClassName,L"Zeph Companion Settings",WS_OVERLAPPEDWINDOW|WS_CLIPCHILDREN,
    (r.left+r.right-width)/2,(r.top+r.bottom-height)/2,width,height,nullptr,nullptr,wc.hInstance,nullptr);
 if(!wnd)return;
 style_frame(wnd);
 ShowWindow(wnd,SW_SHOW);SetForegroundWindow(wnd);
 auto h=wnd;
 if(FAILED(environment->CreateCoreWebView2Controller(h,Callback<ICoreWebView2CreateCoreWebView2ControllerCompletedHandler>(
 [h](H hr,ICoreWebView2Controller* c)->H{
  if(h!=wnd)return S_OK;
  if(FAILED(hr)||!c||FAILED(startPanel(c))){PostMessageW(h,WM_APP+61,0,0);return S_OK;}
  c->put_IsVisible(IsWindowVisible(h));return S_OK;
 }).Get())))failed(h);
}
}
API void open_settings(){prefs::open();}
API void open_addon_settings(){prefs::showAddon=true;prefs::open();}
