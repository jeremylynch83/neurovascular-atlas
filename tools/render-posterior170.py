from pathlib import Path
import sys,json,numpy as np,matplotlib
matplotlib.use('Agg')
import vtk
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray,vtk_to_numpy
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
A=Path(__file__).resolve().parents[1];R=A/'docs';B=A.parent/'inr-anatomy-atlas-v0.9.169';sys.path.insert(0,str(A/'tools/foramina'));from geometry import Glb,normals
m=json.load(open(A/'public/anatomy/manifest.json'));rows={s['id']:s for s in m['structures']};d=np.load(A/'anatomy/source/posterior/fused170.npz');ids=[str(i) for i in d['ids']];post=set(d['posterior']);perfs=set(d['perfs']);old=Glb(B/'public/anatomy/models/complete-circulation.glb')
# Exact float32 release surface. The writer verifies its decoded app export.
p=d['p'];f=d['f'];labels=np.empty(len(f),np.uint32)
for k,oid in enumerate(d['run_original_id']):labels[int(d['run_index'][k])//3:int(d['run_index'][k+1])//3]=oid
meshes={i:(p,f[labels==int(d['start'])+ids.index(i)]) for i in post};before={i:old.mesh(rows[i]['asset']['node'])[:2] for i in post}
def lod(p,f,tol):
 vi,inv=np.unique(f.ravel(),return_inverse=True);p=np.asarray(p[vi],np.float32);f=inv.reshape(-1,3);poly=vtk.vtkPolyData();points=vtk.vtkPoints();points.SetData(numpy_to_vtk(p,deep=True));poly.SetPoints(points);cells=vtk.vtkCellArray();cells.SetCells(len(f),numpy_to_vtkIdTypeArray(np.c_[np.full(len(f),3),f].astype(np.int64).ravel(),deep=True));poly.SetPolys(cells);dec=vtk.vtkDecimatePro();dec.SetInputData(poly);dec.SetTargetReduction(.78);dec.PreserveTopologyOn();dec.SplittingOff();dec.BoundaryVertexDeletionOff();dec.SetErrorIsAbsolute(1);dec.SetAbsoluteError(tol);dec.Update();out=dec.GetOutput()
 if not out.GetNumberOfPolys():return p,f
 return vtk_to_numpy(out.GetPoints().GetData()).copy(),vtk_to_numpy(out.GetPolys().GetData()).reshape(-1,4)[:,1:].copy()
meshes={i:lod(p,f,.0015 if i in perfs else .008) for i,(p,f) in meshes.items()};before={i:lod(p,f,.008) for i,(p,f) in before.items()};print('Prepared display LOD',flush=True)
fig=plt.figure(figsize=(17,11),facecolor='#101317');fig.text(.028,.95,'Posterior circulation | v0.9.170',color='white',fontsize=24);fig.text(.028,.91,'Smaller, tapered perforators and smoothed vessel walls',color='#bfcbd4',fontsize=15)
light=matplotlib.colors.LightSource(azdeg=110,altdeg=45)
def panel(pos,data,bounds,angle,title):
 ax=fig.add_axes(pos,projection='3d',facecolor='#101317');ax.set_proj_type('ortho');lo=np.array([b[0] for b in bounds]);hi=np.array([b[1] for b in bounds]);count=0;alltri=[];allcol=[]
 for group,col in [(False,'#d66c61'),(True,'#edc578')]:
  tris=[]
  for i,(p,f) in data.items():
   if (i in perfs)!=group:continue
   mid=p[f].mean(1);select=((mid>=lo)&(mid<=hi)).all(1)
   if select.any():
    tt=p[f[select]];nn=normals(p,f)[f[select]].mean(1);nn/=np.maximum(1e-12,np.linalg.norm(nn,axis=1))[:,None];lightDirection=np.array([-.3,.75,.6]);lightDirection/=np.linalg.norm(lightDirection);intensity=.42+.58*np.clip(nn@lightDirection,0,1);rgb=np.array(matplotlib.colors.to_rgb(col));colors=np.c_[rgb[None]*intensity[:,None],np.ones(len(tt))];tris.append(tt);allcol.append(colors)
  if tris:
   tt=np.concatenate(tris);count+=len(tt);alltri.append(tt)
 ax.add_collection3d(Poly3DCollection(np.concatenate(alltri),facecolors=np.concatenate(allcol),linewidths=0,edgecolors="none",antialiaseds=False,shade=False))
 for k,lim in enumerate(bounds):[ax.set_xlim,ax.set_ylim,ax.set_zlim][k](*lim)
 ax.set_box_aspect(hi-lo,zoom=1.25);ax.view_init(elev=angle[0],azim=angle[1]);ax.axis('off');fig.text(max(.028,pos[0]+.035),pos[1]+pos[3]+.015,title,color='#d3dbe2',fontsize=13);print(title,count,flush=True)
panel([-.035,.08,.67,.79],meshes,[(-68,68),(-132,-25),(24,143)],(19,65),'New model: anterior oblique view')
zoom=[(-25,25),(-88,-40),(42,100)]
panel([.60,.47,.40,.39],before,zoom,(14,80),'Before: original perforator calibre')
panel([.60,.075,.40,.39],meshes,zoom,(14,80),'After: finer perforators and smoother walls')
fig.text(.028,.045,'Coral: main vessels   Gold: reduced perforators   |   Release meshes; detail views are cropped and use the same scale.',color='#aebcc7',fontsize=11)
fig.savefig(R/'Posterior_v0.9.170_Review.png',dpi=160,facecolor=fig.get_facecolor());print('Rendered',flush=True)
