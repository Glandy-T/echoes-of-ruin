"""Build the 37px/m Direction D v3 asset family without external generation."""
from pathlib import Path
import json, subprocess
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parent
V2=ROOT.parent.parent/'room1_direction_d_whole_v2'/'art'
OUT=ROOT/'final'; LAYERS=ROOT/'layers'; EDIT=ROOT/'editable'
ASE=Path('C:/文件类/Aseprite/Aseprite/aseprite.exe')
SCALE=37/55; SOFT=(20,29,33)
WALL={'front':(762,126),'rear':(762,126),'left':(337,126),'right':(337,126)}

def source(path,size): return Image.open(path).convert('RGB').resize(size,Image.Resampling.NEAREST)
def soft(image):
 p=image.load()
 for y in range(image.height):
  for x in range(image.width):
   if max(p[x,y])<=17:p[x,y]=SOFT
 return image
def layer(path,size): return soft(source(path,size))
def seam(d,x,y,down=True):
 sign=1 if down else -1
 ink=(128,147,146,255)
 d.rectangle((x-1,min(y,y+sign*2),x+2,max(y,y+sign*2)),fill=ink)
 previous=(x+1,y+sign*2)
 for i,w in enumerate((3,2,2,1),1):
  yy=y+sign*i*3
  xx=x+(i%2)
  d.line((previous,(xx,yy)),fill=ink)
  d.rectangle((xx,min(yy,yy+sign),xx+w-1,max(yy,yy+sign)),fill=ink)
  previous=(xx,yy+sign)
def wall(side,size):
 base=layer(V2/'final'/f'wall_{side}.png',size); age=Image.new('RGBA',size);d=ImageDraw.Draw(age);w,h=size
 # A 3.2 m wall module is 118 native pixels at 37 px/m.  These marks use
 # only genuine panel joins, including the short terminal module.
 seams=list(range(0,w,118))
 if side == 'rear':
  rows=[(seams[1],21,1),(seams[4],21,1),(seams[4],h-13,0)]
 elif side == 'front':
  rows=[(seams[2],21,1),(seams[5],h-13,0)]
 elif side == 'left':
  rows=[(seams[1],21,1),(seams[2],h-13,0)]
 else:
  rows=[(seams[1],h-13,0),(seams[2],21,1)]
 for x,y,down in rows:seam(d,x,y,bool(down))
 for x,n in ((round(w*.08),12),(round(w*.49),16),(round(w*.86),11)):d.rectangle((x,h-6,x+n,h-4),fill=(69,89,95,255))
 final=base.copy();final.paste(age,(0,0),age);folder=LAYERS/f'wall_{side}';folder.mkdir(parents=True,exist_ok=True);base.save(folder/'structure_base.png');age.save(folder/'age.png');final.save(OUT/f'wall_{side}.png')
 source(V2/'final'/f'wall_{side}_emission.png',size).save(OUT/f'wall_{side}_emission.png')
def floor():
 size=(762,337)
 base=Image.new('RGB',size,(49,68,77))
 d=ImageDraw.Draw(base)
 # 2×2m anti-static modules and the one quiet maintenance rail.  The old
 # v2 age layer is deliberately not downsampled, avoiding a duplicate row of
 # passage scratches at the new coarser density.
 module_x=round(2.0*37)
 module_y=round(2.0*37)
 shades=((49,68,77),(52,71,80),(46,65,74))
 for y in range(0,size[1],module_y):
  for x in range(0,size[0],module_x):
   shade=shades[(x//module_x+y//module_y)%len(shades)]
   d.rectangle((x+1,y+1,min(size[0]-1,x+module_x-1),min(size[1]-1,y+module_y-1)),fill=shade)
   d.line((x,y,min(size[0]-1,x+module_x),y),fill=(38,55,63))
   d.line((x,y,x,min(size[1]-1,y+module_y)),fill=(38,55,63))
 d.rectangle((0,181,size[0]-1,183),fill=(38,55,63))
 d.line((0,184,size[0]-1,184),fill=(57,76,85))
 age=Image.new('RGBA',size)
 d=ImageDraw.Draw(age)
 # Door threshold and the P12--P17 aisle share a few uneven, cool wear marks.
 for x,y,n in ((334,142,12),(374,146,7),(421,139,15),(468,149,9),(517,143,11)):
  d.rectangle((x,y,x+n,y+1),fill=(35,51,59,255))
  d.point((x+n+1,y),fill=(58,76,83,255))
 for x,y in ((295,148),(447,147),(548,145),(381,224)):
  d.rectangle((x,y,x+3,y+1),fill=(33,49,57,255))
 final=base.copy();final.paste(age,(0,0),age);folder=LAYERS/'floor';folder.mkdir(parents=True,exist_ok=True);base.save(folder/'structure_base.png');age.save(folder/'age.png');final.save(OUT/'floor.png')
def door():
 size=(52,85);base=layer(V2/'final'/'door_front.png',size);age=Image.new('RGBA',size);d=ImageDraw.Draw(age)
 for x,n,depth in ((4,6,2),(20,7,1),(39,5,3)):d.rectangle((x,size[1]-4-depth,x+n,size[1]-4),fill=(111,126,124,255))
 final=base.copy();final.paste(age,(0,0),age);folder=LAYERS/'door_front';folder.mkdir(parents=True,exist_ok=True);base.save(folder/'structure_base.png');age.save(folder/'age.png');final.save(OUT/'door_front.png')
G={'0':['111','101','101','101','111'],'1':['010','110','010','010','111'],'2':['111','001','111','100','111'],'3':['111','001','111','001','111'],'4':['101','101','111','001','001'],'5':['111','100','111','001','111'],'6':['111','100','111','101','111'],'7':['111','001','010','010','010'],'8':['111','101','111','101','111'],'9':['111','101','111','001','111']}
def number(d,x,y,n):
 for i,c in enumerate(f'{n:02d}'):
  for yy,row in enumerate(G[c]):
   for xx,v in enumerate(row):
    if v=='1':d.point((x+i*4+xx,y+yy),fill=(44,62,69))
def pods():
 original=V2/'final'/'pods'
 # v2 side/end maps were 127×39 / 64×39.  A 37/55 reduction is 85×26 / 43×26.
 spec={'lid':(43,85),'shell_side':(85,26),'shell_end':(43,26)}
 podout=OUT/'pods';podout.mkdir(exist_ok=True)
 for n in range(1,21):
  for role,size in spec.items():
   im=layer(original/f'P{n:02d}_{role}.png',size)
   if role in ('lid','shell_end'):
    d=ImageDraw.Draw(im)
    # Cover the reduced v2 glyph on its original plate, then redraw in place.
    # Lid v2 glyph box 28..35,98..102 reduces to 19..24,66..69; end v2
    # glyph box 29..36,18..22 reduces to 19..24,12..15.
    x=19
    y=66 if role=='lid' else 12
    plate=im.getpixel((x+3,y+2))
    d.rectangle((x-1,y-1,x+7,y+5),fill=plate)
    number(d,x,y,n)
   im.save(podout/f'P{n:02d}_{role}.png')
 for role,size in spec.items():
  for s,shift in (('a',0),('b',-3),('c',-5)):
   im=layer(original/f'P15_{role}.png',size)
   if shift:
    p=im.load()
    for y in range(im.height):
     for x in range(im.width):
      r,g,b=p[x,y]
      if min(r,g,b)>115:p[x,y]=(r+shift,g+shift,b+shift)
   im.save(OUT/f'variant_{s}_{role}.png')
def p12():
 for name,size in {'P12_lid_interior':(54,108),'P12_lid_backing':(73,37),'P12_lid_window_frame':(73,37),'P12_lid_window_seal':(73,37)}.items():layer(V2/'final'/(name+'.png'),size).save(OUT/(name+'.png'))
def masters():
 EDIT.mkdir(exist_ok=True)
 checks={}
 # Walls keep three actual Aseprite layers, not a flattened PNG import.
 for side in WALL:
  folder=LAYERS/f'wall_{side}'
  final=Image.open(OUT/f'wall_{side}.png').convert('RGB')
  Image.open(folder/'structure_base.png').convert('RGB').save(folder/'structure.png')
  lens=Image.new('RGBA',final.size)
  lens.paste(final.crop((0,9,final.width,18)),(0,9))
  lens.save(folder/'lens.png')
  m=EDIT/f'wall_{side}.aseprite'
  subprocess.run([str(ASE),'-b','--script-param',f'dir={folder.as_posix()}','--script-param',f'out={m.as_posix()}','--script',str(ROOT/'assemble_layers.lua')],check=True)
  exported=folder/'master_export.png'
  subprocess.run([str(ASE),'-b',str(m),'--save-as',str(exported)],check=True)
  checks[m.name]=Image.open(exported).convert('RGB').tobytes()==Image.open(OUT/f'wall_{side}.png').convert('RGB').tobytes()
 # Floor and door keep structure/age layers. Smaller moving-cover and pod
 # variants are individually editable masters because their UVs are unique.
 for name in ('floor','door_front'):
  folder=LAYERS/name
  m=EDIT/f'{name}.aseprite'
  subprocess.run([str(ASE),'-b','--script-param',f'dir={folder.as_posix()}','--script-param',f'out={m.as_posix()}','--script',str(ROOT/'assemble_age_layers.lua')],check=True)
  exported=folder/'master_export.png'
  subprocess.run([str(ASE),'-b',str(m),'--save-as',str(exported)],check=True)
  checks[m.name]=Image.open(exported).convert('RGB').tobytes()==Image.open(OUT/f'{name}.png').convert('RGB').tobytes()
 for p in list(OUT.glob('P12_*.png'))+[OUT/f'variant_{v}_{role}.png' for v in 'abc' for role in ('lid','shell_side','shell_end')]:
  m=EDIT/(p.stem+'.aseprite')
  subprocess.run([str(ASE),'-b',str(p),'--save-as',str(m)],check=True)
  checks[m.name]=m.is_file()
 return checks
def main():
 OUT.mkdir(parents=True,exist_ok=True)
 for side,size in WALL.items():wall(side,size)
 floor();door();pods();p12();checks=masters()
 qa={'density_px_per_m':37,'pixel_lab_generations':0,'reference_uploaded':False,'soft_black':SOFT,'masters':checks,'sizes':{p.relative_to(OUT).as_posix():Image.open(p).size for p in OUT.rglob('*.png')}}
 (ROOT/'qa.json').write_text(json.dumps(qa,indent=2),encoding='utf8');(ROOT/'ledger.json').write_text(json.dumps({'pixellab_generations':0,'reference_uploaded':False},indent=2),encoding='utf8')
if __name__=='__main__':main()
