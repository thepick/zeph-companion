#include <set>
namespace prefs {
std::set<wstring> saving;
wstring folded(wstring s){if(!s.empty())CharLowerBuffW(s.data(),(DWORD)s.size());return s;}
bool reserve(const wstring& dir,const wstring& file,bool rename,wstring& dest){
 namespace fs=std::filesystem;
 if(file.empty()||file==L"."||file==L".."||file.find_first_of(L"\\/:*?\"<>|")!=wstring::npos||
    file.back()==L'.'||file.back()==L' '||!clean(file))return false;
 fs::path base(dir),name(file);
 DWORD a=GetFileAttributesW(dir.c_str());
 if(!safeFolder(dir)||!base.is_absolute()||a==INVALID_FILE_ATTRIBUTES||!(a&FILE_ATTRIBUTE_DIRECTORY))return false;
 for(int i=0;i<(rename?10000:1);i++){
  auto leaf=i?name.stem().wstring()+L" ("+std::to_wstring(i)+L")"+name.extension().wstring():file;
  dest=(base/leaf).wstring();
  if(GetFileAttributesW(dest.c_str())==INVALID_FILE_ATTRIBUTES){
   if(GetLastError()!=ERROR_FILE_NOT_FOUND)return false;
   if(saving.insert(folded(dest)).second)return true;
  }
 }
 return false;
}
void downloads(){
 ComPtr<ICoreWebView2_4> v;if(FAILED(web.As(&v)))return;
 EventRegistrationToken token{};
 v->add_DownloadStarting(Callback<ICoreWebView2DownloadStartingEventHandler>(
 [](ICoreWebView2* source,ICoreWebView2DownloadStartingEventArgs* a)->H{
  LPWSTR page=nullptr;source->get_Source(&page);bool ok=trusted(page);CoTaskMemFree(page);
  if(!ok){a->put_Cancel(TRUE);return S_OK;}
  ComPtr<ICoreWebView2DownloadOperation> op;
  LPWSTR path=nullptr;
  if(FAILED(a->get_DownloadOperation(&op))||FAILED(a->get_ResultFilePath(&path))||!path){
   a->put_Cancel(TRUE);return S_OK;
  }
  wstring file=std::filesystem::path(path).filename().wstring(),dir=folder(),dest;
  CoTaskMemFree(path);
  if(!reserve(dir,file,on(L"rename"),dest)){
   a->put_Cancel(TRUE);notice(L"Download skipped",L"Check the download folder or enable Rename duplicates.");return S_OK;
  }
  if(FAILED(a->put_ResultFilePath(dest.c_str()))){
   saving.erase(folded(dest));a->put_Cancel(TRUE);notice(L"Download failed",L"Choose another folder and try again.");return S_OK;
  }
  EventRegistrationToken state{};
  H hr=op->add_StateChanged(Callback<ICoreWebView2StateChangedEventHandler>(
   [dest,dir](ICoreWebView2DownloadOperation* op,IUnknown*)->H{
    COREWEBVIEW2_DOWNLOAD_STATE s;
    if(FAILED(op->get_State(&s))||s==COREWEBVIEW2_DOWNLOAD_STATE_IN_PROGRESS)return S_OK;
    if(!saving.erase(folded(dest))||!mainwin)return S_OK;
    if(s==COREWEBVIEW2_DOWNLOAD_STATE_COMPLETED){
     if(on(L"complete"))notice(L"Download complete",on(L"preview")?std::filesystem::path(dest).filename().wstring():L"Your file is ready.",false,on(L"preview"));
     if(on(L"openFolder")&&GetFileAttributesW(dir.c_str())!=INVALID_FILE_ATTRIBUTES){
      PIDLIST_ABSOLUTE item=nullptr;
      HRESULT shown=SHParseDisplayName(dest.c_str(),nullptr,&item,0,nullptr);
      if(SUCCEEDED(shown)&&item)shown=SHOpenFolderAndSelectItems(item,0,nullptr,0);
      CoTaskMemFree(item);
      if(FAILED(shown))ShellExecuteW(mainwin,L"explore",dir.c_str(),nullptr,nullptr,SW_SHOWNORMAL);
     }
    }else{
     COREWEBVIEW2_DOWNLOAD_INTERRUPT_REASON reason{};
     op->get_InterruptReason(&reason);
     notice(L"Download interrupted",reason==COREWEBVIEW2_DOWNLOAD_INTERRUPT_REASON_FILE_ACCESS_DENIED?
      L"Choose a folder you can write to in Settings > File transfers.":L"Check the download in Zeph.");
    }
    return S_OK;
   }).Get(),&state);
  if(FAILED(hr)){saving.erase(folded(dest));a->put_Cancel(TRUE);return S_OK;}
  // WebView2 can rename simultaneous downloads. Use the local preference,
  // never the filename, to control its duplicate Downloads window.
  if(on(L"auto"))a->put_Handled(TRUE);
  return S_OK;
 }).Get(),&token);
}
}
