// No live receiver. Substitute the existing local drop implementation for COM activation.
#include <shlobj.h>
#include <wrl.h>
#include <cassert>
#include <cstdio>
#include "selection.cpp"
#include <shlwapi.h>
std::wstring testLocal;
HRESULT testFolder(REFKNOWNFOLDERID id,DWORD flags,HANDLE token,PWSTR* out){
 assert(id==FOLDERID_LocalAppData && (flags&KF_FLAG_NO_PACKAGE_REDIRECTION) && !token);
 return SHStrDupW(testLocal.c_str(),out);
}
HRESULT intercept(REFCLSID id,IUnknown*,DWORD context,REFIID iid,void** out){
 assert(id==targetId && context==CLSCTX_LOCAL_SERVER);
 return Make<Target>()->QueryInterface(iid,out);
}
// A clean build runner has no desktop registration. Model both states without touching HKCU.
bool registered=false;
LSTATUS testRegistration(HKEY hive,LPCWSTR key,LPCWSTR name,DWORD flags,LPDWORD,LPVOID,LPDWORD){
 assert(hive==HKEY_CURRENT_USER && !name && flags==RRF_RT_REG_SZ);
 assert(!wcscmp(key,LR"(Software\Classes\CLSID\{0abc4f43-32bb-4479-a97a-f8b5f4618022}\LocalServer32)"));
 return registered?ERROR_SUCCESS:ERROR_FILE_NOT_FOUND;
}
#define RegGetValueW testRegistration
#define CoCreateInstance intercept
#define SHGetKnownFolderPath testFolder
#include "menu.cpp"
#undef SHGetKnownFolderPath
#undef CoCreateInstance
#undef RegGetValueW

int wmain(int argc,wchar_t** argv){
 assert(argc==7 && SUCCEEDED(CoInitializeEx(nullptr,COINIT_APARTMENTTHREADED)));
 {
  PIDLIST_ABSOLUTE p[6]{};
  for(int i=0;i<6;i++)assert(SUCCEEDED(SHParseDisplayName(argv[i+1],nullptr,&p[i],0,nullptr)));
  Module<InProc>::GetModule();
  auto cmd=Make<Command>();
  auto icon=[&](){
   PWSTR value=nullptr;
   assert(cmd->GetIcon(nullptr,&value)==S_OK && value);
   std::wstring text(value);
   CoTaskMemFree(value);
   return text;
  };
  assert(cmd->GetIcon(nullptr,nullptr)==E_POINTER);
  testLocal=LR"(\\invalid.example\share)";
  WCHAR module[MAX_PATH];
  assert(GetModuleFileNameW(nullptr,module,MAX_PATH));
  const auto fallback=std::wstring(module)+L",-101";
  assert(icon()==fallback);
  testLocal=std::wstring(argv[1]).substr(0,std::wstring(argv[1]).find_last_of(L'\\'));
  auto app=testLocal+LR"(\Programs\Zeph Companion Desktop\Zeph.exe)";
  assert(icon()==fallback);
  assert(CreateDirectoryW((testLocal+L"\\Programs").c_str(),nullptr));
  assert(CreateDirectoryW((testLocal+L"\\Programs\\Zeph Companion Desktop").c_str(),nullptr));
  assert(CopyFileW(module,app.c_str(),TRUE));
  assert(icon()==app+L",-101");
  assert(DeleteFileW(app.c_str()) && icon()==fallback);
  puts("Passed: desktop icon lookup, missing app and UNC fallback.");
  for(UINT n:{1u,5u,6u}){
   ComPtr<IShellItemArray> items;
   assert(SUCCEEDED(SHCreateShellItemArrayFromIDLists(n,(PCIDLIST_ABSOLUTE*)p,&items)));
   EXPCMDSTATE state;
   registered=false;
   assert(SUCCEEDED(cmd->GetState(items.Get(),FALSE,&state)) && state==ECS_HIDDEN);
   assert(cmd->Invoke(items.Get(),nullptr)==E_INVALIDARG);
   registered=true;
   assert(SUCCEEDED(cmd->GetState(items.Get(),FALSE,&state)));
   assert(state==static_cast<EXPCMDSTATE>(n>5?ECS_DISABLED:ECS_ENABLED));
   result=0;batch.clear();
   HRESULT hr=cmd->Invoke(items.Get(),nullptr);
   if(n>5){assert(FAILED(hr)&&!result);continue;}
   assert(SUCCEEDED(hr));
   std::wstring expect;
   for(UINT i=0;i<n;i++){
    if(i)expect.push_back(0);
    expect.append(argv[i+1]);
   }
   assert(result==(int)expect.size()&&expect==batch);
  }
  for(auto item:p)CoTaskMemFree(item);
 }
 assert(DllCanUnloadNow()==S_OK);
 CoUninitialize();
 puts("Passed: single file and five-file selection preserved, six rejected. No external activation.");
}
