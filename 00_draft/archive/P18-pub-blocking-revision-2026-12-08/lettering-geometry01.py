"""Archived actual procedural shape geometry, no application writes or model calls. Inputs: lettering-layout01.json. Native raster600PPI, scale.5 on300PPI page."""
import math
from PIL import Image,ImageDraw,ImageFilter

def bubble(q):
 bx,by,bw,bh=q['body'];tx,ty=q['tip'];cs=q['controls']; x0=math.floor(min(bx,tx,*[p[0] for p in cs])-12); y0=math.floor(min(by,ty,*[p[1] for p in cs])-12)
 x1=math.ceil(max(bx+bw,tx,*[p[0] for p in cs])+12);y1=math.ceil(max(by+bh,ty,*[p[1] for p in cs])+12)
 S=8;mask=Image.new('L',((x1-x0)*S,(y1-y0)*S));d=ImageDraw.Draw(mask)
 def point(p):return ((p[0]-x0)*S,(p[1]-y0)*S)
 d.ellipse((*point((bx,by)),*point((bx+bw,by+bh))),fill=255)
 ax=min(max(tx,bx+bw*.24),bx+bw*.76);ay=by+bh*(.2 if q['up'] else .8)
 def curve(start,controls):
  pts=[]
  for i in range(81):
   t=i/80;u=1-t; pts.append((u**3*start[0]+3*u*u*t*controls[0][0]+3*u*t*t*controls[1][0]+t**3*tx,u**3*start[1]+3*u*u*t*controls[0][1]+3*u*t*t*controls[1][1]+t**3*ty))
  return pts
 left=curve((ax-9,ay),[(cs[0][0]-8,cs[0][1]),(cs[1][0]-5,cs[1][1])]);right=curve((ax+9,ay),[(cs[0][0]+8,cs[0][1]),(cs[1][0]+5,cs[1][1])])
 d.polygon([point(p) for p in left+right[::-1]],fill=255)
 inner=mask.filter(ImageFilter.MinFilter(33));im=Image.new('RGBA',mask.size,(0,0,0,0));im.paste((0,0,0,255),(0,0),mask);im.paste((255,255,255,255),(0,0),inner);im=im.resize(((x1-x0)*2,(y1-y0)*2),Image.Resampling.LANCZOS)
 return im,(x0,y0)
