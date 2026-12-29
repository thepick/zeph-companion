// Included in prefs. Store only choices here, never alert data.
void addHistoryDefaults(Values& v){
 v.insert({{L"history",L"0"},{L"historyHours",L"24"},{L"historyLimit",L"200"},
  {L"historyRemember",L"1"},{L"historyPhone",L"1"},{L"historyFiles",L"1"},
  {L"historySystem",L"1"},{L"historyMessages",L"0"},{L"historyNames",L"0"}});
}
bool validHistoryChoice(const wstring& key,const wstring& value){
 if(key==L"historyHours")return value==L"1"||value==L"6"||value==L"24"||
   value==L"72"||value==L"168"||value==L"0";
 if(key==L"historyLimit")return value==L"50"||value==L"100"||value==L"200"||value==L"500";
 return value==L"0"||value==L"1";
}
void restrictHistory(Values& v){
 auto off=[&](LPCWSTR key){return v.at(key)!=L"1";};
 if(off(L"history")||off(L"historyPhone")||off(L"phone")||off(L"phonePreview"))
  v[L"historyMessages"]=L"0";
 if(off(L"history")||off(L"historyFiles")||off(L"preview"))v[L"historyNames"]=L"0";
}
