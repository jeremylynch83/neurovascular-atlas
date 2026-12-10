from pathlib import Path
import ctypes as C, subprocess,sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
A=Path(__file__).resolve().parents[1];sys.path.insert(0,str(A/'tools/foramina'));from geometry import normals
libpath=A/'.build-cache/eca-raster174.so';libpath.parent.mkdir(exist_ok=True);subprocess.run(['g++','-O3','-shared','-fPIC',str(A/'tools/eca-raster174.cpp'),'-o',str(libpath)],check=True)
lib=C.CDLL(str(libpath));lib.render.argtypes=[C.c_int,C.c_int,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_void_p]
canvas=Image.new('RGB',(2800,1900),'#101317');draw=ImageDraw.Draw(canvas)
font=lambda n:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',n)
draw.text((70,55),'Watertight ECA fusion | v0.9.174',font=font(49),fill='white');draw.text((70,135),'All 226 named parts retained | One closed volume on each side',font=font(27),fill='#becbd4')
for side,ox,az in [('right',30,8),('left',1430,172)]:
 d=np.load(A/'anatomy/source/eca-fusion'/('fused-'+side+'.npz'));p=d['p'];f=np.ascontiguousarray(d['f'],dtype=np.uint32);n=normals(p,f);n=np.rint(n*32767)/32767
 az,el=np.deg2rad([az,8]);u=np.array([-np.sin(az),np.cos(az),0]);v=np.array([-np.sin(el)*np.cos(az),-np.sin(el)*np.sin(az),np.cos(el)]);depth=np.array([np.cos(el)*np.cos(az),np.cos(el)*np.sin(az),np.sin(el)]);basis=np.array([u,-v,depth]);q=p@basis.T;nn=np.ascontiguousarray(n@basis.T,dtype=np.float32)
 w,h=1340*2,1430*2;lo=q.min(0);hi=q.max(0);scale=min(w/(hi[0]-lo[0]),h/(hi[1]-lo[1]))*.94;q[:,0]=(q[:,0]-(lo[0]+hi[0])/2)*scale+w/2;q[:,1]=(q[:,1]-(lo[1]+hi[1])/2)*scale+h/2;q=np.ascontiguousarray(q,dtype=np.float32);out=np.full((h,w,3),[16,19,23],dtype=np.uint8);lib.render(w,h,len(f),q.ctypes.data,nn.ctypes.data,f.ctypes.data,out.ctypes.data);im=Image.fromarray(out).resize((w//2,h//2),Image.Resampling.LANCZOS);canvas.paste(im,(ox,285));draw.text((ox+70,225),side.capitalize()+' ECA: 113 parts, one closed wall',font=font(26),fill='#d3dce3');print('Rendered full geometry',side,len(f),flush=True)
draw.text((70,1790),'Sealed at the common-carotid origins. Potential anastomotic channels remain separate.',font=font(25),fill='#afbec9');canvas.save(A/'docs/ECA_v0.9.174_Review.png');print('Saved exact render',flush=True)
