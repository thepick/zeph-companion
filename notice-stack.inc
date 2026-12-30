// Included inside notice_detail. All operations run on the tray's UI thread.
// Keep the order independent of HWND z-order, including cards waiting offscreen.
constexpr size_t stackLimit=256;
constexpr int moreId=101;
std::vector<Notice*> cards; // newest first
size_t waiting=0;
bool batching=false;
constexpr UINT_PTR expiryTimer=1,ownerTimer=2;
void release(HWND h){DestroyWindow(h);}

#ifdef QA
int testHeight=0;
#endif
void measure(Notice* n,HDC dc){
 MONITORINFO mi{sizeof(mi)};
 if(!GetMonitorInfoW(selected_monitor(n->monitor),&mi))return;
#ifdef QA
 if(testHeight){
  mi.rcWork.top=mi.rcWork.bottom-n->px(testHeight);
  mi.rcWork.left=mi.rcWork.right-n->px(390);
 }
#endif
 n->work=mi.rcWork;
 int available=mi.rcWork.right-mi.rcWork.left-2*n->px(12);
 if(available<n->px(220)){n->width=0;return;}
 n->body=n->original;
 n->layout(dc,available,n->filename,n->width,n->height);
 if(n->window&&n->phone)n->showPage();
 if(auto close=GetDlgItem(n->window,IDCANCEL))
  MoveWindow(close,n->close.left,n->close.top,n->close.right-n->close.left,n->close.bottom-n->close.top,TRUE);
}

// Pack from the chosen edge toward the center. Compare actual screen rectangles,
// since the primary and an explicit monitor index can name the same display.
size_t arrange(Notice* host){
 size_t hidden=0;
 for(auto n:cards){
  int pad=n->px(12),gap=n->px(8);
  const auto& area=n->work;
  bool top=n->corner>=2;
  int x=n->corner%2?area.left+pad:area.right-pad-n->width;
  int height=n->height;
  if(n==host&&height+n->px(36)+2*pad<=area.bottom-area.top)height+=n->px(36);
  int y=top?area.top+pad:area.bottom-pad-height;
  RECT r{x,y,x+n->width,y+height};
  for(size_t i=0;cards[i]!=n;){
   auto other=cards[i++];
   if(!other->fits)continue;
   auto b=other->target;
   if(r.right+gap<=b.left||r.left>=b.right+gap||r.bottom+gap<=b.top||r.top>=b.bottom+gap)continue;
   // Opposing edges are already occupied up to this row.
   if((other->corner>=2)!=top){r.top=area.top-pad;break;}
   OffsetRect(&r,0,top?b.bottom+gap-r.top:b.top-gap-r.bottom);
   // A horizontal neighbor may now intersect at the new height.
   i=0;
  }
  n->target=r;
  n->fits=n->width>0&&r.top>=area.top+pad&&r.bottom<=area.bottom-pad;
  if(!n->fits)++hidden;
 }
 return hidden;
}

void pause(Notice* n){
 if(!n->visible)return;
 if(n->deadline){
  KillTimer(n->window,expiryTimer);
  auto now=GetTickCount64();
  n->remaining=n->deadline>now?UINT(n->deadline-now):1;
  n->deadline=0;
 }
 n->visible=false;
 ShowWindow(n->window,SW_HIDE);
}
bool present(Notice* n,size_t count){
 auto h=n->window;
 const auto& r=n->target;
 int height=r.bottom-r.top;
 auto more=GetDlgItem(h,moreId);
 if(count){
  if(!more){
   more=CreateWindowExW(0,L"BUTTON",L"",WS_CHILD|WS_TABSTOP|BS_PUSHBUTTON|BS_MULTILINE,
    0,0,0,0,h,(HMENU)(INT_PTR)moreId,GetModuleHandleW(nullptr),nullptr);
   if(!more)return false;
  }
  auto label=L"+"+std::to_wstring(count)+L" more";
  SetWindowTextW(more,label.c_str());
  // On a single-row work area the button takes the logo slot instead.
  bool compact=height==n->height;
  SendMessageW(more,WM_SETFONT,(WPARAM)(compact?n->detailFont:n->titleFont),FALSE);
  SetWindowPos(more,nullptr,compact?n->px(3):n->px(10),compact?(height-n->px(46))/2:n->height,
               compact?n->px(45):n->width-n->px(20),n->px(compact?46:28),SWP_NOZORDER|SWP_NOACTIVATE|SWP_SHOWWINDOW);
 }else if(more)ShowWindow(more,SW_HIDE);
 n->clip(h,n->width,height);
 InvalidateRect(h,nullptr,FALSE);
 if(n->visible)return true;
 if(n->remaining){
  n->deadline=GetTickCount64()+n->remaining;
  if(!SetTimer(h,expiryTimer,n->remaining,nullptr))return false;
 }
 n->visible=true;
 ShowWindow(h,SW_SHOWNOACTIVATE);
 if(!n->announced){
  n->announced=true;
  NotifyWinEvent(EVENT_SYSTEM_ALERT,h,OBJID_WINDOW,CHILDID_SELF);
  if(n->sound)MessageBeep(MB_ICONINFORMATION);
 }
 return true;
}
// Move existing cards together before revealing a new one at the edge.
// A failed Win32 batch can be retried individually with the same rectangles.
void positionCards(){
 if(cards.empty())return;
 auto batch=BeginDeferWindowPos((int)(cards.size()-waiting));
 constexpr UINT flags=SWP_NOACTIVATE|SWP_NOZORDER;
 for(auto n:cards){
  if(!batch)break;
  if(!n->fits)continue;
  const auto& r=n->target;
  batch=DeferWindowPos(batch,n->window,nullptr,r.left,r.top,n->width,r.bottom-r.top,flags);
 }
 if(batch&&EndDeferWindowPos(batch))return;
 for(auto n:cards)if(n->fits){
  const auto& r=n->target;
  if(!SetWindowPos(n->window,nullptr,r.left,r.top,n->width,r.bottom-r.top,flags)){
   n->fits=false;
   pause(n);
   ++waiting;
  }
 }
}
void reflow(){
 if(batching)return;
 Notice* host=nullptr;
 waiting=arrange(nullptr);
 if(waiting){
  for(auto n:cards)if(n->fits){host=n;break;}
  if(host)waiting=arrange(host);
 }
 for(auto n:cards)if(!n->fits)pause(n);
 positionCards();
 for(auto n:cards){
  if(n->fits&&!present(n,n==host?waiting:0)){
   release(n->window); // WM_DESTROY requests a fresh layout.
   return;
  }
 }
}
void resizeStack(){
 HDC dc=GetDC(nullptr);if(!dc)return;
 for(auto n:cards)measure(n,dc);
 ReleaseDC(nullptr,dc);
 reflow();
}
void removed(Notice* n){
 auto it=std::find(cards.begin(),cards.end(),n);
 if(it==cards.end())return;
 cards.erase(it);
 if(n->id)phone_notice_closed(n->id);
 reflow();
}
template<typename Predicate> void closeMatching(Predicate matches){
 // Don't promote a queued private preview halfway through a privacy reset.
 batching=true;
 for(size_t i=cards.size();i>0;--i)
  if(matches(cards[i-1]))release(cards[i-1]->window);
 batching=false;
 reflow();
}
void advance(){
 for(auto it=cards.end();it!=cards.begin();){
  --it;
  if(!(*it)->visible){
   std::rotate(cards.begin(),it,it+1);
   reflow();
   return;
  }
 }
}
