#include <vector>
#include <algorithm>
#include <windowsx.h>
#include <new>
#include "notice-time.h"
API void phone_notice_closed(ULONGLONG id);
namespace notice_detail {
#include "notice-dismiss.inc"
constexpr int logo=PopupStyle::logoSize,inset=10;
constexpr int pageId=102;
struct Notice : PopupStyle {
 HWND owner{},window{};
 int monitor{},corner{},width{},height{};
 RECT work{},target{};
 bool fits=false,visible=false,sound=false,announced=false;
 ULONGLONG id{},deadline{};
 UINT remaining{};
 std::wstring original;
 bool filename=false,phone=false;
 int refs=1;
 RECT heading{},detail{},close{};
 UINT bodyFlags=DT_NOPREFIX|DT_END_ELLIPSIS;
 std::wstring title,body;
 std::vector<size_t> starts;
 int page=0,rows=1,lineHeight=0;
 int pages()const{return ((int)starts.size()+rows-1)/rows;}
 // Break at words where possible. A long URL must also fit without ellipsis.
 void wrap(HDC dc,int span){
  starts.clear();
  size_t end=0;
  for(size_t pos=0;pos<body.size();){
   starts.push_back(pos);
   if(end<=pos)end=min(body.size(),body.find(L'\n',pos));
   if(end==pos){++pos;continue;}
   int fit=0;
   SIZE extent{};
   GetTextExtentExPointW(dc,body.data()+pos,(int)min(size_t(1024),end-pos),span,&fit,nullptr,&extent);
   size_t next=pos+max(1,fit);
   if(next>=end){pos=end+1;continue;}
   if(IS_LOW_SURROGATE(body[next]))++next;
   size_t word=next;
   while(word>pos&&body[word-1]!=L' ')--word;
   pos=word>pos?word:next;
  }
 }
 void showPage(){
  auto button=GetDlgItem(window,pageId);
  if(!button)return;
  if(pages()<2){ShowWindow(button,SW_HIDE);return;}
  auto label=std::to_wstring(page+1)+L" / "+std::to_wstring(pages())+
    (page+1==pages()?L"    First page":L"    Next page");
  SetWindowTextW(button,label.c_str());
  SendMessageW(button,WM_SETFONT,(WPARAM)detailFont,FALSE);
  SetWindowPos(button,nullptr,detail.left,detail.bottom+px(4),detail.right-detail.left,px(28),
    SWP_NOACTIVATE|SWP_NOZORDER|SWP_SHOWWINDOW);
 }
 // Keep the extension and the distinguishing end of a long filename.
 void shorten(HDC dc,int width){
  if(body.size()<14)return;
  size_t tail=body.size()-12;
  auto dot=body.rfind(L'.');
  if(dot>0&&dot<tail){
   SIZE ext{};
   auto ending=L"…"+body.substr(dot);
   if(GetTextExtentPoint32W(dc,ending.c_str(),(int)ending.size(),&ext)&&ext.cx<width-px(24))tail=dot;
  }
  if(IS_LOW_SURROGATE(body[tail]))--tail;
  auto suffix=L"…"+body.substr(tail);
  SIZE size{};GetTextExtentPoint32W(dc,suffix.c_str(),(int)suffix.size(),&size);
  int fit=0;
  if(size.cx>=width||!GetTextExtentExPointW(dc,body.c_str(),(int)tail,width-size.cx,&fit,nullptr,&size))return;
  if(fit&&IS_HIGH_SURROGATE(body[fit-1]))--fit;
  body=body.substr(0,fit)+suffix;
 }
 void layout(HDC dc,int available,bool filename,int& width,int& height){
  auto prev=SelectObject(dc,titleFont);
  SIZE t{},b{};
  GetTextExtentPoint32W(dc,title.c_str(),(int)title.size(),&t);
  SelectObject(dc,detailFont);
  GetTextExtentPoint32W(dc,body.c_str(),phone?min(512,(int)body.size()):(int)body.size(),&b);
  const int left=px(inset+logo+10),reserve=px(dismiss_strip::width)+px(dismiss_strip::gutter),top=px(inset);
  width=min(available,min(px(350),max(px(230),left+max(t.cx,b.cx)+reserve+px(3))));
  if(phone&&(body.find(L'\n')!=std::wstring::npos||b.cx>width-left-reserve))
   width=min(available,px(420));
  const int right=width-reserve;
  heading={left,top,right,top+t.cy};
  int y=heading.bottom+px(2);
  if(phone){
   TEXTMETRICW metrics{};GetTextMetricsW(dc,&metrics);
   lineHeight=max(1,metrics.tmHeight+px(2));
   wrap(dc,right-left-px(2));
   int space=work.bottom-work.top-2*px(12)-y-top;
   rows=max(1,min(10,space/lineHeight));
   if(pages()>1)rows=max(1,min(10,(space-px(32))/lineHeight));
   page=max(0,min(page,pages()-1));
   detail={left,y,right,y+min(rows,(int)starts.size())*lineHeight};
   height=detail.bottom+top+(pages()>1?px(32):0);
   close=dismiss_strip::bounds(*this,width,height);
   SelectObject(dc,prev);
   return;
  }
  if(filename){
   if(b.cx>right-left)shorten(dc,right-left);
   bodyFlags|=DT_SINGLELINE;
  }else bodyFlags|=DT_WORDBREAK|DT_EDITCONTROL;
  RECT measure{0,0,right-left,0};
  DrawTextW(dc,body.c_str(),-1,&measure,bodyFlags|DT_CALCRECT);
  detail={left,y,right,y+min(2*b.cy,max(b.cy,measure.bottom))};
  height=detail.bottom+top;
  close=dismiss_strip::bounds(*this,width,height);
  SelectObject(dc,prev);
 }
};
void release_notice(Notice* n){if(--n->refs==0)delete n;}
BOOL CALLBACK count_monitor(HMONITOR, HDC, LPRECT, LPARAM p){++*reinterpret_cast<int*>(p);return TRUE;}
BOOL CALLBACK list_monitor(HMONITOR h,HDC,LPRECT,LPARAM p){reinterpret_cast<std::vector<HMONITOR>*>(p)->push_back(h);return TRUE;}
HMONITOR selected_monitor(int index){
 std::vector<HMONITOR> all;EnumDisplayMonitors(nullptr,nullptr,list_monitor,(LPARAM)&all);
 if(index<=0){for(auto h:all){MONITORINFO mi{sizeof(mi)};if(GetMonitorInfoW(h,&mi)&&(mi.dwFlags&MONITORINFOF_PRIMARY))return h;}return MonitorFromWindow(GetDesktopWindow(),MONITOR_DEFAULTTOPRIMARY);}
 return index<=static_cast<int>(all.size())?all[index-1]:MonitorFromWindow(GetDesktopWindow(),MONITOR_DEFAULTTOPRIMARY);
}
#include "notice-stack.inc"
void paint(HWND h,Notice* n,HDC dest){
 RECT r{};GetClientRect(h,&r);HDC dc=CreateCompatibleDC(dest);HBITMAP bm=CreateCompatibleBitmap(dest,r.right,r.bottom);
 auto old=SelectObject(dc,bm);
 n->paintBase(dc,r,n->px(inset+2),(n->height-n->px(logo))/2,n->px(logo));
 SetBkMode(dc,TRANSPARENT);SetTextColor(dc,n->ink);auto prev=SelectObject(dc,n->titleFont);
 DrawTextW(dc,n->title.c_str(),-1,&n->heading,DT_SINGLELINE|DT_END_ELLIPSIS|DT_NOPREFIX);
 SelectObject(dc,n->detailFont);SetTextColor(dc,n->secondary);
 if(n->phone){
  RECT line=n->detail;line.bottom=line.top+n->lineHeight;
  for(int i=n->page*n->rows;i<(n->page+1)*n->rows&&i<(int)n->starts.size();++i){
   auto start=n->starts[i],end=i+1<(int)n->starts.size()?n->starts[i+1]:n->body.size();
   if(end>start&&n->body[end-1]==L'\n')--end;
   DrawTextW(dc,n->body.data()+start,(int)(end-start),&line,DT_NOPREFIX|DT_SINGLELINE);
   OffsetRect(&line,0,n->lineHeight);
  }
 }else DrawTextW(dc,n->body.c_str(),-1,&n->detail,n->bodyFlags);
 SelectObject(dc,prev);BitBlt(dest,0,0,r.right,r.bottom,dc,0,0,SRCCOPY);SelectObject(dc,old);DeleteObject(bm);DeleteDC(dc);
}
LRESULT CALLBACK proc(HWND h,UINT m,WPARAM w,LPARAM l){
 auto n=reinterpret_cast<Notice*>(GetWindowLongPtrW(h,GWLP_USERDATA));
 if(m==WM_NCCREATE){n=(Notice*)((CREATESTRUCTW*)l)->lpCreateParams;++n->refs;SetWindowLongPtrW(h,GWLP_USERDATA,(LONG_PTR)n);}
 if(n)switch(m){
  case WM_MOUSEACTIVATE:return MA_NOACTIVATE;
  case WM_CREATE:{
   auto r=n->close;
   if(!CreateWindowExW(0,L"BUTTON",L"Dismiss notification",WS_CHILD|WS_VISIBLE|WS_TABSTOP|BS_PUSHBUTTON,
     r.left,r.top,r.right-r.left,r.bottom-r.top,h,(HMENU)(INT_PTR)IDCANCEL,GetModuleHandleW(nullptr),nullptr))return -1;
   return 0;
  }
  case WM_NOTIFY:{
   auto d=(NMCUSTOMDRAW*)l;
   if(d->hdr.code!=NM_CUSTOMDRAW||w!=IDCANCEL||d->dwDrawStage!=CDDS_PREPAINT)break;
   dismiss_strip::paint(*n,*d);
   return CDRF_SKIPDEFAULT;
  }
  case WM_DISPLAYCHANGE:case WM_SETTINGCHANGE:case WM_DPICHANGED:
   if(!cards.empty()&&cards.front()==n)resizeStack();
   return 0;
  case WM_COMMAND:
   if(LOWORD(w)==pageId&&n->pages()>1){
    n->page=(n->page+1)%n->pages();
    n->showPage();InvalidateRect(h,&n->detail,FALSE);
    return 0;
   }
   if(LOWORD(w)==moreId){advance();return 0;}
   if(LOWORD(w)==IDCANCEL){release(h);return 0;}break;
  case WM_CLOSE:release(h);return 0;
  case WM_TIMER:
   if(w==expiryTimer&&n->deadline){
    auto now=GetTickCount64();
    if(now>=n->deadline||!SetTimer(h,expiryTimer,UINT(n->deadline-now),nullptr))release(h);
    return 0;
   }
   if(w==ownerTimer&&!IsWindow(n->owner)){KillTimer(h,ownerTimer);release(h);return 0;}
   return 0;
  case WM_LBUTTONUP:{POINT p{GET_X_LPARAM(l),GET_Y_LPARAM(l)};
   if(n->phone||PtInRect(&n->close,p)){release(h);return 0;}
   if(IsWindow(n->owner))PostMessageW(n->owner,WM_APP+3,0,0);release(h);return 0;}
  case WM_ERASEBKGND:return 1;
  case WM_PRINTCLIENT:paint(h,n,(HDC)w);return 0;
  case WM_PAINT:{PAINTSTRUCT ps{};auto dc=BeginPaint(h,&ps);paint(h,n,dc);EndPaint(h,&ps);return 0;}
  case WM_DESTROY:removed(n);return 0;
  case WM_NCDESTROY:SetWindowLongPtrW(h,GWLP_USERDATA,0);release_notice(n);return DefWindowProcW(h,m,w,l);
 }
 return DefWindowProcW(h,m,w,l);
}
}
API int notice_monitors(){int n=0;EnumDisplayMonitors(nullptr,nullptr,notice_detail::count_monitor,(LPARAM)&n);return n;}
#ifdef QA
API void stack_test_area(int height){
 notice_detail::testHeight=height;
 notice_detail::resizeStack();
}
#endif
API BOOL notice_active(){return !notice_detail::cards.empty();}
API BOOL notice_overflow(){return notice_detail::waiting!=0;}
API void next_notice(){notice_detail::advance();}
API void dismiss_notice(){
 notice_detail::closeMatching([](auto){return true;});
}
API void dismiss_phone_notice(ULONGLONG id){
 notice_detail::closeMatching([id](auto n){return n->phone&&(!id||n->id==id);});
}
API void refresh_notice(BOOL alerts,BOOL preview){
 using namespace notice_detail;
 for(auto n:cards)n->colors();
 closeMatching([=](auto n){return !alerts||(!preview&&n->filename);});
 for(auto n:cards)RedrawWindow(n->window,nullptr,nullptr,RDW_INVALIDATE|RDW_ALLCHILDREN);
}

static BOOL show_notice(HWND app,LPCWSTR title,LPCWSTR body,int seconds,int monitor,int corner,int sound,int fullscreen,BOOL filename,bool phone,ULONGLONG id=0){
 using namespace notice_detail;
 if(!IsWindow(app)||!title||!body||monitor<0||monitor>notice_monitors()||corner<0||corner>3||!notice_time::valid(seconds))return FALSE;
 if(fullscreen!=2){QUERY_USER_NOTIFICATION_STATE state=QUNS_ACCEPTS_NOTIFICATIONS;
  if(SUCCEEDED(SHQueryUserNotificationState(&state))&&state!=QUNS_ACCEPTS_NOTIFICATIONS&&
     !(fullscreen&&(state==QUNS_BUSY||state==QUNS_RUNNING_D3D_FULL_SCREEN)))return FALSE;}
 if(cards.size()>=stackLimit)return FALSE;
 auto n=new(std::nothrow) Notice{};
 if(!n)return FALSE;
 n->owner=app;n->filename=filename;n->phone=phone;n->title=title;n->original=body;n->styles();
 n->monitor=monitor;n->corner=corner;n->id=id;n->remaining=seconds*1000;n->sound=sound!=0;
 static const wchar_t cls[]=L"ZephCompanionNoticeWindow";
 static bool registered=false;
 if(!registered){WNDCLASSW wc{};wc.hInstance=GetModuleHandleW(nullptr);wc.lpfnWndProc=proc;wc.lpszClassName=cls;wc.hCursor=LoadCursorW(nullptr,IDC_ARROW);wc.style=CS_DROPSHADOW;
  if(!RegisterClassW(&wc)&&GetLastError()!=ERROR_CLASS_ALREADY_EXISTS){delete n;return FALSE;}registered=true;}
 HDC dc=GetDC(nullptr);if(!dc){delete n;return FALSE;}
 measure(n,dc);
 ReleaseDC(nullptr,dc);
 if(!n->width||n->height+2*n->px(12)>n->work.bottom-n->work.top){delete n;return FALSE;}
 // Keep filenames and all phone text out of window titles and assistive announcements.
 const std::wstring accessible=phone?L"Zeph Companion — Phone notification":
    std::wstring(L"Zeph Companion notification — ")+n->title+(filename?L"":L" — "+n->body);
 HWND h=CreateWindowExW(WS_EX_NOACTIVATE|WS_EX_TOPMOST|WS_EX_TOOLWINDOW,cls,accessible.c_str(),WS_POPUP|WS_CLIPCHILDREN,
   n->work.left,n->work.top,n->width,n->height,app,nullptr,GetModuleHandleW(nullptr),n);
 if(!h){release_notice(n);return FALSE;}
 n->window=h;
 release_notice(n); // WM_NCCREATE retained the window's reference.
 if(phone){
  if(!CreateWindowExW(0,L"BUTTON",L"",WS_CHILD|WS_TABSTOP|BS_PUSHBUTTON,
    0,0,0,0,h,(HMENU)(INT_PTR)pageId,GetModuleHandleW(nullptr),nullptr)){DestroyWindow(h);return FALSE;}
  n->showPage();
 }
 if(!SetTimer(h,ownerTimer,500,nullptr)){release(h);return FALSE;}
 cards.insert(cards.begin(),n);
 reflow();
 return IsWindow(h);
}
API BOOL display_notice(HWND app,LPCWSTR title,LPCWSTR body,int seconds,int monitor,int corner,int sound,int fullscreen,BOOL filename){
 return show_notice(app,title,body,seconds,monitor,corner,sound,fullscreen,filename,false);
}
API BOOL display_phone_notice(HWND app,LPCWSTR appName,LPCWSTR preview,int seconds,int monitor,int sound,int fullscreen,ULONGLONG id){
 if(!appName||!*appName||!preview)return FALSE;
 return show_notice(app,appName,*preview?preview:L"Phone notification",seconds,monitor,0,sound,fullscreen,FALSE,true,id);
}
