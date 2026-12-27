// One short-lived local COM activation per Explorer selection. No shell DLL.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <oleidl.h>
#include <shellapi.h>
#include <wrl.h>
#include <string>
using namespace Microsoft::WRL;
namespace {
constexpr CLSID targetId={0x0abc4f43,0x32bb,0x4479,{0xa9,0x7a,0xf8,0xb5,0xf4,0x61,0x80,0x22}};
std::wstring batch;
int result=0;
class Target final : public RuntimeClass<RuntimeClassFlags<ClassicCom>,IDropTarget>{
 public:
 HRESULT STDMETHODCALLTYPE DragEnter(IDataObject*,DWORD,POINTL,DWORD* fx) override{*fx&=DROPEFFECT_COPY;return S_OK;}
 HRESULT STDMETHODCALLTYPE DragOver(DWORD,POINTL,DWORD* fx) override{*fx&=DROPEFFECT_COPY;return S_OK;}
 HRESULT STDMETHODCALLTYPE DragLeave() override{return S_OK;}
 HRESULT STDMETHODCALLTYPE Drop(IDataObject* src,DWORD,POINTL,DWORD* fx) override{
  *fx=DROPEFFECT_NONE;
  if(result||!src)return E_INVALIDARG;
  struct Wake { ~Wake(){PostThreadMessageW(GetCurrentThreadId(),WM_NULL,0,0);} } wake;
  FORMATETC fmt{CF_HDROP,nullptr,DVASPECT_CONTENT,-1,TYMED_HGLOBAL};
  STGMEDIUM st{};
  if(FAILED(src->GetData(&fmt,&st))){result=-1;return S_OK;}
  const HDROP h=(HDROP)st.hGlobal;
  UINT count=DragQueryFileW(h,0xffffffff,nullptr,0);
  result=count>5?-2:-1;
  if(count>=1&&count<=5){
   for(UINT i=0;i<count;i++){
    UINT n=DragQueryFileW(h,i,nullptr,0);
    if(!n||n>32766)break;
    std::wstring p(n+1,0);
    if(DragQueryFileW(h,i,p.data(),n+1)!=n)break;
    if(i)batch.push_back(0);
    batch.append(p.data(),n);
    if(i+1==count){result=(int)batch.size();*fx=DROPEFFECT_COPY;}
   }
  }
  ReleaseStgMedium(&st);return S_OK;
 }
};
class Factory final : public RuntimeClass<RuntimeClassFlags<ClassicCom>,IClassFactory>{
 public:
 HRESULT STDMETHODCALLTYPE CreateInstance(IUnknown* parent,REFIID iid,void** obj) override{
  if(parent)return CLASS_E_NOAGGREGATION;
  auto t=Make<Target>();return t?t->QueryInterface(iid,obj):E_OUTOFMEMORY;
 }
 HRESULT STDMETHODCALLTYPE LockServer(BOOL) override{return S_OK;}
};
}
extern "C" int take_selection(LPWSTR buf,UINT capacity){
 auto f=Make<Factory>();DWORD cookie=0;
 if(!f||FAILED(CoRegisterClassObject(targetId,f.Get(),CLSCTX_LOCAL_SERVER,REGCLS_SINGLEUSE,&cookie)))return -1;
 UINT_PTR timer=SetTimer(nullptr,0,20000,nullptr);
 if(timer){
  MSG m{};
  while(!result&&GetMessageW(&m,nullptr,0,0)>0){
   if(m.message==WM_TIMER&&!m.hwnd&&m.wParam==timer)break;
   TranslateMessage(&m);DispatchMessageW(&m);
  }
  KillTimer(nullptr,timer);
 }
 CoRevokeClassObject(cookie);
 if(result>0){
  if(batch.size()>capacity)return -1;
  memcpy(buf,batch.data(),batch.size()*sizeof(wchar_t));
 }
 return result;
}
