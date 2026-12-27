// Native Windows UI Automation regression probe. Only targets an isolated QA alert.
#include <windows.h>
#include <uiautomation.h>
#include <wrl.h>
#include <cstdio>
using Microsoft::WRL::ComPtr;
#define CHECK(x) do {if(!(x)){printf("Failed at line %d\n",__LINE__);return 1;}}while(false)
int wmain(int argc,wchar_t**argv){
 CHECK(argc==3);
 HWND h=(HWND)_wcstoui64(argv[1],nullptr,10);
 DWORD pid=0;
 GetWindowThreadProcessId(h,&pid);
 CHECK(pid&&pid==wcstoul(argv[2],nullptr,10));
 wchar_t cls[120]{};
 CHECK(GetClassNameW(h,cls,120)&&!wcscmp(cls,L"ZephCompanionNoticeWindow"));
 CHECK(SUCCEEDED(CoInitializeEx(nullptr,COINIT_MULTITHREADED)));
 ComPtr<IUIAutomation> ui;
 CHECK(SUCCEEDED(CoCreateInstance(CLSID_CUIAutomation,nullptr,CLSCTX_INPROC_SERVER,IID_PPV_ARGS(&ui))));
 ComPtr<IUIAutomationElement> root,button;
 CHECK(SUCCEEDED(ui->ElementFromHandle(h,&root)));
 ComPtr<IUIAutomationCondition> all;
 CHECK(SUCCEEDED(ui->CreateTrueCondition(&all)));
 CHECK(SUCCEEDED(root->FindFirst(TreeScope_Children,all.Get(),&button))&&button);
 CONTROLTYPEID kind{};BSTR name{};
 CHECK(SUCCEEDED(button->get_CurrentControlType(&kind)));
 CHECK(SUCCEEDED(button->get_CurrentName(&name))&&name);
 printf("Dismiss name match %d, control type %d, button expected %d\n",!wcscmp(name,L"Dismiss notification"),kind,UIA_ButtonControlTypeId);
 CHECK(!wcscmp(name,L"Dismiss notification")&&kind==UIA_ButtonControlTypeId);
 SysFreeString(name);
 ComPtr<IUIAutomationInvokePattern> invoke;
 CHECK(SUCCEEDED(button->GetCurrentPatternAs(UIA_InvokePatternId,IID_PPV_ARGS(&invoke)))&&invoke);
 CHECK(SUCCEEDED(invoke->Invoke()));
 return 0;
}
