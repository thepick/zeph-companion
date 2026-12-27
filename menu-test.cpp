// No live receiver. Substitute the existing local drop implementation for COM activation.
#include <shlobj.h>
#include <wrl.h>
#include <cassert>
#include <cstdio>
#include "selection.cpp"
HRESULT intercept(REFCLSID id,IUnknown*,DWORD context,REFIID iid,void** out){
 assert(id==targetId && context==CLSCTX_LOCAL_SERVER);
 return Make<Target>()->QueryInterface(iid,out);
}
#define CoCreateInstance intercept
#include "menu.cpp"
#undef CoCreateInstance

int wmain(int argc,wchar_t** argv){
 assert(argc==7 && SUCCEEDED(CoInitializeEx(nullptr,COINIT_APARTMENTTHREADED)));
 {
  PIDLIST_ABSOLUTE p[6]{};
  for(int i=0;i<6;i++)assert(SUCCEEDED(SHParseDisplayName(argv[i+1],nullptr,&p[i],0,nullptr)));
  Module<InProc>::GetModule();
  auto cmd=Make<Command>();
  for(UINT n:{1u,5u,6u}){
   ComPtr<IShellItemArray> items;
   assert(SUCCEEDED(SHCreateShellItemArrayFromIDLists(n,(PCIDLIST_ABSOLUTE*)p,&items)));
   EXPCMDSTATE state;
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
