from PIL import Image,ImageChops
import sys
def positions(f):
 with Image.open(f+'.png') as im:
  im=im.convert('RGB')
  w,h=im.size
  bg=im.getpixel((w//2,8))
  diff=ImageChops.difference(im,Image.new('RGB',im.size,bg)).convert('L').point(lambda v:255 if v>64 else 0)
  def bounds(x,y,r,b):
   box=diff.crop((x,y,r,b)).getbbox()
   assert box,(f,x,y)
   return (box[0]+x,box[1]+y)
  return im.size,bounds(w//40,h//8,w//10,h*3//4),bounds(w//6,h//8,w*9//10,h//2)
for prefix in sys.argv[1:]:
 p=positions(prefix+'-progress');q=positions(prefix+'-success')
 print(prefix, 'size, logo and title origins',p,q,flush=True)
 # Different starting letters have different left side bearings.
 assert p[:2]==q[:2] and p[2][1]==q[2][1],'Setup moved vertically between progress and completion'
