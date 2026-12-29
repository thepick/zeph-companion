#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <shlobj.h>
#include <shlwapi.h>
#include <strsafe.h>
#include <wrl.h>
using namespace Microsoft::WRL;

namespace {
constexpr CLSID commandId={0x886b4ac3,0xa5db,0x4ef2,{0xb2,0xdc,0x31,0x97,0x77,0xdc,0x46,0xdb}};
constexpr CLSID dropId={0x0abc4f43,0x32bb,0x4479,{0xa9,0x7a,0xf8,0xb5,0xf4,0x61,0x80,0x22}};
extern "C" IMAGE_DOS_HEADER __ImageBase;
class Command final : public RuntimeClass<RuntimeClassFlags<ClassicCom>,IExplorerCommand>{
 public:
 IFACEMETHODIMP GetTitle(IShellItemArray*,PWSTR* out) override{
  return SHStrDupW(L"Send to Zeph",out);
 }
 IFACEMETHODIMP GetIcon(IShellItemArray*,PWSTR* out) override{
  if(!out)return E_POINTER;
  *out=nullptr;
  // The desktop updater replaces Zeph.exe. Keep the package icon as a fallback.
  PWSTR local=nullptr;
  auto hr=SHGetKnownFolderPath(FOLDERID_LocalAppData,KF_FLAG_NO_PACKAGE_REDIRECTION|KF_FLAG_DONT_VERIFY,nullptr,&local);
  WCHAR app[MAX_PATH];
  bool ready=SUCCEEDED(hr)&&local&&PathGetDriveNumberW(local)>=0&&local[2]==L'\\'&&
    SUCCEEDED(StringCchPrintfW(app,ARRAYSIZE(app),L"%s\\Programs\\Zeph Companion Desktop\\Zeph.exe",local));
  CoTaskMemFree(local);
  if(ready){
   DWORD attr=GetFileAttributesW(app);
   if(attr!=INVALID_FILE_ATTRIBUTES&&!(attr&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT))&&
      SUCCEEDED(StringCchCatW(app,ARRAYSIZE(app),L",-101")))return SHStrDupW(app,out);
  }
  WCHAR icon[1024];
  DWORD n=GetModuleFileNameW((HMODULE)&__ImageBase,icon,ARRAYSIZE(icon));
  if(!n||n+6>ARRAYSIZE(icon))return E_FAIL;
  wcscpy_s(icon+n,ARRAYSIZE(icon)-n,L",-101");
  return SHStrDupW(icon,out);
 }
 IFACEMETHODIMP GetToolTip(IShellItemArray*,PWSTR* out) override{
  return SHStrDupW(L"Open a Zeph draft with up to five files",out);
 }
 IFACEMETHODIMP GetCanonicalName(GUID* id) override{*id=commandId;return S_OK;}
 IFACEMETHODIMP GetState(IShellItemArray* items,BOOL,EXPCMDSTATE* state) override{
  *state=ECS_HIDDEN;
  DWORD n=0;
  if(!items||FAILED(items->GetCount(&n))||!n)return S_OK;
  // Do not offer a command to accounts without the desktop handler.
  if(RegGetValueW(HKEY_CURRENT_USER,L"Software\\Classes\\CLSID\\{0abc4f43-32bb-4479-a97a-f8b5f4618022}\\LocalServer32",
                  nullptr,RRF_RT_REG_SZ,nullptr,nullptr,nullptr)!=ERROR_SUCCESS)return S_OK;
  *state=n<=5?ECS_ENABLED:ECS_DISABLED;
  return S_OK;
 }
 IFACEMETHODIMP Invoke(IShellItemArray* items,IBindCtx*) override{
  EXPCMDSTATE state;
  GetState(items,FALSE,&state);
  if(state!=ECS_ENABLED)return E_INVALIDARG;
  // Preserve the entire selection, including Unicode and long paths, as one drop.
  ComPtr<IDataObject> data;
  HRESULT hr=items->BindToHandler(nullptr,BHID_DataObject,IID_PPV_ARGS(&data));
  if(FAILED(hr))return hr;
  ComPtr<IDropTarget> target;
  hr=CoCreateInstance(dropId,nullptr,CLSCTX_LOCAL_SERVER,IID_PPV_ARGS(&target));
  if(FAILED(hr))return hr;
  // Pass the user's Explorer activation through the local drop server.
  CoAllowSetForegroundWindow(target.Get(),nullptr);
  DWORD effect=DROPEFFECT_COPY;
  hr=target->DragEnter(data.Get(),MK_LBUTTON,{},&effect);
  if(FAILED(hr))return hr;
  return target->Drop(data.Get(),0,{},&effect);
 }
 IFACEMETHODIMP GetFlags(EXPCMDFLAGS* flags) override{*flags=ECF_DEFAULT;return S_OK;}
 IFACEMETHODIMP EnumSubCommands(IEnumExplorerCommand** out) override{*out=nullptr;return E_NOTIMPL;}
};
class MenuFactory final : public RuntimeClass<RuntimeClassFlags<ClassicCom>,IClassFactory>{
 public:
 IFACEMETHODIMP CreateInstance(IUnknown* parent,REFIID iid,void** out) override{
  *out=nullptr;
  if(parent)return CLASS_E_NOAGGREGATION;
  auto command=Make<Command>();
  return command?command->QueryInterface(iid,out):E_OUTOFMEMORY;
 }
 IFACEMETHODIMP LockServer(BOOL lock) override{
  auto& module=Module<InProc>::GetModule();
  if(lock)module.IncrementObjectCount();else module.DecrementObjectCount();
  return S_OK;
 }
};
}
STDAPI DllGetClassObject(REFCLSID id,REFIID iid,void** out){
 *out=nullptr;
 if(id!=commandId)return CLASS_E_CLASSNOTAVAILABLE;
 Module<InProc>::GetModule();
 auto factory=Make<MenuFactory>();
 return factory?factory->QueryInterface(iid,out):E_OUTOFMEMORY;
}
STDAPI DllCanUnloadNow(){
 return Module<InProc>::GetModule().GetObjectCount()?S_FALSE:S_OK;
}
