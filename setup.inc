// Native first-run choices. The caller owns the offline policy for the modal dialog.
namespace {
struct SetupChoices : PopupStyle {
 BOOL startup,updates;
 LPCWSTR policy;
 int choice=201;
 HBRUSH background{};
 ~SetupChoices(){if(background)DeleteObject(background);}
};
INT_PTR CALLBACK setup_proc(HWND h,UINT msg,WPARAM w,LPARAM l){
 auto opt=(SetupChoices*)GetWindowLongPtrW(h,DWLP_USER);
 if(msg==WM_INITDIALOG){
  opt=(SetupChoices*)l;
  SetWindowLongPtrW(h,DWLP_USER,l);
  style_frame(h);
  opt->styles();opt->background=CreateSolidBrush(opt->surface);
  SendDlgItemMessageW(h,211,WM_SETFONT,(WPARAM)opt->titleFont,TRUE);
  CheckRadioButton(h,201,202,201);
  CheckDlgButton(h,203,opt->startup?BST_CHECKED:BST_UNCHECKED);
  CheckDlgButton(h,204,BST_CHECKED);
  if(!SetDlgItemTextW(h,205,opt->policy)){EndDialog(h,-1);return TRUE;}
  if(!system_contrast()){
   for(int id:{201,202,203,204})SetWindowTheme(GetDlgItem(h,id),L"",L"");
  }
  return TRUE;
 }
 if(!opt)return FALSE;
 switch(msg){
 case WM_CTLCOLORDLG:case WM_CTLCOLORSTATIC:case WM_CTLCOLORBTN:{
  auto dc=(HDC)w;
  int id=msg==WM_CTLCOLORDLG?0:GetDlgCtrlID((HWND)l);
  SetTextColor(dc,id>=212&&id<=214?opt->secondary:opt->ink);
  SetBkColor(dc,opt->surface);
  return (INT_PTR)opt->background;
 }
 case WM_NOTIFY:{
  auto d=(NMCUSTOMDRAW*)l;
  if(!system_contrast()&&d->hdr.code==NM_CUSTOMDRAW&&(w==IDOK||w==IDCANCEL)&&d->dwDrawStage==CDDS_PREPAINT){
   auto dc=d->hdc;auto r=d->rc;bool primary=w==IDOK;
   auto bg=CreateSolidBrush(primary?opt->accent:opt->rail);
   auto pen=CreatePen(PS_SOLID,opt->px(1),d->uItemState&CDIS_HOT?opt->ink:primary?opt->accent:opt->secondary);
   auto old=SelectObject(dc,bg),prev=SelectObject(dc,pen);
   FillRect(dc,&r,opt->background);
   RoundRect(dc,0,0,r.right,r.bottom,opt->px(12),opt->px(12));
   SelectObject(dc,old);SelectObject(dc,prev);DeleteObject(pen);DeleteObject(bg);
   wchar_t label[64]{};GetWindowTextW(d->hdr.hwndFrom,label,64);
   SetTextColor(dc,primary?opt->check:opt->ink);SetBkMode(dc,TRANSPARENT);
   if(d->uItemState&CDIS_SELECTED)OffsetRect(&r,0,1);
   auto font=SelectObject(dc,opt->detailFont);
   DrawTextW(dc,label,-1,&r,DT_SINGLELINE|DT_VCENTER|DT_CENTER);
   SelectObject(dc,font);
   if(d->uItemState&CDIS_FOCUS){InflateRect(&r,-4,-4);DrawFocusRect(dc,&r);}
   SetWindowLongPtrW(h,DWLP_MSGRESULT,CDRF_SKIPDEFAULT);return TRUE;
  }
  break;
 }
 case WM_COMMAND:
  switch(LOWORD(w)){
   case IDOK:
    opt->updates=IsDlgButtonChecked(h,204)==BST_CHECKED;
    opt->choice=IsDlgButtonChecked(h,202)==BST_CHECKED?202:201;
    opt->startup=IsDlgButtonChecked(h,203)==BST_CHECKED;
    EndDialog(h,IDOK);return TRUE;
   case IDCANCEL:EndDialog(h,IDCANCEL);return TRUE;
  }
  break;
 }
 return FALSE;
}
}
API int setup_dialog(BOOL* start,int* choice,BOOL* updates,LPCWSTR policy){
 SetupChoices opt{};opt.startup=*start;opt.policy=policy;
 auto answer=DialogBoxParamW(GetModuleHandleW(nullptr),MAKEINTRESOURCEW(301),nullptr,setup_proc,(LPARAM)&opt);
 if(answer!=IDOK)return answer==-1?-1:0;
 *updates=opt.updates;*start=opt.startup;*choice=opt.choice;return 1;
}
