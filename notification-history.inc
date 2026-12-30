// Owned by the desktop UI thread. Capture is independent of popup lifetime.
// Never accept panel commands or send history snapshots through the remote site.
#include "history-storage.inc"
namespace journal {
namespace panel {
 void close();
 void update();
 bool visible();
}
using prefs::on;
std::vector<Entry> entries; // oldest first
wstring owner,sessionDevice;
Bytes suspended;
unsigned epoch=1,captureRevision=1;
bool retryContext=false;
wstring pendingName;
unsigned revision(){return captureRevision;}
void invalidate(){
 ++captureRevision;pendingName.clear();
}
ULONGLONG serial=0;
bool dirty=false,storageError=false,purgePending=false,refresh=false;
unsigned generation(){return epoch;}
bool unlocked(){
 return mirror::registered&&!mirror::locked&&!mirror::paused&&mirror::unlocked();
}
ULONGLONG now(){
 FILETIME ft{};GetSystemTimeAsFileTime(&ft);
 auto ms=((ULONGLONG(ft.dwHighDateTime)<<32)|ft.dwLowDateTime)/10000-11644473600000ULL;
#ifdef QA
 extern ULONGLONG clockOffset;
 ms+=clockOffset;
#endif
 return ms;
}
#ifdef QA
ULONGLONG clockOffset=0;
#endif
bool saves(){return !owner.empty()&&on(L"historyRemember")&&on(L"history");}
bool included(const wstring& kind){
 if(kind==L"phone")return on(L"historyPhone");
 if(kind==L"files")return on(L"historyFiles");
 return kind==L"system"&&on(L"historySystem");
}
bool detailAllowed(const wstring& kind){
 if(kind==L"phone")return on(L"historyMessages")&&on(L"phonePreview")&&on(L"phone");
 return kind==L"files"&&on(L"historyNames")&&on(L"preview");
}
void markChanged(){dirty=true;refresh=true;}
void trim(){
 const auto time=now(),age=3600000ULL*_wtoi(prefs::opt.at(L"historyHours").c_str());
 const size_t limit=_wtoi(prefs::opt.at(L"historyLimit").c_str());
 auto end=std::remove_if(entries.begin(),entries.end(),[&](const Entry& e){
  return !included(e.kind)||(age&&time>=e.at&&time-e.at>=age);
 });
 if(end!=entries.end()){entries.erase(end,entries.end());markChanged();}
 if(entries.size()>limit){entries.erase(entries.begin(),entries.end()-limit);markChanged();}
 for(auto& e:entries)if(!e.detail.empty()&&!detailAllowed(e.kind)){
  e.detail.clear();markChanged();
 }
}
void purge(){
 purgePending=!store::purge();
 if(purgePending){storageError=true;prefs::msg(L"Windows could not delete the history file. Close any program using it. Zeph will retry.");}
}
void flush(){
 if(!dirty)return;
 dirty=false;
 if(!saves())return;
 if(entries.empty()){purge();storageError=purgePending;return;}
 Bytes data;
 if(!purgePending&&store::seal(owner,entries,data)&&store::write(data)){
  storageError=false;
 }else{
  // A stale file must not resurrect deleted entries or disabled previews.
  purge();storageError=true;refresh=true;
 }
}
void tick(){
 if(purgePending){purgePending=!store::purge();if(!purgePending){storageError=false;markChanged();}}
 if(!on(L"history"))return;
 if(panel::visible()&&!unlocked())panel::close();
 if(retryContext&&unlocked()){retryContext=false;++epoch;prefs::sync();}
 trim();flush();
 if(refresh){refresh=false;panel::update();}
}
void reset(){
 ++epoch;invalidate();retryContext=false;
 entries.clear();suspended.clear();owner.clear();sessionDevice.clear();
 dirty=storageError=false;
 purge();panel::close();
}
void suspend(){
 ++epoch;invalidate();retryContext=false;
 panel::close();
 trim();flush();
 // A session-only account may survive lock, but never as plaintext on disk.
 if(!purgePending&&!owner.empty()&&!entries.empty()&&(!saves()||storageError)){
  suspended.clear();
  store::seal(owner,entries,suspended);
 }
 owner.clear();sessionDevice.clear();entries.clear();dirty=false;
}
void changed(bool restrictStored){
 invalidate();
 if(!on(L"history")){reset();return;}
 // When the owner is unavailable we cannot safely rewrite a hidden snapshot.
 if(restrictStored&&owner.empty()){suspended.clear();purge();}
 else if(!on(L"historyRemember"))purge();
 trim();
 if(!owner.empty())markChanged();
 flush();panel::update();
}
void viewChanged(){refresh=true;}
void bind(const wstring& device,const wstring& identity){
 if(!on(L"history"))return;
 if(!unlocked()){retryContext=true;return;}
 retryContext=false;
 if(sessionDevice==device&&owner==identity)return;
 invalidate();
 if(!sessionDevice.empty()){
  // Invalidate async phone callbacks and prevent an old panel acting on
  // a different account. Never merge temporary entries into a verified store.
  mirror::reset();prefs::preview.clear();
  panel::close();
  if(sessionDevice!=device||(!owner.empty()&&!identity.empty())){
   suspended.clear();purge();
  }else if(!owner.empty())flush();
  entries.clear();dirty=false;
  prefs::sync();
 }
 owner=identity;sessionDevice=device;
 if(!owner.empty()){
  auto result=store::Result::empty;
  if(purgePending)suspended.clear();
  if(!suspended.empty()){
   result=store::unseal(suspended,owner,entries);
   suspended.clear();
  }else if(saves()&&!purgePending)result=store::load(owner,entries);
  if(result==store::Result::invalid||result==store::Result::changed){
   purge();storageError=storageError||result==store::Result::invalid;
  }
  if(!entries.empty())serial=(std::max)(serial,entries.back().id);
  trim();flush();
 }
 panel::update();
}
void context(const wstring& msg){
 const wstring prefix=L"history-context:"+std::to_wstring(epoch)+L":";
 if(!on(L"history")||msg.rfind(prefix,0)!=0||msg.size()>1050)return;
 auto sep=msg.find(L':',prefix.size());
 if(sep==wstring::npos)return;
 auto device=msg.substr(prefix.size(),sep-prefix.size()),user=msg.substr(sep+1);
 if(device.empty()){
  if(!sessionDevice.empty()){reset();mirror::reset();prefs::sync();}
  return;
 }
 if(!mirror::valid(device,480)||!mirror::valid(user,480)||
    user.find(L':')!=wstring::npos)return;
 journal::bind(device,user.empty()?L"":device+L":"+user);
}
void record(LPCWSTR kind,const wstring& title,const wstring& body,const wstring& detail){
 if(!on(L"history")||sessionDevice.empty()||!included(kind)||!unlocked())return;
 if(!mirror::valid(title,128)||title.empty()||!mirror::valid(body,384))return;
 auto time=now();
 serial=(std::max)(time,serial+1);
 Entry row{serial,time,true,kind,title,body,{}};
 if(detailAllowed(kind)&&mirror::valid(detail,260)){
  if(row.kind!=L"files"||detail.find_first_of(L"\\/:")==wstring::npos)row.detail=detail;
 }
 entries.push_back(std::move(row));markChanged();trim();
 // Coalesce bursts. The normal two-second maintenance tick flushes the
 // encrypted snapshot, and clean shutdown also drains it.
}
void preview(const wstring& name){
 pendingName=on(L"history")&&!sessionDevice.empty()&&detailAllowed(L"files")&&unlocked()?name:L"";
}
void incoming(int count){
 wstring name;name.swap(pendingName);
 if(count==0)record(L"files",L"New item",L"Open Zeph to view it.");
 else record(L"files",L"Files received",count==1?L"1 new file":std::to_wstring(count)+L" new files",name);
}
struct PanelStatus { const wchar_t* text; bool attention=true; };
PanelStatus status(){
 if(purgePending)return {L"History deletion pending. Close any program using the file. Zeph will retry."};
 if(!on(L"history"))return {L"Notification history is off."};
 if(storageError)return {L"History storage is unavailable. Recent changes may only last this session."};
 if(sessionDevice.empty())return {L"Waiting for the signed-in inbox. Saved history stays hidden."};
 if(owner.empty())return {L"Session only. Zeph could not confirm the account. Temporary entries clear when the account is confirmed."};
 if(!saves())return {L"Session only. History clears when you exit Zeph.",false};
 return {L"Saved on this PC for this account.",false};
}
void command(const wstring& cmd){
 if(!on(L"history")||!unlocked()||sessionDevice.empty())return;
 auto sep=cmd.find(L':');ULONGLONG id{};
 if(sep==wstring::npos||!mirror::number(cmd.substr(sep+1),id)||id>serial)return;
 const auto action=cmd.substr(0,sep);
 if(action==L"review"){
  for(auto& r:entries)if(r.id<=id)r.fresh=false;
 }else if(action==L"clear"||action==L"delete"){
  entries.erase(std::remove_if(entries.begin(),entries.end(),[&](const Entry& r){
   return action==L"clear"?r.id<=id:r.id==id;
  }),entries.end());
 }else return;
 markChanged();flush();panel::update();
}
}
API void history_tick(){journal::tick();}
