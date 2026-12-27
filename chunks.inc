// Only selected file bytes and basenames cross this boundary. The page cannot request a path.
static ComPtr<ICoreWebView2Environment12> bufferEnv;
static UINT serial=0,sequence=0;
static bool active=false;
API UINT begin_files(){active=true;sequence=0;return ++serial;}
API void cancel_files(){active=false;}
static void attachment_message(LPCWSTR msg){
 if(!active)return;
 const auto id=std::to_wstring(serial);
 if(L"chunk:"+id+L":"+std::to_wstring(sequence)==msg){++sequence;event(14);return;}
 if(L"staged:"+id==msg)event(11);
 else if(L"occupied:"+id==msg)event(12);
 else if(L"file-error:"+id==msg)event(13);
 else return;
 active=false;
}
API H push_chunk(const BYTE* bytes,size_t length,LPCWSTR metadata){
 if(!active||!web||!bufferEnv||length>4194304)return E_ACCESSDENIED;
 ComPtr<ICoreWebView2_17> view;
 if(FAILED(web.As(&view)))return E_NOINTERFACE;
 LPWSTR url=nullptr;web->get_Source(&url);
 bool ok=trusted(url)&&(url[_countof(home)-1]==0||url[_countof(home)-1]=='?'||url[_countof(home)-1]=='#');
 CoTaskMemFree(url);if(!ok)return E_ACCESSDENIED;
 ComPtr<ICoreWebView2SharedBuffer> buffer;
 H hr=bufferEnv->CreateSharedBuffer(length?length:1,&buffer);
 if(FAILED(hr))return hr;
 BYTE* dest=nullptr;
 if(FAILED(hr=buffer->get_Buffer(&dest)))return hr;
 if(length)memcpy(dest,bytes,length);else *dest=0;
 return view->PostSharedBufferToScript(buffer.Get(),COREWEBVIEW2_SHARED_BUFFER_ACCESS_READ_ONLY,metadata);
}
