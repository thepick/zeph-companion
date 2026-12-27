#include <dwmapi.h>
#pragma comment(lib,"dwmapi.lib")

API BOOL app_dark();
static bool system_contrast(){
 HIGHCONTRASTW hc{sizeof(hc)};
 return !SystemParametersInfoW(SPI_GETHIGHCONTRAST,sizeof(hc),&hc,0)||(hc.dwFlags&HCF_HIGHCONTRASTON);
}
// Only the two labels on the main window need custom dark painting.
// Keep their strings, Win32 menu handles, command IDs and popup menus intact.
static wchar_t labels[2][32]{};
static HBRUSH barBrush;
static LRESULT CALLBACK menu_proc(HWND h,UINT m,WPARAM w,LPARAM l,UINT_PTR id,DWORD_PTR){
 if(m==WM_NCDESTROY){
  RemoveWindowSubclass(h,menu_proc,id);
  auto result=DefSubclassProc(h,m,w,l);
  if(barBrush){DeleteObject(barBrush);barBrush=nullptr;}
  return result;
 }
 if(m==WM_MENUCHAR&&HMENU(l)==GetMenu(h)&&barBrush){
  for(int i=0;i<2;i++)if(labels[i][0]==L'&'&&towupper(LOWORD(w))==towupper(labels[i][1]))return MAKELRESULT(i,MNC_EXECUTE);
 }
 if((m==WM_DRAWITEM||m==WM_MEASUREITEM)&&l&&barBrush){
  auto draw=(DRAWITEMSTRUCT*)l;auto size=(MEASUREITEMSTRUCT*)l;
  bool paint=m==WM_DRAWITEM;
  auto data=paint?draw->itemData:size->itemData;
  if((paint?draw->CtlType:size->CtlType)==ODT_MENU&&data>=1&&data<=2){
   HDC dc=paint?draw->hDC:GetDC(h);int saved=SaveDC(dc);
   NONCLIENTMETRICSW metrics{sizeof(metrics)};
   SystemParametersInfoW(SPI_GETNONCLIENTMETRICS,sizeof(metrics),&metrics,0);
   auto font=CreateFontIndirectW(&metrics.lfMenuFont);SelectObject(dc,font);
   auto label=labels[data-1];int inset=MulDiv(6,GetDpiForSystem(),96);
   if(paint){
    RECT box=draw->rcItem;FillRect(dc,&box,barBrush);
    if(draw->itemState&(ODS_SELECTED|ODS_HOTLIGHT|ODS_FOCUS)){
     auto active=CreateSolidBrush(RGB(33,60,97));
     auto region=CreateRoundRectRgn(box.left+1,box.top+1,box.right,box.bottom,2*inset,2*inset);
     FillRgn(dc,region,active);DeleteObject(region);DeleteObject(active);
    }
    if(draw->itemState&(ODS_SELECTED|ODS_FOCUS)){
     auto focus=CreateSolidBrush(RGB(135,189,255));
     RECT line{box.left+inset,box.bottom-3,box.right-inset,box.bottom-1};
     FillRect(dc,&line,focus);DeleteObject(focus);
    }
    SetTextColor(dc,RGB(239,244,253));SetBkMode(dc,TRANSPARENT);
    DrawTextW(dc,label,-1,&box,DT_CENTER|DT_VCENTER|DT_SINGLELINE|((draw->itemState&ODS_NOACCEL)?DT_HIDEPREFIX:0));
   }else{
    RECT box{};DrawTextW(dc,label,-1,&box,DT_SINGLELINE|DT_CALCRECT);
    size->itemWidth=box.right+2*inset;size->itemHeight=box.bottom+inset;
   }
   RestoreDC(dc,saved);DeleteObject(font);if(!paint)ReleaseDC(h,dc);
   return TRUE;
  }
 }
 return DefSubclassProc(h,m,w,l);
}
static void style_bar(HWND h,bool dark){
 auto bar=GetMenu(h);
 if(!bar||GetMenuItemCount(bar)!=2||dark==(barBrush!=nullptr))return;
 if(dark){
  for(int i=0;i<2;i++)if(!GetMenuStringW(bar,i,labels[i],32,MF_BYPOSITION))return;
  if(!SetWindowSubclass(h,menu_proc,1,0))return;
  barBrush=CreateSolidBrush(RGB(23,27,35));if(!barBrush)return;
 }
 MENUINFO info{sizeof(info)};info.fMask=MIM_BACKGROUND;info.hbrBack=dark?barBrush:nullptr;
 SetMenuInfo(bar,&info);
 for(int i=0;i<2;i++){
  MENUITEMINFOW item{sizeof(item)};item.fMask=MIIM_FTYPE|MIIM_DATA;
  item.fType=dark?MFT_OWNERDRAW:MFT_STRING;item.dwItemData=dark?i+1:0;
  SetMenuItemInfoW(bar,i,TRUE,&item);
 }
 if(!dark){DeleteObject(barBrush);barBrush=nullptr;}
 DrawMenuBar(h);
}
// Windows retains control over snapped and maximized frames. On older systems
// unsupported attributes simply leave the normal frame in place.
API void style_frame(HWND h){
 if(!h)return;
 bool system=system_contrast();
 auto corners=system?DWMWCP_DEFAULT:DWMWCP_ROUND;
 DwmSetWindowAttribute(h,DWMWA_WINDOW_CORNER_PREFERENCE,&corners,sizeof(corners));
 BOOL dark=!system&&app_dark();
 style_bar(h,dark);
 DwmSetWindowAttribute(h,DWMWA_USE_IMMERSIVE_DARK_MODE,&dark,sizeof(dark));
 COLORREF caption=system?DWMWA_COLOR_DEFAULT:dark?RGB(23,27,35):RGB(245,247,251);
 DwmSetWindowAttribute(h,DWMWA_CAPTION_COLOR,&caption,sizeof(caption));
}
// Shared Settings palette and corner radius. Setup keeps fixed baselines during progress.
struct PopupStyle {
 static constexpr int widthDip=330,margin=12,pad=12,textLeft=50,logoTop=14,logoSize=30,radius=8;
 int scale=static_cast<int>(GetDpiForSystem());
 int px(int n) const {return MulDiv(n,scale,96);}
 HFONT titleFont{},detailFont{};
 HICON icon{};
 COLORREF surface,ink,secondary,edge,rail,accent,success,check;
 void colors(){
  bool dark=app_dark();
  surface=dark?RGB(32,39,49):RGB(255,255,255);
  ink=dark?RGB(239,244,253):RGB(21,35,55);
  secondary=dark?RGB(178,191,209):RGB(80,97,120);
  edge=dark?RGB(53,64,82):RGB(220,227,236);
  rail=dark?RGB(53,64,82):RGB(234,240,247);
  accent=dark?RGB(135,189,255):RGB(21,94,198);
  success=dark?RGB(99,219,172):RGB(8,115,87);
  check=dark?RGB(18,23,32):RGB(255,255,255);
  if(system_contrast()){
   surface=check=rail=GetSysColor(COLOR_WINDOW);
   secondary=ink=edge=success=accent=GetSysColor(COLOR_WINDOWTEXT);
  }
 }
 void styles(){
  colors();
  auto font=[&](int n,int weight){
   return CreateFontW(-px(n),0,0,0,weight,FALSE,FALSE,FALSE,DEFAULT_CHARSET,0,0,CLEARTYPE_QUALITY,0,L"Segoe UI");
  };
  titleFont=font(15,FW_SEMIBOLD);detailFont=font(13,FW_NORMAL);
  icon=(HICON)LoadImageW(GetModuleHandleW(nullptr),MAKEINTRESOURCEW(101),IMAGE_ICON,px(logoSize),px(logoSize),LR_SHARED);
 }
 ~PopupStyle(){DeleteObject(titleFont);DeleteObject(detailFont);}
 HRGN outline(int width,int height) const {
  int d=px(2*radius);
  return CreateRoundRectRgn(0,0,width+1,height+1,d,d);
 }
 void clip(HWND h,int width,int height) const {
  auto region=outline(width,height);
  if(region&&!SetWindowRgn(h,region,FALSE))DeleteObject(region);
 }
 void paintBase(HDC dc,RECT r,int imageLeft,int imageTop,int imageSize) const {
  auto bg=CreateSolidBrush(surface);FillRect(dc,&r,bg);DeleteObject(bg);
  auto shape=outline(r.right,r.bottom);
  if(shape){
   auto border=CreateSolidBrush(edge);FrameRgn(dc,shape,border,1,1);
   DeleteObject(border);DeleteObject(shape);
  }
  if(icon)DrawIconEx(dc,imageLeft,imageTop,icon,imageSize,imageSize,0,nullptr,DI_NORMAL);
 }
};
