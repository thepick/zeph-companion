#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <commctrl.h>
#include <shellapi.h>
#include <shlobj.h>
#include <shlwapi.h>
#include <exdisp.h>
#include <shldisp.h>
#include <shlguid.h>
#include <wrl.h>
#include <string>
using Microsoft::WRL::ComPtr;
#define API extern "C"
#include "appearance.inc"
#include "feedback.inc"
#include "notices.inc"
#include "permission-ui.inc"
// A setup run from an administrator console must not leave an elevated
// WebView or tray app that normal Explorer commands cannot reach.
// 0 = normal launch, 1 = Explorer launched it, -1 = cannot safely relaunch.
API int desktop_launch(LPCWSTR exe,LPCWSTR args){
 HANDLE own=nullptr;
 DWORD bytes=0;TOKEN_ELEVATION_TYPE type{};
 if(!OpenProcessToken(GetCurrentProcess(),TOKEN_QUERY,&own))return -1;
 alignas(TOKEN_USER) BYTE current[sizeof(TOKEN_USER)+SECURITY_MAX_SID_SIZE],other[sizeof(current)];
 BOOL ok=GetTokenInformation(own,TokenElevationType,&type,sizeof(type),&bytes)&&
         GetTokenInformation(own,TokenUser,current,sizeof(current),&bytes);
 CloseHandle(own);
 if(!ok)return -1;
 if(type!=TokenElevationTypeFull)return 0;
 DWORD pid=0;GetWindowThreadProcessId(GetShellWindow(),&pid);
 HANDLE shell=OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION,FALSE,pid);
 if(!shell)return -1;
 HANDLE token=nullptr;
 ok=OpenProcessToken(shell,TOKEN_QUERY,&token);CloseHandle(shell);
 if(!ok)return -1;
 TOKEN_ELEVATION elevation{};
 ok=GetTokenInformation(token,TokenElevation,&elevation,sizeof(elevation),&bytes)&&
    GetTokenInformation(token,TokenUser,other,sizeof(other),&bytes);
 CloseHandle(token);
 // Avoid handing another account our installation.
 if(!ok||elevation.TokenIsElevated||!EqualSid(reinterpret_cast<TOKEN_USER*>(current)->User.Sid,
                                              reinterpret_cast<TOKEN_USER*>(other)->User.Sid))return -1;
 ComPtr<IShellWindows> windows;
 if(FAILED(CoCreateInstance(CLSID_ShellWindows,nullptr,CLSCTX_LOCAL_SERVER,IID_PPV_ARGS(&windows))))return -1;
 VARIANT where{},empty{};where.vt=VT_I4;where.lVal=CSIDL_DESKTOP;
 long hwnd=0;ComPtr<IDispatch> desktop,background,application;
 ComPtr<IServiceProvider> services;ComPtr<IShellBrowser> browser;ComPtr<IShellView> view;
 ComPtr<IShellFolderViewDual> folder;ComPtr<IShellDispatch2> dispatch;
 if(windows->FindWindowSW(&where,&empty,SWC_DESKTOP,&hwnd,SWFO_NEEDDISPATCH,&desktop)!=S_OK||
    FAILED(desktop.As(&services))||FAILED(services->QueryService(SID_STopLevelBrowser,IID_PPV_ARGS(&browser)))||
    FAILED(browser->QueryActiveShellView(&view))||FAILED(view->GetItemObject(SVGIO_BACKGROUND,IID_PPV_ARGS(&background)))||
    FAILED(background.As(&folder))||FAILED(folder->get_Application(&application))||FAILED(application.As(&dispatch)))return -1;
 BSTR target=SysAllocString(exe);VARIANT parameters{};parameters.vt=VT_BSTR;parameters.bstrVal=SysAllocString(args);
 HRESULT hr=target&&parameters.bstrVal?dispatch->ShellExecute(target,parameters,empty,empty,empty):E_OUTOFMEMORY;
 SysFreeString(target);VariantClear(&parameters);
 return SUCCEEDED(hr)?1:-1;
}
API void verbs_changed(){SHChangeNotify(SHCNE_ASSOCCHANGED,SHCNF_IDLIST,nullptr,nullptr);}
API BOOL installed_window(HWND window,LPCWSTR expected){
 DWORD pid=0;GetWindowThreadProcessId(window,&pid);
 if(!pid||pid==GetCurrentProcessId())return false;
 HANDLE p=OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION,FALSE,pid);
 if(!p)return false;
 wchar_t other[2048]={};DWORD n=_countof(other);
 bool same=QueryFullProcessImageNameW(p,0,other,&n)&&!_wcsicmp(other,expected);
 CloseHandle(p);return same;
}
static bool peer(HWND window){
 wchar_t self[2048]={};
 DWORD n=GetModuleFileNameW(nullptr,self,_countof(self));
 return n&&n<_countof(self)&&installed_window(window,self);
}
constexpr ULONG_PTR share_id=0x5A46494C;
constexpr ULONG_PTR draft_id=0x5A545854;
API BOOL forward_file(HWND receiver,LPCWSTR file,UINT length,BOOL draft){
 if(!peer(receiver))return FALSE;
 HWND sender=CreateWindowW(L"STATIC",L"",0,0,0,0,0,HWND_MESSAGE,nullptr,GetModuleHandleW(nullptr),nullptr);
 if(!sender)return FALSE;
 DWORD pid=0;GetWindowThreadProcessId(receiver,&pid);AllowSetForegroundWindow(pid);
 COPYDATASTRUCT payload{draft?draft_id:share_id,DWORD(length*sizeof(wchar_t)),(PVOID)file};
 DWORD_PTR accepted=0;
 auto r=SendMessageTimeoutW(receiver,WM_COPYDATA,(WPARAM)sender,(LPARAM)&payload,
       SMTO_ABORTIFHUNG|SMTO_BLOCK,4000,&accepted);
 DestroyWindow(sender);return r!=0&&accepted==1;
}
API int receive_file(HWND sender,const COPYDATASTRUCT* payload,LPWSTR out){
 if(!payload||(payload->dwData!=share_id&&payload->dwData!=draft_id)||!payload->lpData||!payload->cbData||
    payload->cbData>327680||payload->cbData%2||!peer(sender))return 0;
 memcpy(out,payload->lpData,payload->cbData);int len=(int)payload->cbData/2;return payload->dwData==draft_id?-len:len;
}
static HICON normal,marked;
// Only identify the preferred browser here. Never execute an association string.
API BOOL prefers_zen(){
 wchar_t name[32768];DWORD length=_countof(name);
 return AssocQueryStringW(ASSOCF_IS_PROTOCOL,ASSOCSTR_EXECUTABLE,L"https",L"open",name,&length)==S_OK
      && !_wcsicmp(PathFindFileNameW(name),L"zen.exe");
}
#include <uxtheme.h>
#pragma comment(lib,"uxtheme.lib")
namespace {
struct SetupChoices : PopupStyle {
 BOOL startup;
 int choice=201;
 HBRUSH background{};
 ~SetupChoices(){if(background)DeleteObject(background);}
};
INT_PTR CALLBACK setup_proc(HWND h,UINT msg,WPARAM w,LPARAM l){
 auto opt=(SetupChoices*)GetWindowLongPtrW(h,DWLP_USER);
 if(msg==WM_INITDIALOG){
  opt=(SetupChoices*)l;
  SetWindowLongPtrW(h,DWLP_USER,l);
  style_frame(h);
  opt->styles();opt->background=CreateSolidBrush(opt->surface);
  SendDlgItemMessageW(h,211,WM_SETFONT,(WPARAM)opt->titleFont,TRUE);
  CheckRadioButton(h,201,202,201);
  CheckDlgButton(h,203,opt->startup?BST_CHECKED:BST_UNCHECKED);
  if(!system_contrast()){
   for(int id:{201,202,203})SetWindowTheme(GetDlgItem(h,id),L"",L"");
  }
  return TRUE;
 }
 if(!opt)return FALSE;
 switch(msg){
 case WM_CTLCOLORDLG:case WM_CTLCOLORSTATIC:case WM_CTLCOLORBTN:{
  auto dc=(HDC)w;
  int id=msg==WM_CTLCOLORDLG?0:GetDlgCtrlID((HWND)l);
  SetTextColor(dc,id>=212&&id<=214?opt->secondary:opt->ink);
  SetBkColor(dc,opt->surface);
  return (INT_PTR)opt->background;
 }
 case WM_NOTIFY:{
  auto d=(NMCUSTOMDRAW*)l;
  if(!system_contrast()&&d->hdr.code==NM_CUSTOMDRAW&&(w==IDOK||w==IDCANCEL)&&d->dwDrawStage==CDDS_PREPAINT){
   auto dc=d->hdc;auto r=d->rc;bool primary=w==IDOK;
   auto bg=CreateSolidBrush(primary?opt->accent:opt->rail);
   auto pen=CreatePen(PS_SOLID,opt->px(1),d->uItemState&CDIS_HOT?opt->ink:primary?opt->accent:opt->secondary);
   auto old=SelectObject(dc,bg),prev=SelectObject(dc,pen);
   FillRect(dc,&r,opt->background);
   RoundRect(dc,0,0,r.right,r.bottom,opt->px(12),opt->px(12));
   SelectObject(dc,old);SelectObject(dc,prev);DeleteObject(pen);DeleteObject(bg);
   wchar_t label[64]{};GetWindowTextW(d->hdr.hwndFrom,label,64);
   SetTextColor(dc,primary?opt->check:opt->ink);SetBkMode(dc,TRANSPARENT);
   if(d->uItemState&CDIS_SELECTED)OffsetRect(&r,0,1);
   auto font=SelectObject(dc,opt->detailFont);
   DrawTextW(dc,label,-1,&r,DT_SINGLELINE|DT_VCENTER|DT_CENTER);
   SelectObject(dc,font);
   if(d->uItemState&CDIS_FOCUS){InflateRect(&r,-4,-4);DrawFocusRect(dc,&r);}
   SetWindowLongPtrW(h,DWLP_MSGRESULT,CDRF_SKIPDEFAULT);return TRUE;
  }
  break;
 }
 case WM_COMMAND:
  switch(LOWORD(w)){
   case IDOK:
    opt->choice=IsDlgButtonChecked(h,202)==BST_CHECKED?202:201;
    opt->startup=IsDlgButtonChecked(h,203)==BST_CHECKED;
    EndDialog(h,IDOK);return TRUE;
   case IDCANCEL:EndDialog(h,IDCANCEL);return TRUE;
  }
  break;
 }
 return FALSE;
}
}
API int setup_dialog(BOOL* start,int* choice){
 SetupChoices opt{};opt.startup=*start;
 auto answer=DialogBoxParamW(GetModuleHandleW(nullptr),MAKEINTRESOURCEW(301),nullptr,setup_proc,(LPARAM)&opt);
 if(answer!=IDOK)return answer==-1?-1:0;
 *start=opt.startup;*choice=opt.choice;return 1;
}
API BOOL shortcut(LPCWSTR path,LPCWSTR exe,int action){
 ComPtr<IShellLinkW> l;ComPtr<IPersistFile> p;
 if(FAILED(CoCreateInstance(CLSID_ShellLink,nullptr,CLSCTX_INPROC_SERVER,IID_PPV_ARGS(&l)))||FAILED(l.As(&p)))return FALSE;
 if(action==0){
  wchar_t target[MAX_PATH]={};
  return SUCCEEDED(p->Load(path,STGM_READ))&&SUCCEEDED(l->GetPath(target,MAX_PATH,nullptr,SLGP_RAWPATH))&&!_wcsicmp(exe,target);
 }
 return SUCCEEDED(l->SetPath(exe))&&SUCCEEDED(l->SetArguments(L"--open"))&&SUCCEEDED(l->SetIconLocation(exe,0))&&SUCCEEDED(p->Save(path,TRUE));
}
API LONG reg_read(LPCWSTR path,LPCWSTR name,LPWSTR output,DWORD len){
 DWORD cb=len*2;return RegGetValueW(HKEY_CURRENT_USER,path,name,RRF_RT_REG_SZ,nullptr,output,&cb);
}
API LONG reg_write(LPCWSTR path,LPCWSTR name,LPCWSTR value){
 if(!value)return RegDeleteKeyValueW(HKEY_CURRENT_USER,path,name);
 return RegSetKeyValueW(HKEY_CURRENT_USER,path,name,REG_SZ,value,DWORD((wcslen(value)+1)*2));
}
API void prune(LPCWSTR path){
 HKEY k;DWORD keys=1,values=1;
 if(RegOpenKeyExW(HKEY_CURRENT_USER,path,0,KEY_READ,&k))return;
 auto e=RegQueryInfoKeyW(k,nullptr,nullptr,nullptr,&keys,nullptr,nullptr,&values,nullptr,nullptr,nullptr,nullptr);
 RegCloseKey(k);if(!e&&!keys&&!values)RegDeleteKeyW(HKEY_CURRENT_USER,path);
}
// Per-icon settings are indexed by Windows. Delete only the exact image's leaf.
API BOOL clear_tray(LPCWSTR root,LPCWSTR expected){
 HKEY parent;
 auto rc=RegOpenKeyExW(HKEY_CURRENT_USER,root,0,KEY_ENUMERATE_SUB_KEYS|KEY_QUERY_VALUE,&parent);
 if(rc==ERROR_FILE_NOT_FOUND||rc==ERROR_PATH_NOT_FOUND)return TRUE;
 if(rc!=ERROR_SUCCESS)return FALSE;
 DWORD index=0;
 for(;;){
  wchar_t key[256],image[2048];DWORD len=_countof(key),cb=sizeof(image);
  rc=RegEnumKeyExW(parent,index,key,&len,nullptr,nullptr,nullptr,nullptr);
  if(rc!=ERROR_SUCCESS)break;
  if(RegGetValueW(parent,key,L"ExecutablePath",RRF_RT_REG_SZ,nullptr,image,&cb)==ERROR_SUCCESS&&
     !_wcsicmp(image,expected)){
   rc=RegDeleteKeyW(parent,key);
   if(rc!=ERROR_SUCCESS)break;
  }else ++index;
 }
 RegCloseKey(parent);return rc==ERROR_NO_MORE_ITEMS;
}
API HWND make_window(LPCWSTR cls,WNDPROC proc,HMENU menu){
 auto instance=GetModuleHandleW(nullptr);
 normal=LoadIconW(instance,MAKEINTRESOURCEW(101));marked=LoadIconW(instance,MAKEINTRESOURCEW(102));
 WNDCLASSW wc{};wc.hInstance=instance;wc.lpfnWndProc=proc;wc.lpszClassName=cls;wc.hIcon=normal;
 wc.hCursor=LoadCursorW(nullptr,IDC_ARROW);wc.hbrBackground=GetSysColorBrush(COLOR_WINDOW);
 if(!RegisterClassW(&wc))return nullptr;
 RECT a{};SystemParametersInfoW(SPI_GETWORKAREA,0,&a,0);
 int width=min(a.right-a.left,MulDiv(1060,GetDpiForSystem(),96));
 int height=min(a.bottom-a.top,MulDiv(760,GetDpiForSystem(),96));
 auto h=CreateWindowExW(0,cls,L"Zeph Companion — Opening Zeph…",WS_OVERLAPPEDWINDOW|WS_CLIPCHILDREN,
  (a.right+a.left-width)/2,(a.bottom+a.top-height)/2,width,height,nullptr,menu,instance,nullptr);
 style_frame(h);return h;
}
API void message_loop(){
 MSG m{};while(GetMessageW(&m,nullptr,0,0)>0){if(permission_ui::prompt&&IsDialogMessageW(permission_ui::prompt,&m))continue;TranslateMessage(&m);DispatchMessageW(&m);}
}
// Use the whole small icon for digits. The tooltip retains the full count.
static HICON badge(int count){
 constexpr int side=64;
 BITMAPINFO info{};auto& hdr=info.bmiHeader;hdr.biSize=sizeof(hdr);
 hdr.biWidth=side;hdr.biHeight=-side;hdr.biPlanes=1;hdr.biBitCount=32;
 void* pixels=nullptr;HDC dc=CreateCompatibleDC(nullptr);
 if(!dc)return nullptr;
 auto color=CreateDIBSection(dc,&info,DIB_RGB_COLORS,&pixels,nullptr,0);
 BYTE empty[side*side/8]={};
 auto mask=CreateBitmap(side,side,1,1,empty);
 auto font=CreateFontW(count<10?-60:count<100?-46:-33,0,0,0,FW_BOLD,FALSE,FALSE,FALSE,
  DEFAULT_CHARSET,0,0,ANTIALIASED_QUALITY,0,L"Segoe UI");
 HICON icon=nullptr;
 if(color&&mask&&font){
  auto old=SelectObject(dc,color),oldFont=SelectObject(dc,font);
  RECT box{0,0,side,side};
  auto brush=CreateSolidBrush(RGB(181,12,57));FillRect(dc,&box,brush);DeleteObject(brush);
  SetBkMode(dc,TRANSPARENT);SetTextColor(dc,RGB(255,255,255));
  auto label=count>99?std::wstring(L"99+"):std::to_wstring(count);
  DrawTextW(dc,label.c_str(),-1,&box,DT_SINGLELINE|DT_CENTER|DT_VCENTER|DT_NOPREFIX);
  SelectObject(dc,oldFont);SelectObject(dc,old);GdiFlush();
  for(int y=0;y<side;++y)for(int x=0;x<side;++x){
   int dx=max(0,abs(2*x-63)-39),dy=max(0,abs(2*y-63)-39);
   auto& p=static_cast<DWORD*>(pixels)[y*side+x];
   p=dx*dx+dy*dy>576?0:p|0xff000000;
  }
  ICONINFO ii{TRUE,0,0,mask,color};icon=CreateIconIndirect(&ii);
 }
 DeleteObject(font);DeleteObject(mask);DeleteObject(color);DeleteDC(dc);return icon;
}
API BOOL tray(HWND w,int mode,int pending,LPCWSTR tip,LPCWSTR note){
 NOTIFYICONDATAW d{sizeof(d)};
 d.hWnd=w;d.uID=1;d.uFlags=NIF_MESSAGE|NIF_ICON|NIF_TIP;d.uCallbackMessage=WM_APP+2;
 auto numbered=pending&&mode!=2?badge(pending):nullptr;
 d.hIcon=numbered?numbered:pending?marked:normal;wcsncpy_s(d.szTip,tip,_TRUNCATE);
 if(note){d.uFlags|=NIF_INFO;d.dwInfoFlags=NIIF_USER|NIIF_LARGE_ICON|NIIF_RESPECT_QUIET_TIME;
 d.hBalloonIcon=normal;wcscpy_s(d.szInfoTitle,L"Zeph Companion");wcsncpy_s(d.szInfo,note,_TRUNCATE);}
 auto result=Shell_NotifyIconW(mode,&d);
 if(numbered)DestroyIcon(numbered);
 return result;
}
API void popup(HWND w,HMENU menu){
 POINT p;GetCursorPos(&p);SetForegroundWindow(w);
 TrackPopupMenu(menu,TPM_RIGHTBUTTON|TPM_BOTTOMALIGN,p.x,p.y,0,w,nullptr);PostMessageW(w,WM_NULL,0,0);
}
API void open_target(LPCWSTR file,LPCWSTR args){
 ShellExecuteW(nullptr,L"open",file,args,nullptr,SW_SHOWNORMAL);
}

