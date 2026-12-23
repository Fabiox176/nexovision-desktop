// Build for Windows x64 with Zig 0.13.0; see README.md.
#define UNICODE
#define _UNICODE
#include <windows.h>
#include <wchar.h>
int WINAPI wWinMain(HINSTANCE a, HINSTANCE b, PWSTR args, int show) {
    wchar_t root[4096], exe[4160], line[8300];
    DWORD n = GetModuleFileNameW(NULL, root, 4096);
    if(n && n < 4096 && wcsrchr(root, L'\\')) {
        *wcsrchr(root,L'\\')=0;
        swprintf(exe,4160,L"%ls\\runtime\\pythonw.exe",root);
        swprintf(line,8300,L"\"%ls\" -B \"%ls\\app\\main.py\"",exe,root);
        STARTUPINFOW si={0}; si.cb=sizeof(si);
        PROCESS_INFORMATION pi={0};
        if(CreateProcessW(exe,line,NULL,NULL,FALSE,0,NULL,root,&si,&pi)){
            CloseHandle(pi.hThread);
            CloseHandle(pi.hProcess);
            return 0;
        }
    }
    MessageBoxW(NULL,L"Extrae el ZIP completo antes de iniciar NexoVision.",L"NexoVision",MB_ICONERROR);
    return 1;
}
