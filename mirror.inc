// Included by bridge.cpp. The page identifies the banner. Windows owns consent,
// session safety, and display. A phone event can never perform an inbox action.
#include <wtsapi32.h>
#pragma comment(lib,"wtsapi32.lib")
#include <set>
API void dismiss_phone_notice(ULONGLONG id);

namespace mirror {
constexpr size_t appLimit=96,shortLimit=240,fullLimit=65536;
// "phone:post:", generation, ID, time, separators and final newline.
constexpr size_t postLimit=11+10+15+15+6+appLimit+shortLimit+fullLimit;
unsigned epoch=1;
ULONGLONG last=0;
std::set<ULONGLONG> pending;
bool registered=false,paused=false,locked=false;

// Keep Android keys in the page. Only a session-scoped serial crosses back.
void acknowledge(ULONGLONG id,bool open){
 if(web&&id)web->PostWebMessageAsJson(prefs::json({{L"phoneGeneration",std::to_wstring(epoch)},
        {open?L"phoneActive":L"phoneClosed",std::to_wstring(id)}}).c_str());
}
void reset(){
 pending.clear();
 dismiss_phone_notice(0);
 ++epoch;
 last=0;
}
unsigned generation(){return epoch;}
bool enabled(){
 return registered&&!paused&&!locked&&prefs::on(L"phone")&&prefs::on(L"alerts");
}
void start(){
 registered=WTSRegisterSessionNotification(mainwin,NOTIFY_FOR_THIS_SESSION)!=FALSE;
}
void stop(){
 reset();
 if(registered)WTSUnRegisterSessionNotification(mainwin);
 registered=false;
}
bool unlocked(){
 LPWSTR data=nullptr;DWORD size=0;
 if(!WTSQuerySessionInformationW(WTS_CURRENT_SERVER_HANDLE,WTS_CURRENT_SESSION,WTSSessionInfoEx,&data,&size))return false;
 auto info=reinterpret_cast<WTSINFOEXW*>(data);
 bool ok=info&&size>=sizeof(WTSINFOEXW)&&info->Level==1&&
  info->Data.WTSInfoExLevel1.SessionState==WTSActive&&
  info->Data.WTSInfoExLevel1.SessionFlags==WTS_SESSIONSTATE_UNLOCK;
 WTSFreeMemory(data);
 return ok;
}
bool valid(const wstring& s,size_t limit,bool multiline=false){
 if(s.size()>limit)return false;
 for(size_t i=0;i<s.size();++i){
  auto c=s[i];
  if(multiline&&c==L'\n')continue;
  if(c<32||(c>=127&&c<=159)||(c>=0x2028&&c<=0x202e)||(c>=0x2066&&c<=0x2069)||IS_LOW_SURROGATE(c))return false;
  if(IS_HIGH_SURROGATE(c)&&(++i==s.size()||!IS_LOW_SURROGATE(s[i])))return false;
 }
 return true;
}
bool fresh(ULONGLONG sent){
 FILETIME ft{};GetSystemTimeAsFileTime(&ft);
 const auto now=((ULONGLONG(ft.dwHighDateTime)<<32)|ft.dwLowDateTime)/10000-11644473600000ULL;
 return sent<=now+100&&now<=sent+4000;
}
bool background(){
 auto h=GetForegroundWindow();
 return !h||GetAncestor(h,GA_ROOTOWNER)!=mainwin;
}
bool inbox(LPCWSTR page){
 if(!trusted(page))return false;
 wchar_t next=page[_countof(home)-1];
 return !next||next==L'?'||next==L'#';
}
void post(ULONGLONG id,ULONGLONG sent,const wstring& app,const wstring& line,const wstring& full){
 if(!enabled()||!background()||!fresh(sent)||!unlocked()||id<=last||
    app.empty()||!valid(app,appLimit)||!valid(line,shortLimit)||!valid(full,fullLimit,true)||
    ((!line.empty()||!full.empty())&&!prefs::on(L"phonePreview")))return;
 if(pending.size()>=128)return;
 last=id;
 pending.insert(id);
 auto session=epoch;
 // Recheck the effective permission in the top-level document asynchronously.
 // No permission prompt or profile write. Reject missing APIs and stale callbacks.
 auto hr=web->ExecuteScript(L"location.pathname==='/' && window.Notification?.permission==='denied'",
   Callback<ICoreWebView2ExecuteScriptCompletedHandler>(
  [session,id,sent,app,line,full,capture=journal::revision()](H result,LPCWSTR resultJson)->H{
   if(session!=epoch||!pending.erase(id))return S_OK;
   if(FAILED(result)||!resultJson||wcscmp(resultJson,L"true")||!web||!enabled()||!fresh(sent)||!background()||!unlocked())return S_OK;
   LPWSTR page=nullptr;
   bool same=SUCCEEDED(web->get_Source(&page))&&inbox(page);
   CoTaskMemFree(page);
   if(!same||((!line.empty()||!full.empty())&&!prefs::on(L"phonePreview")))return S_OK;
   if(prefs::phoneNotice(app,line,false,id,capture==journal::revision(),full))acknowledge(id,true);
   return S_OK;
  }).Get());
 if(FAILED(hr))pending.erase(id);
}
bool number(const wstring& s,ULONGLONG& n){
 if(s.empty()||s.size()>15||s.find_first_not_of(L"0123456789")!=wstring::npos)return false;
 n=_wcstoui64(s.c_str(),nullptr,10);
 return n&&s==std::to_wstring(n);
}
void receive(LPCWSTR msg,LPCWSTR page){
 // Bound before copying. The extra tab and multiline field are popup-only.
 if(wcsnlen(msg,postLimit+1)>postLimit)return;
 std::wistringstream input(msg);
 wstring field,action;
 std::getline(input,field,L':');
 if(!std::getline(input,action,L':')||!std::getline(input,field,L':')||field!=std::to_wstring(epoch))return;
 if(action==L"reset"&&input.eof()){reset();prefs::sync();return;}
 ULONGLONG id{},sent{};
 if(!std::getline(input,field,L':')||!number(field,id))return;
 if(action==L"close"&&input.eof()){
  pending.erase(id);
  dismiss_phone_notice(id);
  return;
 }
 if(action!=L"post"||!inbox(page)||!std::getline(input,field,L':')||!number(field,sent))return;
 wstring app,line;
 if(!std::getline(input,app,L'\t')||!std::getline(input,line,L'\0')||line.empty()||line.back()!=L'\n')return;
 line.pop_back();
 wstring full;
 auto split=line.find(L'\t');
 if(split!=wstring::npos){full=line.substr(split+1);line.resize(split);}
 post(id,sent,app,line,full);
}
}

API void phone_notice_closed(ULONGLONG id){mirror::acknowledge(id,false);}
API void phone_session(UINT message,WPARAM kind){
 if(message==WM_WTSSESSION_CHANGE){
  if(kind==WTS_SESSION_LOCK)mirror::locked=true;
  if(kind==WTS_SESSION_UNLOCK)mirror::locked=false;
 }
 if(message==WM_POWERBROADCAST){
  if(kind!=PBT_APMSUSPEND&&kind!=PBT_APMRESUMEAUTOMATIC&&kind!=PBT_APMRESUMESUSPEND)return;
  mirror::paused=kind==PBT_APMSUSPEND;
 }
 journal::suspend();
 mirror::reset();
 if(web)prefs::sync();
}
