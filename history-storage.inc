// Only the native client can read this store. The Zeph page never receives it.
#include <wincrypt.h>
#pragma comment(lib,"crypt32.lib")
namespace journal {
using Bytes=std::vector<BYTE>;
struct Entry {
 ULONGLONG id=0,at=0;
 bool fresh=true;
 wstring kind,title,body,detail;
};
namespace store {
constexpr DWORD maxBytes=2*1024*1024;
const wchar_t file[]=L"notification-history.bin",temp[]=L"notification-history.tmp",erase[]=L"notification-history.erase";
wstring path(LPCWSTR name){return (std::filesystem::path(prefs::installRoot)/name).wstring();}
bool removeFile(LPCWSTR name){
 return DeleteFileW(path(name).c_str())||GetLastError()==ERROR_FILE_NOT_FOUND;
}
bool pending(){
 return GetFileAttributesW(path(erase).c_str())!=INVALID_FILE_ATTRIBUTES||GetLastError()!=ERROR_FILE_NOT_FOUND;
}
// Never restore an older snapshot after a failed privacy deletion.
bool purge(){
 bool ok=removeFile(temp);
 ok=removeFile(file)&&ok;
 if(ok)return removeFile(erase);
 HANDLE h=CreateFileW(path(erase).c_str(),GENERIC_WRITE,0,nullptr,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr);
 if(h!=INVALID_HANDLE_VALUE)CloseHandle(h);
 return false;
}
bool seal(const wstring& owner,const std::vector<Entry>& rows,Bytes& out){
 wstring raw=L"ZephHistory1\n"+owner+L"\n";
 for(auto& r:rows){
  raw+=std::to_wstring(r.id)+L"\t"+std::to_wstring(r.at)+(r.fresh?L"\t1\t":L"\t0\t")+
       r.kind+L"\t"+r.title+L"\t"+r.body+L"\t"+r.detail+L"\n";
 }
 if(raw.size()>maxBytes/sizeof(wchar_t))return false;
 DATA_BLOB input{DWORD(raw.size()*sizeof(wchar_t)),(BYTE*)raw.data()},blob{};
 BOOL ok=CryptProtectData(&input,L"Zeph Companion",nullptr,nullptr,nullptr,CRYPTPROTECT_UI_FORBIDDEN,&blob);
 SecureZeroMemory(raw.data(),input.cbData);
 if(!ok)return false;
 if(blob.cbData<=maxBytes)out.assign(blob.pbData,blob.pbData+blob.cbData);
 LocalFree(blob.pbData);
 return blob.cbData<=maxBytes;
}
enum class Result {empty,valid,changed,invalid};
Result unseal(Bytes& bytes,const wstring& owner,std::vector<Entry>& rows){
 if(bytes.empty()||bytes.size()>maxBytes)return Result::invalid;
 DATA_BLOB input{DWORD(bytes.size()),bytes.data()},raw{};
 if(!CryptUnprotectData(&input,nullptr,nullptr,nullptr,nullptr,CRYPTPROTECT_UI_FORBIDDEN,&raw))return Result::invalid;
 wstring text;
 if(raw.cbData<=maxBytes&&raw.cbData%2==0)text.assign((wchar_t*)raw.pbData,raw.cbData/2);
 SecureZeroMemory(raw.pbData,raw.cbData);LocalFree(raw.pbData);
 if(text.empty()||text.back()!=L'\n')return Result::invalid;
 std::wistringstream in(text);
 wstring line;
 if(!std::getline(in,line)||line!=L"ZephHistory1"||!std::getline(in,line))return Result::invalid;
 if(line!=owner)return Result::changed;
 std::vector<Entry> parsed;
 while(std::getline(in,line)){
  std::wistringstream fields(line);
  Entry r;
  wstring id,time,flag;
  if(parsed.size()>=500||!std::getline(fields,id,L'\t')||!std::getline(fields,time,L'\t')||
     !std::getline(fields,flag,L'\t')||!std::getline(fields,r.kind,L'\t')||
     !std::getline(fields,r.title,L'\t')||!std::getline(fields,r.body,L'\t')||fields.eof())return Result::invalid;
  std::getline(fields,r.detail);
  if(!mirror::number(id,r.id)||!mirror::number(time,r.at)||(flag!=L"0"&&flag!=L"1")||
    (!parsed.empty()&&parsed.back().id>=r.id)||
    (r.kind!=L"phone"&&r.kind!=L"files"&&r.kind!=L"system")||
    !mirror::valid(r.title,128)||r.title.empty()||!mirror::valid(r.body,384)||!mirror::valid(r.detail,260))
   return Result::invalid;
  r.fresh=flag==L"1";
  parsed.push_back(std::move(r));
 }
 rows.swap(parsed);
 return Result::valid;
}
Result load(const wstring& owner,std::vector<Entry>& rows){
 auto name=path(file);
 DWORD attr=GetFileAttributesW(name.c_str());
 if(attr==INVALID_FILE_ATTRIBUTES&&GetLastError()==ERROR_FILE_NOT_FOUND)return Result::empty;
 if(attr&(FILE_ATTRIBUTE_REPARSE_POINT|FILE_ATTRIBUTE_DIRECTORY))return Result::invalid;
 std::ifstream input(std::filesystem::path(name),std::ios::binary|std::ios::ate);
 auto length=(int64_t)input.tellg();
 if(length<=0||length>maxBytes)return Result::invalid;
 Bytes data((size_t)length);
 if(!input.seekg(0).read((char*)data.data(),length))return Result::invalid;
 return unseal(data,owner,rows);
}
bool write(const Bytes& bytes){
 auto stage=path(temp);
 HANDLE h=CreateFileW(stage.c_str(),GENERIC_WRITE,0,nullptr,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr);
 if(h==INVALID_HANDLE_VALUE)return false;
 DWORD done=0;
 bool ok=WriteFile(h,bytes.data(),(DWORD)bytes.size(),&done,nullptr)&&done==bytes.size()&&FlushFileBuffers(h);
 CloseHandle(h);
 if(ok&&MoveFileExW(stage.c_str(),path(file).c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH))return true;
 removeFile(temp);
 return false;
}
}
}
