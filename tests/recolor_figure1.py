from pathlib import Path
from io import BytesIO
from shutil import copy2
from zipfile import ZipFile
from docx import Document
from PIL import Image
import numpy as np
from matplotlib.colors import rgb_to_hsv,hsv_to_rgb
root=Path.cwd();folder=root/'04_交付'/'20261129_正文与配图说明';work=Path(__file__).parent
src=next(x for x in folder.glob('*正文*子图可读性修订版.docx') if not x.name.startswith('~'))
dst=folder/'风电场朝向选择_正文_2026-11-29_图1统一配色版.docx'
backup=root/'备份'/'20261129_图1配色前';backup.mkdir(parents=True,exist_ok=True)
if not (backup/src.name).exists():copy2(src,backup/src.name)
doc=Document(src); sh=doc.inline_shapes[0]; part=doc.part.related_parts[sh._inline.graphic.graphicData.pic.blipFill.blip.embed]
key=str(part.partname)[1:]
im=Image.open(BytesIO(part.blob)).convert('RGB');w,h=im.size
out=Image.new('RGB',im.size)
for y in range(0,h,320):
 chunk=np.asarray(im.crop((0,y,w,min(y+320,h))),dtype=np.float32)/255
 hsv=rgb_to_hsv(chunk); hue,sat,val=hsv[:,:,0].copy(),hsv[:,:,1].copy(),hsv[:,:,2].copy()
 # Keep the existing relief, while using a neutral sea/land foundation across map and tiles.
 quiet=np.clip((.21-sat)/.17,0,1)*np.clip((val-.72)/.18,0,1)
 l=chunk@np.array([.213,.715,.072],dtype=np.float32)
 ground=np.stack([l+.014,l+.017,l+.012],axis=2)
 # Spring/complete markers remain cool; autumn/partial markers remain warm.
 active=np.clip((sat-.13)/.17,0,1)
 for lo,hi,t,weight in [(.51,.69,.525,.74),(.34,.51,.453,.69),(.075,.18,.103,.80)]:
  mask=(hue>=lo)&(hue<hi)
  hsv[:,:,0][mask]=hue[mask]+(t-hue[mask])*active[mask]*weight
  hsv[:,:,1][mask]=sat[mask]*(1-.16*active[mask])
 final=hsv_to_rgb(hsv)*(1-quiet[:,:,None])+ground*quiet[:,:,None]
 out.paste(Image.fromarray(np.uint8(np.clip(final*255+.5,0,255))),(0,y))
buf=BytesIO();out.save(buf,format='PNG')
with ZipFile(src) as zi, ZipFile(dst,'w') as zo:
 for info in zi.infolist():zo.writestr(info,buf.getvalue() if info.filename==key else zi.read(info))
with ZipFile(src) as a,ZipFile(dst) as b:assert {n for n in a.namelist() if a.read(n)!=b.read(n)}=={key}
out.thumbnail((1000,760));out.save(work/'图1统一配色校样.png')
print(dst)

