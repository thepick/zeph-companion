// Windows inbox APIs only. Never send Zeph cookies, credentials or profile data.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <winhttp.h>
#include <bcrypt.h>
#pragma comment(lib,"winhttp.lib")
#pragma comment(lib,"bcrypt.lib")

struct Internet {
    HINTERNET handle;
    ~Internet() { if (handle) WinHttpCloseHandle(handle); }
};

extern "C" DWORD release_get(LPCWSTR path, BYTE* out, DWORD capacity) {
    Internet session{WinHttpOpen(L"Zeph-Companion/1", WINHTTP_ACCESS_TYPE_AUTOMATIC_PROXY,
                                 WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0)};
    if (!session.handle || !WinHttpSetTimeouts(session.handle,10000,10000,15000,20000)) return 0;
    Internet server{WinHttpConnect(session.handle,L"github.com",INTERNET_DEFAULT_HTTPS_PORT,0)};
    if (!server.handle) return 0;
    Internet req{WinHttpOpenRequest(server.handle,L"GET",path,nullptr,WINHTTP_NO_REFERER,
                                    WINHTTP_DEFAULT_ACCEPT_TYPES,WINHTTP_FLAG_SECURE|WINHTTP_FLAG_REFRESH)};
    DWORD policy=WINHTTP_OPTION_REDIRECT_POLICY_DISALLOW_HTTPS_TO_HTTP;
    DWORD off=WINHTTP_DISABLE_COOKIES|WINHTTP_DISABLE_AUTHENTICATION;
    if (!req.handle ||
        !WinHttpSetOption(req.handle,WINHTTP_OPTION_REDIRECT_POLICY,&policy,sizeof(policy)) ||
        !WinHttpSetOption(req.handle,WINHTTP_OPTION_DISABLE_FEATURE,&off,sizeof(off)) ||
        !WinHttpSendRequest(req.handle,nullptr,0,nullptr,0,0,0) ||
        !WinHttpReceiveResponse(req.handle,nullptr)) return 0;
    DWORD code=0,size=sizeof(code);
    if (!WinHttpQueryHeaders(req.handle,WINHTTP_QUERY_STATUS_CODE|WINHTTP_QUERY_FLAG_NUMBER,
                             nullptr,&code,&size,nullptr)||code!=200) return 0;
    ULONGLONG started=GetTickCount64();
    DWORD count=0;
    while (count<capacity && GetTickCount64()-started<120000) {
        DWORD read=0;
        if (!WinHttpReadData(req.handle,out+count,min(capacity-count,65536u),&read)) return 0;
        if (!read) return count;
        count+=read;
    }
    return 0; // Caller reserves one byte beyond the permitted length.
}

extern "C" BOOL release_hash(BYTE* data, DWORD size, BYTE* result) {
    return BCryptHash(BCRYPT_SHA256_ALG_HANDLE,nullptr,0,data,size,result,32)>=0;
}
extern "C" BOOL release_verify(BYTE* blob,DWORD length,BYTE* body,DWORD size,BYTE* signature,DWORD n) {
    BYTE hash[32];
    if (!release_hash(body,size,hash)) return FALSE;
    BCRYPT_KEY_HANDLE key=nullptr;
    if (BCryptImportKeyPair(BCRYPT_RSA_ALG_HANDLE,nullptr,BCRYPT_RSAPUBLIC_BLOB,&key,blob,length,0)<0)
        return FALSE;
    BCRYPT_PKCS1_PADDING_INFO info{BCRYPT_SHA256_ALGORITHM};
    auto rc=BCryptVerifySignature(key,&info,hash,sizeof(hash),signature,n,BCRYPT_PAD_PKCS1);
    BCryptDestroyKey(key);
    return rc>=0;
}
