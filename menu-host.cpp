#include <windows.h>
// The package has no Start tile. If launched directly, explain its only action.
int WINAPI wWinMain(HINSTANCE,HINSTANCE,PWSTR,int){
 MessageBoxW(nullptr,L"Right-click a file in File Explorer and choose Send to Zeph to open a draft.",
             L"Zeph Companion Menu",MB_OK|MB_ICONINFORMATION);
 return 0;
}
