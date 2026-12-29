#pragma once
#include <string>

namespace notice_time {
// Zero means manual dismissal. Reject malformed input before conversion:
// a failed numeric conversion must never create a persistent popup.
constexpr int maximum=300;
inline bool valid(int seconds){return seconds>=0&&seconds<=maximum;}
inline bool valid(const std::wstring& value){
 if(value.empty()||value.size()>3||value.find_first_not_of(L"0123456789")!=std::wstring::npos)return false;
 int n=_wtoi(value.c_str());
 return valid(n)&&std::to_wstring(n)==value;
}
inline std::wstring legacy_phone(const std::wstring& seconds){
 return seconds==L"0"||_wtoi(seconds.c_str())>10?L"10":seconds;
}
}
