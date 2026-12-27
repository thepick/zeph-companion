// Modeless, so a hidden inbox keeps processing WebView2 events.
API void answer_download(int choice);
namespace permission_ui {
HWND prompt{};
constexpr int block=101,allow=102;
LRESULT CALLBACK proc(HWND h,UINT msg,WPARAM w,LPARAM l){
 auto style=reinterpret_cast<PopupStyle*>(GetWindowLongPtrW(h,GWLP_USERDATA));
 if(msg==WM_NCCREATE){
  style=new(std::nothrow) PopupStyle{};
  if(!style)return FALSE;
  style->styles();SetWindowLongPtrW(h,GWLP_USERDATA,(LONG_PTR)style);
 }
 if(!style)return DefWindowProcW(h,msg,w,l);
 auto px=[&](int v){return style->px(v);};
 switch(msg){
 case WM_CREATE:{
  for(int id:{block,allow,IDCANCEL}){
   bool x=id==IDCANCEL;
   HWND b=CreateWindowExW(0,L"BUTTON",x?L"Dismiss":id==allow?L"Allow":L"Block",
    WS_CHILD|WS_VISIBLE|WS_TABSTOP|BS_PUSHBUTTON,px(x?278:id==allow?177:50),px(x?7:49),px(x?24:119),px(x?24:28),
    h,(HMENU)(INT_PTR)id,GetModuleHandleW(nullptr),nullptr);
   if(!b)return -1;
   SendMessageW(b,WM_SETFONT,(WPARAM)style->detailFont,TRUE);
  }
  EnableWindow(GetDlgItem(h,allow),FALSE);
  if(!SetTimer(h,1,500,nullptr))return -1;
  return 0;
 }
 case WM_TIMER:KillTimer(h,1);EnableWindow(GetDlgItem(h,allow),TRUE);return 0;
 case WM_NOTIFY:{
  auto d=(NMCUSTOMDRAW*)l;
  if(d->hdr.code!=NM_CUSTOMDRAW||d->dwDrawStage!=CDDS_PREPAINT)break;
  auto dc=d->hdc;auto box=d->rc;
  style->colors();
  bool close=w==IDCANCEL,pressed=d->uItemState&CDIS_SELECTED;
  auto back=CreateSolidBrush(style->surface);FillRect(dc,&box,back);DeleteObject(back);
  if(!close||pressed){
   auto brush=CreateSolidBrush(pressed?style->edge:style->rail);
   auto pen=CreatePen(PS_SOLID,1,system_contrast()?style->ink:style->edge);
   auto b=SelectObject(dc,brush),p=SelectObject(dc,pen);
   RoundRect(dc,0,0,box.right,box.bottom,px(12),px(12));
   SelectObject(dc,b);SelectObject(dc,p);DeleteObject(brush);DeleteObject(pen);
  }
  SetBkMode(dc,TRANSPARENT);
  SetTextColor(dc,close||d->uItemState&CDIS_DISABLED?style->secondary:style->ink);
  auto prev=SelectObject(dc,close?style->titleFont:style->detailFont);
  DrawTextW(dc,close?L"×":w==allow?L"Allow":L"Block",-1,&box,DT_CENTER|DT_SINGLELINE|DT_VCENTER);
  SelectObject(dc,prev);
  if(d->uItemState&CDIS_FOCUS){InflateRect(&box,-3,-3);DrawFocusRect(dc,&box);}
  return CDRF_SKIPDEFAULT;
 }
 case WM_COMMAND:{
  int id=LOWORD(w);
  if(id==IDCANCEL){DestroyWindow(h);return 0;}
  if((id==block||id==allow)&&HIWORD(w)==BN_CLICKED&&l&&(HWND)l==GetDlgItem(h,id)&&IsWindowEnabled((HWND)l)){
   prompt=nullptr;DestroyWindow(h);answer_download(id==allow?1:0);
  }
  return 0;
 }
 case WM_CLOSE:DestroyWindow(h);return 0;
 case WM_DESTROY:if(prompt==h){prompt=nullptr;answer_download(-1);}return 0;
 case WM_NCDESTROY:delete style;SetWindowLongPtrW(h,GWLP_USERDATA,0);break;
 case WM_ERASEBKGND:return 1;
 case WM_PAINT:case WM_PRINTCLIENT:{
  PAINTSTRUCT ps{};HDC dc=msg==WM_PAINT?BeginPaint(h,&ps):(HDC)w;
  RECT r{};GetClientRect(h,&r);style->colors();style->paintBase(dc,r,px(12),px(12),px(30));
  auto prev=SelectObject(dc,style->titleFont);SetBkMode(dc,TRANSPARENT);SetTextColor(dc,style->ink);
  RECT label{px(50),px(7),px(280),px(28)};
  DrawTextW(dc,L"Allow multiple downloads?",-1,&label,DT_SINGLELINE|DT_VCENTER);
  SelectObject(dc,style->detailFont);SetTextColor(dc,style->secondary);
  label={px(50),px(27),px(302),px(48)};
  DrawTextW(dc,L"app.zeph.to · Saves your choice",-1,&label,DT_SINGLELINE|DT_VCENTER);
  SelectObject(dc,prev);if(msg==WM_PAINT)EndPaint(h,&ps);
  return 0;
 }
 }
 return DefWindowProcW(h,msg,w,l);
}
}
API BOOL ask_download(HWND owner){
 using namespace permission_ui;
 WNDCLASSW wc{};wc.hInstance=GetModuleHandleW(nullptr);wc.lpfnWndProc=proc;wc.lpszClassName=L"ZephCompanion.DownloadPermission";
 wc.hCursor=LoadCursorW(nullptr,IDC_ARROW);wc.style=CS_DROPSHADOW;
 if(prompt||(!RegisterClassW(&wc)&&GetLastError()!=ERROR_CLASS_ALREADY_EXISTS))return FALSE;
 PopupStyle scale;int width=scale.px(308),height=scale.px(86),pad=scale.px(12);
 MONITORINFO mi{sizeof(mi)};RECT r{};
 if(!GetMonitorInfoW(MonitorFromWindow(owner,MONITOR_DEFAULTTONEAREST),&mi))return FALSE;
 auto area=mi.rcWork;
 int x=area.right-width-pad,y=area.bottom-height-scale.px(110);
 if(IsWindowVisible(owner)&&GetWindowRect(owner,&r)){x=r.left+pad;y=r.top+scale.px(62);}
 x=max(area.left,min(area.right-width,x));y=max(area.top,min(area.bottom-height,y));
 prompt=CreateWindowExW(WS_EX_TOPMOST|WS_EX_TOOLWINDOW,wc.lpszClassName,L"Allow app.zeph.to to download multiple files automatically? Your choice will be saved.",
  WS_POPUP|WS_CLIPCHILDREN,x,y,width,height,owner,nullptr,wc.hInstance,nullptr);
 if(!prompt)return FALSE;
 scale.clip(prompt,width,height);ShowWindow(prompt,SW_SHOWNOACTIVATE);UpdateWindow(prompt);
 NotifyWinEvent(EVENT_SYSTEM_ALERT,prompt,OBJID_WINDOW,CHILDID_SELF);
 return TRUE;
}
API void focus_download(){
 if(auto h=permission_ui::prompt){SetForegroundWindow(h);SetFocus(GetDlgItem(h,IDCANCEL));}
}
API void dismiss_download(){if(permission_ui::prompt)DestroyWindow(permission_ui::prompt);}

