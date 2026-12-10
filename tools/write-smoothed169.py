from pathlib import Path
from types import SimpleNamespace
import sys,json,hashlib,numpy as np,trimesh,vtk,pymeshfix
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
A=Path(__file__).resolve().parents[1];B=A.parent/'inr-anatomy-atlas-v0.9.168';sys.path.insert(0,str(A/'tools/foramina'));from geometry import Glb
M=json.load(open(B/'anatomy/generated/complete_manifest.json'));rows={s['id']:s for s in M['structures']};sur=json.load(open(B/'public/anatomy/dsa-surfaces.json'));g=Glb(B/'public/anatomy/models/complete-circulation.glb');g.path=A/'public/anatomy/models/complete-circulation.glb';d=np.load(A/'anatomy/source/aca/fused169.npz');old=np.load(B/'anatomy/source/aca/fused168.npz');p=d['p'];f=d['f'];ids=[str(i) for i in d['ids']];labels=d['labels'];start=int(d['start']);idmap={i:start+k for k,i in enumerate(ids)};globalOld={tuple(v):k for k,v in enumerate(old['p'])};shapes={};models={};curves={};modifications=[{'type':'local volume-compensated wall fairing','region':'both ICA termini','radiusMm':9,'preserve':'distal courses, calibre and perforator surfaces'}]
def weld(p,f):
 p,remap=np.unique(np.asarray(p,np.float32),axis=0,return_inverse=True);return p,remap[f].astype(np.uint32)
def split(f,mids):
 out=[]
 for tri in f:
  a,b,c=map(int,tri);mm=[mids.get(tuple(sorted(e)),-1) for e in [(a,b),(b,c),(c,a)]];n=sum(v>=0 for v in mm)
  if n==0:ts=[tri]
  elif n==3:
   x,y,z=mm;ts=[[a,x,z],[x,b,y],[z,y,c],[x,y,z]]
  else:
   rot=next(k for k in range(3) if mm[k]>=0 and (n==1 or mm[(k+1)%3]>=0));a,b,c=np.roll(tri,-rot);x,y,z=np.roll(mm,-rot);ts=[[a,x,c],[x,b,c]] if n==1 else [[b,y,x],[a,x,c],[x,y,c]]
  out.extend(ts)
 return np.asarray(out,np.uint32)
for i in ids:
 s=rows[i];op,of,_=g.mesh(s['asset']['node']);e=sur['entries'][i];of=np.asarray([t[[0,2,1]] if e['reverse']!=(k in e['flips']) else t for k,t in enumerate(of) if k not in e['removed']],np.uint32);op=np.r_[op,np.asarray(e['extra']).reshape(-1,3)];of=np.r_[of,np.asarray(e['caps'],np.uint32).reshape(-1,3)];op=op.astype(np.float32);globalAtLocal=[globalOld.get(tuple(v),-1) for v in op];localByGlobal={v:k for k,v in enumerate(globalAtLocal) if v>=0}
 for step in range(3):
  name=f'refine_edges_{step}'
  if name not in d:break
  mids={};extra=[]
  for (a,b),mid in zip(d[name],d[f'refine_midpoints_{step}']):
   if int(a) not in localByGlobal or int(b) not in localByGlobal:continue
   if int(mid) not in localByGlobal:
    localByGlobal[int(mid)]=len(op)+len(extra);extra.append(p[int(mid)]);globalAtLocal.append(int(mid))
   mids[tuple(sorted((localByGlobal[int(a)],localByGlobal[int(b)])))]=localByGlobal[int(mid)]
  if extra:op=np.r_[op,np.array(extra)]
  of=split(of,mids)
 for k,gi in enumerate(globalAtLocal):
  if gi>=0:op[k]=p[gi]
 closed=trimesh.Trimesh(op,of,process=True);assert closed.is_watertight and closed.is_winding_consistent,i;shapes[i]=(op,of);models[i]=SimpleNamespace(volume=lambda v=closed.volume:float(v))
 if 'internal_carotid_' not in i:curves[i]=np.array(s['flowCourseGuide']['points'])
# Transport nearby external ostia with the smoothed ICA wall.
from scipy.spatial import cKDTree
externalIds=set();portReport=[];centres=np.array([[-16,-40.5,84.5],[16,-40.5,84.5]]);near=np.linalg.norm(old['p'][:,None]-centres[None],axis=2).min(1)<9;oldIdx=np.where(near)[0];portTree=cKDTree(old['p'][oldIdx]);poly=vtk.vtkPolyData();vv=vtk.vtkPoints();vv.SetData(numpy_to_vtk(p,deep=True));poly.SetPoints(vv);cc=vtk.vtkCellArray();cc.SetCells(len(f),numpy_to_vtkIdTypeArray(np.c_[np.full(len(f),3),f].astype(np.int64).ravel(),deep=True));poly.SetPolys(cc);parentDistance=vtk.vtkImplicitPolyDataDistance();parentDistance.SetInput(poly);oldFlows=json.load(open(B/'public/anatomy/dsa-flow.json'))['entries']
for i,row in rows.items():
 if i in ids or row.get('system')!='artery' or row.get('asset',{}).get('file')!='models/complete-circulation.glb':continue
 raw,rf,_=g.mesh(row['asset']['node']);dist,which=portTree.query(raw);shared=np.where(dist<.0001)[0]
 if not len(shared):continue
 gi=oldIdx[which[shared]];seed=raw[shared];target=p[gi].astype(float).copy()
 for k,q in enumerate(target):
  closest=[0.,0.,0.];parentDistance.EvaluateFunctionAndGetClosestPoint(q,closest);target[k]=closest
 delta=target-seed
 if np.linalg.norm(delta,axis=1).max()<.002:continue
 tree=cKDTree(seed)
 def move(points):
  q=np.asarray(points,float);dd,jj=tree.query(q,k=min(4,len(seed)));dd=dd.reshape(len(q),-1);jj=jj.reshape(len(q),-1);ww=1/np.maximum(dd,1e-5)**2;shift=(delta[jj]*ww[:,:,None]).sum(1)/ww.sum(1)[:,None];t=np.clip(dd[:,0]/4.,0,1);return q+shift*(1-t*t*(3-2*t))[:,None]
 nr=move(raw);g.replace(row['asset']['node'],nr,rf);entry=sur['entries'][i];entry['extra']=move(np.asarray(entry['extra']).reshape(-1,3)).tolist() if entry['extra'] else [];guide=row.get('flowCourseGuide',{}).get('points',oldFlows.get(i,{}).get('points'))
 if guide:row['flowCourseGuide']={'geometrySha256':'pending','points':move(guide).tolist()}
 externalIds.add(i);portReport.append({'id':i,'rootVertices':len(shared),'maxRootShiftMm':float(np.linalg.norm(delta,axis=1).max()),'maximumResidualPortDistanceMm':float(max(abs(parentDistance.EvaluateFunction(q)) for q in nr[shared]))})
(A/'docs/revision169-external-ports.json').write_text(json.dumps(portReport,indent=2));assert all(r['maximumResidualPortDistanceMm']<.0002 for r in portReport),portReport
owned=[f[labels==k] for k in range(len(ids))];runs=np.r_[0,np.cumsum([ff.size for ff in owned])];m=SimpleNamespace(vert_properties=p,tri_verts=np.concatenate(owned),run_index=runs,run_original_id=np.arange(start,start+len(ids)))
exec((A/'tools/fusion169-writeback.py').read_text())
