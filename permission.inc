API BOOL ask_download(HWND);
API void dismiss_download();
namespace download_request {
constexpr auto multiple=COREWEBVIEW2_PERMISSION_KIND_MULTIPLE_AUTOMATIC_DOWNLOADS;
ComPtr<ICoreWebView2PermissionRequestedEventArgs3> request;
ComPtr<ICoreWebView2Deferral> pending;
bool zeph_origin(LPCWSTR s){return s&&(!wcscmp(s,home)||!wcscmp(s,L"https://app.zeph.to"));}
bool active(){
 LPWSTR page=nullptr;
 if(web)web->get_Source(&page);
 bool ok=mainwin&&trusted(page);CoTaskMemFree(page);return ok;
}
// -1 dismiss once, 0 block, 1 allow, 2 use browser defaults.
void finish(int choice,bool once=false){
 auto args=std::move(request);auto wait=std::move(pending);
 if(!args||!wait)return;
 if(choice!=2){
  if(!active())choice=-1;
  if((!once&&choice>=0)||SUCCEEDED(args->put_SavesInProfile(FALSE)))
   args->put_State(choice==1?COREWEBVIEW2_PERMISSION_STATE_ALLOW:COREWEBVIEW2_PERMISSION_STATE_DENY);
 }
 wait->Complete();
}
void cancel(){
 dismiss_download();
 if(pending)finish(-1);
}
void install(){
 ComPtr<ICoreWebView2_13> view;ComPtr<ICoreWebView2Profile> base;ComPtr<ICoreWebView2Profile4> profile;
 if(FAILED(web.As(&view))||FAILED(view->get_Profile(&base))||FAILED(base.As(&profile)))return;
 EventRegistrationToken token{};
 web->add_PermissionRequested(Callback<ICoreWebView2PermissionRequestedEventHandler>(
  [profile](ICoreWebView2*,ICoreWebView2PermissionRequestedEventArgs* args)->H{
   COREWEBVIEW2_PERMISSION_KIND kind{};COREWEBVIEW2_PERMISSION_STATE state{};
   if(FAILED(args->get_PermissionKind(&kind))||kind!=multiple||FAILED(args->get_State(&state))||
      state!=COREWEBVIEW2_PERMISSION_STATE_DEFAULT||!active())return S_OK;
   LPWSTR uri=nullptr;args->get_Uri(&uri);bool valid=zeph_origin(uri);CoTaskMemFree(uri);
   ComPtr<ICoreWebView2PermissionRequestedEventArgs3> next;
   if(!valid||FAILED(args->QueryInterface(IID_PPV_ARGS(&next))))return S_OK;
   if(pending){
    if(SUCCEEDED(next->put_SavesInProfile(FALSE)))next->put_State(COREWEBVIEW2_PERMISSION_STATE_DENY);
    return S_OK;
   }
   if(FAILED(args->GetDeferral(&pending)))return S_OK;
   request=next;
   // Existing profile grants and blocks remain WebView2's responsibility.
   H hr=profile->GetNonDefaultPermissionSettings(Callback<ICoreWebView2GetNonDefaultPermissionSettingsCompletedHandler>(
    [next](H result,ICoreWebView2PermissionSettingCollectionView* settings)->H{
     if(request.Get()!=next.Get())return S_OK;
     UINT32 count=0;
     if(FAILED(result)||!settings||FAILED(settings->get_Count(&count))){finish(2);return S_OK;}
     for(UINT32 i=0;i<count;i++){
      ComPtr<ICoreWebView2PermissionSetting> setting;COREWEBVIEW2_PERMISSION_KIND k{};
      if(FAILED(settings->GetValueAtIndex(i,&setting))||FAILED(setting->get_PermissionKind(&k))){finish(2);return S_OK;}
      if(k!=multiple)continue;
      LPWSTR origin=nullptr;auto read=setting->get_PermissionOrigin(&origin);
      bool saved=zeph_origin(origin);CoTaskMemFree(origin);
      if(FAILED(read)||saved){finish(2);return S_OK;}
     }
     if(!active())finish(-1);
     // The trusted local preference is checked per request. The site cannot
     // enable it or turn a one-time decision into a saved browser permission.
     else if(prefs::on(L"auto"))finish(1,true);
     else if(!ask_download(mainwin))finish(2);
     return S_OK;
    }).Get());
   if(FAILED(hr))finish(2);
   return S_OK;
  }).Get(),&token);
}
}
API void answer_download(int choice){download_request::finish(choice);}

