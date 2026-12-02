#!/usr/bin/env python3
"""Original icon drawing source and supplied-brand asset conversion."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,json
import argparse
R=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description="Regenerate the original line icons and firmware/desktop brand assets. Requires Pillow and NumPy.")
parser.add_argument('--source',type=Path,help='Original 1536x2048 supplied poster; extracts the upper-left mark and samples its palette.')
parser.add_argument('--logo',type=Path,help='Alternative transparent PNG logo. Palette remains assets/brand/palette.json.')
args=parser.parse_args()
for folder in ['assets/brand','desktop/assets','web/assets','firmware/include','desktop/deck']:
 (R/folder).mkdir(parents=True,exist_ok=True)
if args.source and args.logo:parser.error('Choose --source or --logo, not both.')
if args.source:
 source=Image.open(args.source).convert('RGB')
 if source.size!=(1536,2048):parser.error('--source expects the original 1536x2048 poster; use --logo for a different image.')
 crop=source.crop((190,150,380,345)).convert('RGBA')
 a=np.array(crop);rgb=a[:,:,:3].astype(float)
 white=(rgb.min(2)>175)&((rgb.max(2)-rgb.min(2))<65)
 pink=(rgb[:,:,0]>175)&(rgb[:,:,0]>rgb[:,:,1]*1.4)&(rgb[:,:,2]<190)
 a[:,:,3]=np.where(white|pink,255,0)
 isolated=Image.fromarray(a);logo=isolated.crop(isolated.getbbox())
 samples={'purple':(1330,580),'lavender':(130,260),'deep_purple':(1360,1880),'pink':(380,1390)}
 colors={k:'#%02X%02X%02X'%source.getpixel(v) for k,v in samples.items()}
 colors.update({'background':'#111114','surface':'#19191E','raised':'#222228','text':'#F4F1F7','muted':'#A5A0AC','border':'#343139'})
else:
 logo=Image.open(args.logo or R/'assets/brand/logo.png').convert('RGBA')
 if logo.getbbox():logo=logo.crop(logo.getbbox())
 colors=json.loads((R/'assets/brand/palette.json').read_text())
canvas=Image.new('RGBA',(256,256));fitted=logo.copy();fitted.thumbnail((218,218),Image.Resampling.LANCZOS)
canvas.alpha_composite(fitted,((256-fitted.width)//2,(256-fitted.height)//2))
for path in ['assets/brand/logo.png','desktop/assets/logo.png','web/assets/logo.png']:canvas.save(R/path)
canvas.resize((64,64),Image.Resampling.LANCZOS).save(R/'desktop/assets/logo-64.png')
canvas.save(R/'desktop/assets/app.ico',sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
(R/'assets/brand/palette.json').write_text(json.dumps(colors,indent=2)+'\n')
print('Palette:',colors)
# Original line icons, drawn on a 32px grid. No third-party icon/font dependency.
ICON_NAMES=['mic','video','play','headphones','browser','code','camera','mail','folder','volume','mute','music','bolt','heart','star','settings','lock','monitor','next','previous','record','chat','copy','grid']
def icon_image(name,size=128):
 im=Image.new('RGBA',(size,size)); d=ImageDraw.Draw(im); s=size/32; color=(255,255,255,255)
 def line(xy,w=2):d.line([(round(x*s),round(y*s)) for x,y in xy],fill=color,width=round(w*s),joint='curve')
 def rect(box,r=0,fill=None,w=2):
  box=tuple(round(v*s) for v in box)
  if r:d.rounded_rectangle(box,radius=round(r*s),outline=color,width=round(w*s),fill=fill)
  else:d.rectangle(box,outline=color,width=round(w*s),fill=fill)
 def ellipse(box,fill=None,w=2):d.ellipse(tuple(round(v*s) for v in box),outline=color,width=round(w*s),fill=fill)
 def poly(points):d.polygon([(round(x*s),round(y*s)) for x,y in points],fill=color)
 def arc(box,start,end):d.arc(tuple(round(v*s) for v in box),start,end,fill=color,width=round(2*s))
 if name=='mic':
  rect((12,4,20,20),4);arc((8,11,24,25),0,180);line([(16,25),(16,29)]);line([(11,29),(21,29)])
 elif name=='video':rect((3,8,22,25),3);line([(23,13),(29,9),(29,24),(23,20)])
 elif name=='play':poly([(10,5),(27,16),(10,27)])
 elif name=='headphones':arc((5,4,27,27),180,360);rect((4,15,10,26),2);rect((22,15,28,26),2)
 elif name=='browser':ellipse((4,4,28,28));ellipse((11,4,21,28));line([(4,16),(28,16)]);line([(7,10),(25,10)]);line([(7,22),(25,22)])
 elif name=='code':line([(11,8),(3,16),(11,24)]);line([(21,8),(29,16),(21,24)]);line([(19,5),(13,27)])
 elif name=='camera':line([(4,10),(9,10),(12,6),(20,6),(23,10),(28,10),(28,26),(4,26),(4,10)]);ellipse((11,12,21,22))
 elif name=='mail':rect((3,7,29,25),3);line([(4,9),(16,18),(28,9)])
 elif name=='folder':line([(3,9),(3,26),(29,26),(29,10),(16,10),(13,6),(3,6),(3,9)])
 elif name in ['volume','mute']:
  line([(4,12),(10,12),(17,6),(17,26),(10,20),(4,20),(4,12)])
  if name=='volume':arc((12,7,29,25),-60,60);arc((15,11,24,21),-60,60)
  else:line([(22,12),(29,20)]);line([(29,12),(22,20)])
 elif name=='music':line([(12,24),(12,7),(27,4),(27,21)]);line([(12,12),(27,9)]);ellipse((4,22,12,28),color);ellipse((19,19,27,25),color)
 elif name=='bolt':poly([(18,2),(6,18),(14,18),(12,30),(27,12),(19,12)])
 elif name=='heart':line([(16,28),(4,16),(3,10),(6,5),(12,5),(16,9),(20,5),(26,5),(29,10),(28,16),(16,28)])
 elif name=='star':
  import math
  pts=[(16+(13 if i%2==0 else 6)*math.cos(-math.pi/2+i*math.pi/5),16+(13 if i%2==0 else 6)*math.sin(-math.pi/2+i*math.pi/5)) for i in range(10)]
  line(pts+[pts[0]])
 elif name=='settings':
  ellipse((8,8,24,24));ellipse((13,13,19,19))
  for v in range(0,360,45):
   import math
   a=math.radians(v);line([(16+10*math.cos(a),16+10*math.sin(a)),(16+14*math.cos(a),16+14*math.sin(a))],3)
 elif name=='lock':rect((6,14,26,28),3);arc((10,3,22,23),180,360);line([(10,10),(10,14)]);line([(22,10),(22,14)]);ellipse((15,19,17,21),color);line([(16,21),(16,24)])
 elif name=='monitor':rect((3,4,29,23),2);line([(16,23),(16,29)]);line([(10,29),(22,29)])
 elif name=='next':poly([(5,5),(23,16),(5,27)]);rect((25,5,27,27),fill=color)
 elif name=='previous':poly([(27,5),(9,16),(27,27)]);rect((5,5,7,27),fill=color)
 elif name=='record':ellipse((5,5,27,27));ellipse((10,10,22,22),color)
 elif name=='chat':line([(5,5),(27,5),(29,7),(29,23),(13,23),(5,29),(5,23),(3,23),(3,7),(5,5)]);line([(9,11),(23,11)]);line([(9,16),(20,16)])
 elif name=='copy':rect((10,9,27,29),2);line([(22,5),(22,3),(5,3),(5,23),(7,23)])
 elif name=='grid':
  for y in (5,18):
   for x in (5,18):rect((x,y,x+9,y+9),2)
 return im
header=['#pragma once','#include <Arduino.h>','namespace DeckAssets {','struct IconDef { const char* name; const uint8_t* bits; };']
(R/'assets/icons').mkdir(exist_ok=True);(R/'desktop/assets/icons').mkdir(exist_ok=True);(R/'web/assets/icons').mkdir(exist_ok=True)
icon_bits={}
for name in ICON_NAMES:
 im=icon_image(name)
 for path in [R/'assets/icons',R/'desktop/assets/icons',R/'web/assets/icons']:
  im.resize((64,64),Image.Resampling.LANCZOS).save(path/f'{name}.png')
 alpha=np.array(im.resize((32,32),Image.Resampling.LANCZOS))[:,:,3]>100
 packed=np.packbits(alpha.astype(np.uint8),axis=1).flatten().tobytes(); icon_bits[name]=packed.hex()
 header.append('const uint8_t icon_'+name+'[] PROGMEM = {'+','.join('0x%02x'%x for x in packed)+'};')
header.append('const IconDef icons[] = {'+','.join('{"'+n+'",icon_'+n+'}' for n in ICON_NAMES)+'};')
header.append('constexpr size_t iconCount = sizeof(icons)/sizeof(icons[0]);')
# Small transparent logo composited over the firmware header background.
small=canvas.resize((28,28),Image.Resampling.LANCZOS)
bg=Image.new('RGBA',small.size,'#19191E');bg.alpha_composite(small);pix=np.array(bg.convert('RGB')).astype(np.uint16)
rgb565=((pix[:,:,0]>>3)<<11)|((pix[:,:,1]>>2)<<5)|(pix[:,:,2]>>3)
header.append('const uint16_t logo[28*28] PROGMEM = {'+','.join('0x%04x'%x for x in rgb565.flatten())+'};')
header.append('}')
(R/'firmware/include/assets.h').write_text('\n'.join(header)+'\n')
(R/'desktop/deck/icon_data.json').write_text(json.dumps(icon_bits,separators=(',',':'))+'\n')
(R/'assets/icons/index.json').write_text(json.dumps(ICON_NAMES,indent=2)+'\n')
(R/'brand.json').write_text(json.dumps({'name':'Al-Riyane Deck','tagline':'USB touch macro controller','version':(R/'VERSION').read_text().strip(),'palette':colors,'logo_source':'Upper-left logo extracted from the image supplied by the project owner.','ownership_note':'Confirm your rights to the supplied logo before public redistribution.'},indent=2)+'\n')
