// Included in notice_detail. Keep the native button and its accessible name.
// The overflow footer is a separate control below the notification body.
namespace dismiss_strip {
constexpr int width=48,gutter=5;
RECT bounds(const PopupStyle& style,int cardWidth,int bodyHeight){
 return {cardWidth-style.px(width),0,cardWidth,bodyHeight};
}
void paint(const PopupStyle& style,const NMCUSTOMDRAW& draw){
 const auto dc=draw.hdc;
 auto box=draw.rc;
 const bool pressed=(draw.uItemState&CDIS_SELECTED)!=0;
 const bool hot=(draw.uItemState&CDIS_HOT)!=0;
 const bool contrast=system_contrast();
 const auto surface=pressed?style.accent:hot?(contrast?GetSysColor(COLOR_HIGHLIGHT):style.edge):style.rail;
 const auto ink=pressed?style.check:hot?(contrast?GetSysColor(COLOR_HIGHLIGHTTEXT):style.accent):style.ink;
 auto brush=CreateSolidBrush(surface);
 FillRect(dc,&box,brush);DeleteObject(brush);
 auto line=CreateSolidBrush(contrast?style.ink:style.edge);
 RECT divider=box;divider.right=divider.left+style.px(1);
 FillRect(dc,&divider,line);
 // The child covers the parent's right border. Redraw that part of the frame.
 RECT card{};GetClientRect(GetParent(draw.hdr.hwndFrom),&card);
 auto outline=style.outline(card.right,card.bottom);
 if(outline){
  OffsetRgn(outline,box.right-card.right,0);
  FrameRgn(dc,outline,line,1,1);
  DeleteObject(outline);
 }
 DeleteObject(line);
 const int cx=(box.left+box.right)/2,cy=(box.top+box.bottom)/2;
 const int reach=style.px(7);
 auto pen=CreatePen(PS_SOLID,style.px(2),ink);
 auto old=SelectObject(dc,pen);
 MoveToEx(dc,cx-reach,cy-reach,nullptr);LineTo(dc,cx+reach,cy+reach);
 MoveToEx(dc,cx-reach,cy+reach,nullptr);LineTo(dc,cx+reach,cy-reach);
 SelectObject(dc,old);DeleteObject(pen);
 if(draw.uItemState&CDIS_FOCUS){
  InflateRect(&box,-style.px(4),-style.px(4));DrawFocusRect(dc,&box);
 }
}
}
