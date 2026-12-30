#include <map>
#include <vector>
#include <algorithm>
#include <fstream>
#include <filesystem>
#include <sstream>
#include "notice-time.h"
#include "version.h"
extern "C" int pref_command(int id,int value);
extern "C" int save_options(const void* bytes,size_t length);
extern "C" int notice_monitors();
extern "C" BOOL display_notice(HWND,LPCWSTR,LPCWSTR,int,int,int,int,int,BOOL);
extern "C" BOOL display_phone_notice(HWND,LPCWSTR,LPCWSTR,int,int,int,int,ULONGLONG);
API void style_frame(HWND);
API void refresh_notice(BOOL alerts,BOOL preview);
namespace mirror { void reset(); unsigned generation(); bool enabled(); }
namespace journal {
 void open();
 void changed(bool restrictStored=false);
 unsigned revision();
 void preview(const wstring& name);
 void reset();
 void suspend();
 void viewChanged();
 unsigned generation();
 void record(LPCWSTR kind,const wstring& title,const wstring& body,const wstring& detail=L"");
}
namespace prefs {
using Values=std::map<wstring,wstring>;
#include "history-settings.inc"
const Values defaults=[]{
 Values values={
 {L"phone",L"0"},{L"phonePreview",L"0"},{L"phoneSeconds",L"5"},
 {L"updates",L"1"},{L"weekly",L"0"},{L"theme",L"0"},{L"close",L"1"},{L"front",L"1"},{L"alerts",L"1"},{L"sound",L"0"},
 {L"fullscreen",L"0"},{L"preview",L"0"},{L"badge",L"1"},{L"disconnect",L"1"},
 {L"seconds",L"5"},{L"monitor",L"0"},{L"corner",L"0"},{L"folder",L""},
 {L"feedImages",L"1"},{L"auto",L"0"},{L"openFolder",L"0"},{L"rename",L"1"},{L"recipient",L""},
 {L"remember",L"0"},{L"last",L""},{L"highlight",L"1"},{L"complete",L"1"}
 };
 addHistoryDefaults(values);return values;
}();
Values opt=defaults;
wstring html,device,preview,lastStatus=L"Connecting",installRoot;
std::vector<wstring> devices;
HWND wnd=nullptr;
ComPtr<ICoreWebView2Controller> panel;
ComPtr<ICoreWebView2> ui;
ComPtr<ICoreWebView2Environment> environment;
bool ready=false,online=false,opening=false;
bool on(const wstring& key){return opt.at(key)==L"1";}
bool dark(){
 if(opt.at(L"theme")!=L"0")return opt.at(L"theme")==L"2";
 DWORD v=1,size=sizeof(v);
 RegGetValueW(HKEY_CURRENT_USER,L"Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize",L"AppsUseLightTheme",RRF_RT_REG_DWORD,nullptr,&v,&size);
 return !v;
}
bool clean(const wstring& s){return s.find_first_of(L"\r\n\t")==wstring::npos&&s.find(L'\0')==wstring::npos;}
bool valid(const wstring& k,const wstring& v){
 if(!defaults.count(k)||!clean(v))return false;
 if(k.rfind(L"history",0)==0)return validHistoryChoice(k,v);
 if(k==L"recipient"||k==L"last")return v.size()<=120;
 if(k==L"folder")return v.empty()||(v.size()<2048&&v.size()>2&&v[1]==L':'&&v[2]==L'\\');
 if(k==L"theme")return v==L"0"||v==L"1"||v==L"2";
 if(k==L"seconds"||k==L"phoneSeconds")return notice_time::valid(v);
 if(k==L"monitor")return v.size()<=2&&std::to_wstring(_wtoi(v.c_str()))==v&&_wtoi(v.c_str())>=0;
 if(k==L"corner")return v.size()==1&&v[0]>=L'0'&&v[0]<=L'3';
 return v==L"0"||v==L"1";
}
bool persist(){
 wstring data;
 for(auto& kv:opt)data+=kv.first+L"="+kv.second+L"\n";
 return save_options(data.data(),data.size()*sizeof(wchar_t))!=0;
}
void load(LPCWSTR path,LPCWSTR page){
 html=page;
 installRoot=std::filesystem::path(path).parent_path().wstring();
 std::ifstream f(std::filesystem::path(path),std::ios::binary|std::ios::ate);
 if(!f)return;
 auto n=(int64_t)f.tellg();if(n<=0||n>32768||n%2)return;
 wstring data(n/2,0);if(!f.seekg(0).read((char*)data.data(),n))return;
 std::wistringstream stream(data);
 wstring line;bool hasPhoneTime=false;
 while(std::getline(stream,line)){
  auto p=line.find(L'=');
  if(line.substr(0,p)==L"phoneSeconds")hasPhoneTime=true;
  if(p!=wstring::npos&&valid(line.substr(0,p),line.substr(p+1)))opt[line.substr(0,p)]=line.substr(p+1);
 }
 // Derive the old effective time once, before either setting can change.
 restrictHistory(opt);
 if(!hasPhoneTime)opt[L"phoneSeconds"]=notice_time::legacy_phone(opt.at(L"seconds"));
}
wstring quote(const wstring& s){
 wstring t=L"\"";
 for(auto c:s){if(c==L'\n'){t+=L"\\n";continue;}if(c==L'"'||c==L'\\')t+=L'\\';t+=c<32?L' ':c;}
 return t+L"\"";
}
wstring json(const Values& v){
 wstring out=L"{";
 for(auto& p:v){if(out.size()>1)out+=L",";out+=quote(p.first)+L":"+quote(p.second);}
 return out+L"}";
}
wstring folder(){
 if(!opt[L"folder"].empty())return opt[L"folder"];
 PWSTR path=nullptr;SHGetKnownFolderPath(FOLDERID_Downloads,0,nullptr,&path);
 wstring s=path?path:L"";CoTaskMemFree(path);return s;
}
void msg(const wstring& s){if(ready&&ui)ui->PostWebMessageAsJson(json({{L"msg",s}}).c_str());}
wstring updateText,updateNotes;
unsigned long long checkedAt=0,checkDue=0;
bool retryCheck=false,scheduleUnsaved=false;
bool checking=false,updateAvailable=false;
bool showAddon=false,showHistorySettings=false;
void failedSave(const wstring& key){
 if(ready&&ui)ui->PostWebMessageAsJson(json({{L"failed",key}}).c_str());
}
void snapshot(bool saved=false){
 if(!ready||!ui)return;
 Values data=opt;
 data[L"checkedAt"]=std::to_wstring(checkedAt);
 data[L"checkDue"]=std::to_wstring(checkDue);
 data[L"retryCheck"]=retryCheck?L"1":L"0";
 data[L"scheduleUnsaved"]=scheduleUnsaved?L"1":L"0";
 data[L"updateNotes"]=updateNotes;
 data[L"updateText"]=updateText;data[L"checking"]=checking?L"1":L"0";
 data[L"updateAvailable"]=updateAvailable?L"1":L"0";
 if(showHistorySettings){data[L"showHistorySettings"]=L"1";showHistorySettings=false;}
 if(showAddon){data[L"showAddon"]=L"1";showAddon=false;}
 data[L"start"]=pref_command(1,-1)?L"1":L"0";
 data[L"open"]=pref_command(2,-1)?L"1":L"0";
 data[L"menu"]=pref_command(3,-1)?L"1":L"0";
 data[L"device"]=device;data[L"status"]=lastStatus;data[L"online"]=online?L"1":L"0";
 data[L"dark"]=dark()?L"1":L"0";data[L"folder"]=folder();
 data[L"screens"]=std::to_wstring(notice_monitors());
 if(_wtoi(data[L"monitor"].c_str())>notice_monitors())data[L"monitor"]=L"0";
 data[L"version"]=L"" BUILD_VERSION;
 wstring s=json(data);s.pop_back();s+=L",\"devices\":[";
 for(size_t i=0;i<devices.size();i++){if(i)s+=L",";s+=quote(devices[i]);}
 s+=saved?L"],\"saved\":true}":L"]}";
 ui->PostWebMessageAsJson(s.c_str());
}
void sync(){
 style_frame(mainwin);style_frame(wnd);journal::viewChanged();
 if(!on(L"preview")||!on(L"alerts"))preview.clear();
 refresh_notice(on(L"alerts"),on(L"preview"));
 if(!web)return;
 Values data{{L"zephPrefs",L"1"},{L"dark",dark()?L"1":L"0"}};
 if(on(L"history"))data[L"historyGeneration"]=std::to_wstring(journal::generation());
 data[L"phoneGeneration"]=std::to_wstring(mirror::generation());
 data[L"phone"]=mirror::enabled()?L"1":L"0";
 data[L"phonePreview"]=mirror::enabled()?opt[L"phonePreview"]:L"0";
 for(auto k:{L"highlight",L"feedImages",L"auto",L"recipient",L"remember",L"last",L"preview",L"complete"})data[k]=opt[k];
 web->PostWebMessageAsJson(json(data).c_str());
}
void changed(bool saved=true){sync();snapshot(saved);event(16);}
// A write failure must not restore previews that were just turned off.
void phoneOffForSession(){
 opt[L"phone"]=opt[L"phonePreview"]=L"0";
 restrictHistory(opt);journal::changed(true);mirror::reset();sync();snapshot();
 msg(L"Could not save settings. Phone alerts are off for this session. Your previous choice may return after restart.");
}
void set(const wstring& key,const wstring& val){
 if(!valid(key,val)){snapshot();failedSave(key);return;}
 auto old=opt;
 opt[key]=val;
 restrictHistory(opt);
 if(key==L"remember"&&val==L"0")opt[L"last"]=L"";
 const bool privacy=key==L"phone"||key==L"phonePreview"||key==L"alerts";
 if(!persist()){
  opt=old;
  if(val==L"0"&&key!=L"historyHours"&&(key.rfind(L"history",0)==0||key==L"preview")&&on(L"history")){
   opt[L"history"]=L"0";restrictHistory(opt);journal::reset();sync();snapshot();
   msg(L"Could not save settings. History was cleared and is off for this session. Check your settings after restarting.");return;
  }
  if(privacy&&val==L"0"&&on(L"phone")){phoneOffForSession();return;}
  snapshot();failedSave(key);return;
 }
 if(key.rfind(L"history",0)==0||privacy||key==L"preview"){
  bool tighten=false;
  for(auto k:{L"historyMessages",L"historyNames",L"historyPhone",L"historyFiles",L"historySystem"})
   if(old.at(k)==L"1"&&!on(k))tighten=true;
  journal::changed(tighten);
 }
 if(privacy)mirror::reset();
 if(key==L"updates")pref_command(12,on(L"updates"));
 if(key==L"weekly")pref_command(14,0);
 changed();
}
int noticeScreen(){
 int monitor=_wtoi(opt[L"monitor"].c_str());
 return monitor>notice_monitors()?0:monitor;
}
bool phoneNotice(const wstring& app,const wstring& line,bool test=false,ULONGLONG id=0,bool capture=true,const wstring& full=L""){
 if(!test&&capture)journal::record(L"phone",app,L"Phone notification",line);
 return display_phone_notice(mainwin,app.c_str(),(full.empty()?line:full).c_str(),_wtoi(opt.at(L"phoneSeconds").c_str()),
   noticeScreen(),on(L"sound"),test?2:on(L"fullscreen"),id)!=0;
}
bool notice(const wstring& title,const wstring& text,bool test=false,bool filename=false,LPCWSTR kind=L"files"){
 if(!test&&kind)journal::record(kind,title,filename?L"Your file is ready.":text,filename?text:L"");
 if(!test&&!on(L"alerts"))return true;
 return display_notice(mainwin,title.c_str(),text.c_str(),_wtoi(opt.at(L"seconds").c_str()),noticeScreen(),
    _wtoi(opt[L"corner"].c_str()),on(L"sound"),test?2:on(L"fullscreen"),filename)!=0;
}
void alert(LPCWSTR text){
 const bool named=on(L"preview")&&!preview.empty()&&wstring(text).find(L"new file")!=wstring::npos;
 if(named)notice(text,preview,false,true,nullptr);
 else notice(L"Zeph Companion",text,false,false,nullptr);
 preview.clear();
}
void connection(LPCWSTR label){
 wstring s(label);
 bool disconnected=s==L"Offline"||s==L"Sign in to receive alerts"||s.find(L"Couldn’t connect")!=wstring::npos;
 if(disconnected&&(online||(lastStatus==L"Connecting"&&!IsWindowVisible(mainwin)))&&on(L"disconnect"))notice(L"Zeph disconnected",s==L"Sign in to receive alerts"?L"Open Zeph to sign in again.":L"Check your connection and reconnect to Zeph.",false,false,L"system");
 if(disconnected){online=false;lastStatus=s==L"Sign in to receive alerts"?L"Signed out":L"Offline";}
 if(s==L"Inbox open"||s==L"Draft or dialog open"){online=true;lastStatus=L"Connected";}
 if(s==L"Sign in to receive alerts"){device.clear();devices.clear();preview.clear();}
 snapshot();
}
void clearCache(){
 ComPtr<ICoreWebView2_13> v;ComPtr<ICoreWebView2Profile> profile;ComPtr<ICoreWebView2Profile2> p;
 if(!web||FAILED(web.As(&v))||FAILED(v->get_Profile(&profile))||FAILED(profile.As(&p))||
 FAILED(p->ClearBrowsingData(COREWEBVIEW2_BROWSING_DATA_KINDS_DISK_CACHE,
 Callback<ICoreWebView2ClearBrowsingDataCompletedHandler>([](H hr)->H{
  msg(SUCCEEDED(hr)?L"Cached files cleared. Your sign-in is unchanged.":L"Could not clear cached files.");return S_OK;
 }).Get())))msg(L"Your WebView2 runtime could not clear the cache.");
}
bool safeFolder(const wstring& path){
 namespace fs=std::filesystem;
 if(path.empty()||!valid(L"folder",path)||GetDriveTypeW(path.substr(0,3).c_str())==DRIVE_REMOTE)return false;
 std::error_code ec;
 auto base=fs::canonical(installRoot,ec);if(ec)return false;
 auto dir=fs::canonical(path,ec);if(ec)return false;
 for(;;){
  if(!_wcsicmp(dir.c_str(),base.c_str()))return false;
  if(dir==dir.root_path())return true;
  dir=dir.parent_path();
 }
}
void browse(){
 ComPtr<IFileOpenDialog> dlg;ComPtr<IShellItem> item;
 if(FAILED(CoCreateInstance(CLSID_FileOpenDialog,nullptr,CLSCTX_INPROC_SERVER,IID_PPV_ARGS(&dlg)))){msg(L"Could not open the Windows folder picker.");return;}
 dlg->SetOptions(FOS_PICKFOLDERS|FOS_FORCEFILESYSTEM|FOS_PATHMUSTEXIST|FOS_NOCHANGEDIR);
 dlg->SetTitle(L"Choose a folder for Zeph downloads");
 if(SUCCEEDED(SHCreateItemFromParsingName(folder().c_str(),nullptr,IID_PPV_ARGS(&item))))dlg->SetFolder(item.Get());
 item.Reset();
 if(FAILED(dlg->Show(wnd))||FAILED(dlg->GetResult(&item)))return;
 PWSTR path=nullptr;
 if(FAILED(item->GetDisplayName(SIGDN_FILESYSPATH,&path)))return;
 wstring value=path;CoTaskMemFree(path);
 if(!safeFolder(value))msg(L"Choose a local folder outside the Zeph installation.");
 else set(L"folder",value);
}
bool available(const wstring& v){return std::count(devices.begin(),devices.end(),v)==1;}
void action(const wstring& s){
 if(s==L"ready"){ready=true;snapshot();return;}
 if(s.rfind(L"set:",0)==0){
  auto p=s.find(L':',4);if(p==wstring::npos)return;
  auto key=s.substr(4,p-4),value=s.substr(p+1);
  int id=key==L"start"?1:key==L"open"?2:key==L"menu"?3:0;
  if(id&&(value==L"0"||value==L"1")){bool ok=pref_command(id,value==L"1")==1;snapshot(ok);if(!ok)failedSave(key);return;}
  if(key==L"folder"||key==L"last"||(key==L"recipient"&&!value.empty()&&!available(value))){snapshot();failedSave(key);return;}
  set(key,value);return;
 }
 if(s==L"action:close")ShowWindow(wnd,SW_HIDE);
 else if(s==L"action:history")journal::open();
 else if(s==L"action:checkUpdate")pref_command(11,0);
 else if(s==L"action:installUpdate"&&updateAvailable&&IsWindowVisible(wnd))pref_command(13,0);
 else if(s==L"action:folder")browse();
 else if(s==L"action:cache")clearCache();
 else if(s==L"action:testPhone"){
  if(!phoneNotice(L"Sample app",L"Test phone notification",true))msg(L"Windows could not show this phone notification.");
 }
 else if(s==L"action:test"){if(!notice(L"Zeph Companion",L"Test notification · Nothing was sent.",true))msg(L"Windows could not show this notification.");}
 else if(s==L"action:clear"){if(pref_command(4,0))msg(L"Unread count cleared.");}
 else if(s==L"action:repair"){msg(L"Checking the Explorer command…");if(pref_command(5,0))msg(L"Send to Zeph is enabled.");snapshot();}
 else if(s==L"action:reset"){
  if(MessageBoxW(wnd,L"Restore the default settings for this PC and clear notification history? Your sign-in, files and browser extensions will stay in place.",L"Reset Zeph Companion settings",MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2)==IDYES){
   auto old=opt;opt=defaults;
   journal::reset();
   if(!persist()){
    opt=old;opt[L"history"]=L"0";restrictHistory(opt);
    if(on(L"phone")){phoneOffForSession();return;}
    sync();snapshot();msg(L"Could not save defaults. History is off for this session.");return;
   }
   mirror::reset();
   if(old[L"updates"]!=opt[L"updates"])pref_command(12,on(L"updates"));
   else if(old[L"weekly"]!=opt[L"weekly"])pref_command(14,0);
   bool windowsOk=pref_command(6,0)!=0;
   // Only a persisted reset supersedes unsaved duration edits in Settings.
   if(ready&&ui)ui->PostWebMessageAsJson(L"{\"defaultsRestored\":true}");
   changed(false);
   msg(windowsOk?L"Default settings restored.":L"Could not reset all Windows options. App defaults were saved. Check General.");
  }
 }
 else if(s==L"action:zen")pref_command(7,0);
 else if(s==L"action:firefox")pref_command(8,0);
 else if(s==L"action:pair")pref_command(9,0);
 else if(s==L"action:device"||s==L"action:reconnect"){
  if(pref_command(10,0)){
   ShowWindow(wnd,SW_HIDE);
   web->Navigate(s==L"action:device"?L"https://app.zeph.to/settings/devices":home);
   PostMessageW(mainwin,WM_APP+3,0,0);
  }
 }
}
// The remote site can supply descriptive labels and events, never a settings command or a path.
bool site(const wstring& s){
 if(s==L"prefs-ready"){sync();return true;}
 if(s==L"upload-done"){if(on(L"complete"))notice(L"Transfer complete",L"Zeph finished your upload.");return true;}
 if(s==L"auto-missed"){if(on(L"auto"))notice(L"Check your Zeph inbox",L"Download this transfer manually.");return true;}
 if(s.rfind(L"preview:",0)==0){preview=on(L"alerts")&&on(L"preview")&&s.size()<=168?s.substr(8):L"";journal::preview(preview);return true;}
 if(s.rfind(L"devices:",0)==0&&s.size()<8192){
  std::wistringstream input(s.substr(8));wstring name;std::vector<wstring> next;
  if(!std::getline(input,name)||!valid(L"recipient",name))return true;
  device=name;
  while(std::getline(input,name))if(!name.empty()&&valid(L"recipient",name))next.push_back(name);
  devices.clear();for(auto& n:next)if(std::count(next.begin(),next.end(),n)==1)devices.push_back(n);
  snapshot();return true;
 }
 if(s.rfind(L"chosen:",0)==0){
  auto v=s.substr(7);
  if(on(L"remember")&&(v.empty()||available(v))&&v!=opt[L"last"])set(L"last",v);
  return true;
 }
 return false;
}
}
API BOOL app_dark(){return prefs::dark();}
API void init_options(LPCWSTR path,LPCWSTR page){prefs::load(path,page);}
API int option_enabled(int id){return prefs::on(id==1?L"close":id==2?L"front":L"badge");}
API void show_alert(LPCWSTR text){prefs::alert(text);}
API BOOL test_alert(){return prefs::notice(L"Zeph Companion",L"Test notification · Nothing was sent.",true);}
API void connection_status(LPCWSTR text){prefs::connection(text);}
API void refresh_options(){prefs::sync();prefs::snapshot();}

API BOOL update_weekly(){return prefs::on(L"weekly");}
API void update_timing(unsigned long long checked,unsigned long long due,BOOL retry,BOOL unsaved){
 prefs::scheduleUnsaved=unsaved;
 prefs::checkedAt=checked;prefs::checkDue=due;prefs::retryCheck=retry;
}
API BOOL update_enabled(){return prefs::on(L"updates");}
API void update_status(LPCWSTR text,BOOL checking,BOOL available,LPCWSTR notes){
 prefs::updateNotes=notes;
 prefs::updateAvailable=available;
 prefs::updateText=text;prefs::checking=checking;prefs::snapshot();
}
