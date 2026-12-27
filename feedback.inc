// Setup feedback runs on its own UI thread while the installer waits for
// file locks and Explorer. The status window never activates the keyboard.
#include <atomic>
namespace {
std::atomic<int> phase{0};
struct SetupNotice : PopupStyle {
 int kind,stage=-2;
 LPCWSTR version;
 ULONGLONG started=0,finished=0;
 BOOL animate=TRUE;
 std::wstring title,detail;
 void update(HWND h){
  auto now=GetTickCount64();
  int next=phase.load();
  if(next<0||(finished&&now-finished>=5000)){DestroyWindow(h);return;}
  if((next==4||next==5)&&now-started<850)next=3;
  if(next!=stage){
   stage=next;
   LPCWSTR action[]={L"Installing Zeph Companion",L"Updating Zeph Companion",L"Reinstalling Zeph Companion"};
   LPCWSTR complete[]={L"Zeph Companion installed",L"Zeph Companion updated",L"Zeph Companion reinstalled"};
   LPCWSTR steps[]={L"Checking your installation…",L"Closing the running app…",L"Installing files and shortcuts…",L"Starting Zeph Companion…"};
   if(stage==6){
    title=action[kind];detail=L"Setting up the Windows right-click menu…";
   }else if(stage>=4){
    finished=now;
    title=complete[kind];
    detail=std::wstring(L"Version ")+version+(stage==5?L"   ·   Running in the system tray":L"");
   }else{title=action[kind];detail=steps[stage];}
   auto name=title+L" — "+detail;
   if(finished&&stage==5)detail=std::wstring(version)+L"   ·   In system tray";
   else if(stage==6)detail=L"Setting up the right-click menu…";
   SetWindowTextW(h,name.c_str());
   NotifyWinEvent(EVENT_OBJECT_NAMECHANGE,h,OBJID_WINDOW,CHILDID_SELF);
   if(finished)NotifyWinEvent(EVENT_SYSTEM_ALERT,h,OBJID_WINDOW,CHILDID_SELF);
   InvalidateRect(h,nullptr,FALSE);
  }else if(animate&&!finished)InvalidateRect(h,nullptr,FALSE);
 }
 void paint(HWND h,HDC dest){
  RECT r{};GetClientRect(h,&r);
  HDC dc=CreateCompatibleDC(dest);
  auto bitmap=CreateCompatibleBitmap(dest,r.right,r.bottom);auto old=SelectObject(dc,bitmap);
  auto fill=[&](int l,int t,int x,int y,int radius,COLORREF color){
   auto brush=CreateSolidBrush(color);auto prev=SelectObject(dc,brush);
   auto pen=SelectObject(dc,GetStockObject(NULL_PEN));
   RoundRect(dc,l,t,x,y,radius,radius);SelectObject(dc,pen);SelectObject(dc,prev);DeleteObject(brush);
  };
  paintBase(dc,r,px(pad),px(logoTop),px(logoSize));
  int left=px(textLeft),right=r.right-px(pad);
  // The text baselines and icon stay fixed as progress becomes confirmation.
  const int y=px(logoTop);
  int top=r.bottom-px(11);
  if(finished){
   fill(px(pad),top,right,top+px(3),px(3),success);
   int x=px(38),cy=y+px(26);
   auto disk=[&](int d,COLORREF c){int radius=px(d);fill(x-radius,cy-radius,x+radius,cy+radius,2*radius, c);};
   disk(10,surface);disk(8,success);
   auto pen=CreatePen(PS_SOLID,px(2),check);auto prev=SelectObject(dc,pen);
   POINT pts[]={{x-px(4),cy},{x-px(1),cy+px(3)},{x+px(4),cy-px(3)}};
   Polyline(dc,pts,3);SelectObject(dc,prev);DeleteObject(pen);
  }else{
   int width=right-px(pad);
   fill(px(pad),top,right,top+px(3),px(3),rail);
   int segment=width/3;
   int travel=width-segment;
   int t=int((GetTickCount64()-started)%1800);
   int x=px(pad)+(animate?MulDiv(travel,900-abs(t-900),900):0);
   fill(x,top,x+segment,top+px(3),px(3),accent);
  }
  SetBkMode(dc,TRANSPARENT);
  auto line=[&](HFONT font,int offset,COLORREF color,const std::wstring& s){
   auto saved=SelectObject(dc,font);SetTextColor(dc,color);
   RECT box{left,y+px(offset),right,y+px(offset+20)};
   DrawTextW(dc,s.c_str(),-1,&box,DT_SINGLELINE|DT_VCENTER|DT_NOPREFIX|DT_END_ELLIPSIS);
   SelectObject(dc,saved);
  };
  line(titleFont,-6,ink,title);line(detailFont,14,secondary,detail);
  BitBlt(dest,0,0,r.right,r.bottom,dc,0,0,SRCCOPY);
  SelectObject(dc,old);DeleteObject(bitmap);DeleteDC(dc);
 }
};
LRESULT CALLBACK feedback_proc(HWND h,UINT m,WPARAM a,LPARAM b){
 auto p=reinterpret_cast<SetupNotice*>(GetWindowLongPtrW(h,GWLP_USERDATA));
 if(m==WM_NCCREATE)SetWindowLongPtrW(h,GWLP_USERDATA,(LONG_PTR)reinterpret_cast<CREATESTRUCTW*>(b)->lpCreateParams);
 if(p)switch(m){
  case WM_MOUSEACTIVATE:return MA_NOACTIVATE;
  case WM_CLOSE:case WM_LBUTTONUP:if(p->finished)DestroyWindow(h);return 0;
  case WM_TIMER:p->update(h);return 0;
  case WM_ERASEBKGND:return 1;
  case WM_PRINTCLIENT:p->paint(h,(HDC)a);return 0;
  case WM_PAINT:{PAINTSTRUCT ps{};auto dc=BeginPaint(h,&ps);p->paint(h,dc);EndPaint(h,&ps);return 0;}
  case WM_DESTROY:PostQuitMessage(0);return 0;
 }
 return DefWindowProcW(h,m,a,b);
}
}
API void feedback_stage(int n){phase.store(n);}
API void feedback_window(LPCWSTR cls,LPCWSTR version,int kind){
 SetupNotice ui{};ui.kind=kind;ui.version=version;
 ui.styles();
 SystemParametersInfoW(SPI_GETCLIENTAREAANIMATION,0,&ui.animate,0);
 WNDCLASSW wc{};wc.hInstance=GetModuleHandleW(nullptr);wc.lpfnWndProc=feedback_proc;
 wc.style=CS_DROPSHADOW;wc.lpszClassName=cls;wc.hCursor=LoadCursorW(nullptr,IDC_ARROW);
 if(!RegisterClassW(&wc))return;
 POINT pt{};GetCursorPos(&pt);
 MONITORINFO mi{sizeof(mi)};
 if(!GetMonitorInfoW(MonitorFromPoint(pt,MONITOR_DEFAULTTOPRIMARY),&mi))return;
 auto r=mi.rcWork;int pad=ui.px(ui.margin);
 int width=min(ui.px(ui.widthDip),r.right-r.left-2*pad),height=ui.px(70);
 HWND h=CreateWindowExW(WS_EX_NOACTIVATE|WS_EX_TOPMOST|WS_EX_TOOLWINDOW,cls,L"",WS_POPUP,
    r.right-width-pad,r.bottom-height-pad,width,height,nullptr,nullptr,wc.hInstance,&ui);
 if(!h)return;
 ui.clip(h,width,height);
 ui.started=GetTickCount64();ui.update(h);
 if(!IsWindow(h))return;
 if(!SetTimer(h,1,ui.animate?33:100,nullptr)){DestroyWindow(h);return;}
 ShowWindow(h,SW_SHOWNOACTIVATE);UpdateWindow(h);
 NotifyWinEvent(EVENT_SYSTEM_ALERT,h,OBJID_WINDOW,CHILDID_SELF);
 MSG msg{};while(GetMessageW(&msg,nullptr,0,0)>0){TranslateMessage(&msg);DispatchMessageW(&msg);}
}
