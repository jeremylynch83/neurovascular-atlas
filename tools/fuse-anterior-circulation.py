from pathlib import Path
import sys,json,numpy as np,manifold3d as md,vtk,hashlib
from scipy.spatial import cKDTree
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
A=Path(__file__).resolve().parents[1];B=A.parent/'inr-anatomy-atlas-v0.9.167';assert A!=B
sys.path.insert(0,str(A/'tools/foramina'));from geometry import Glb
M=json.load(open(B/'anatomy/generated/complete_manifest.json'));rows={s['id']:s for s in M['structures']};publicrows={s['id']:s for s in json.load(open(B/'public/anatomy/manifest.json'))['structures']};sur=json.load(open(B/'public/anatomy/dsa-surfaces.json'));g=Glb(B/'public/anatomy/models/complete-circulation.glb');g.path=A/'public/anatomy/models/complete-circulation.glb';rr={r['id']:r for t in ['aca','mca'] for r in json.load(open(A/f'anatomy/source/{t}/courses.json'))['routes'] if not r['potential']};ids=sorted(set(rr)|{i for i in rows if '.internal_carotid_' in i and rows[i].get('asset')});models={};shapes={};source={};curves={};profiles={};sides={};start=md.Manifold.reserve_ids(len(ids));idmap={i:start+k for k,i in enumerate(ids)};modifications=[]
def weld(p,f):
 p,remap=np.unique(np.asarray(p,np.float32),axis=0,return_inverse=True);return p,remap[f].astype(np.uint32)
def solid(i,p,f):
 p,f=weld(p,f);o=md.Manifold(md.Mesh(p,f,run_index=np.array([0,f.size],dtype=np.uint32),run_original_id=np.array([idmap[i]],dtype=np.uint32)));assert o.status()==md.Error.NoError,(i,o.status());return o
for i in ids:
 p,f,_=g.mesh(rows[i]['asset']['node']);rawp=p.copy();rawf=f.copy()
 if i not in rr:
  s=sur['entries'][i];f=np.array([t[[0,2,1]] if s['reverse']!=(k in s['flips']) else t for k,t in enumerate(f) if k not in s['removed']]);p=np.r_[p,np.asarray(s['extra']).reshape(-1,3)];f=np.r_[f,np.asarray(s['caps']).reshape(-1,3)]
 else:
  n=len(rows[i]['flowCourseGuide']['points']);k=(len(p)-2)//n;assert k in [12,20] and n*k+2==len(p),i;v=p[:-2].reshape(-1,k,3);curves[i]=v.mean(1);profiles[i]=np.linalg.norm(v-curves[i][:,None],axis=2).mean(1);sides[i]=k
 source[i]=(p.copy(),f.copy());shapes[i]=(p.copy(),f.copy());models[i]=solid(i,p,f)
def arc(q):return np.r_[0,np.linalg.norm(np.diff(q,axis=0),axis=1).cumsum()]
def shifted(i,delta):
 p,f=shapes[i];k=sides[i];out=p.copy();out[:-2]+=np.repeat(delta,k,axis=0);out[-2:]+=delta[[0,-1]];return out,f
# Open each ICA-T into the parent lumen, retaining the distal course.
def distance_obj(i):
 p,f=shapes[i];poly=vtk.vtkPolyData();pts=vtk.vtkPoints();pts.SetData(numpy_to_vtk(p,deep=True));poly.SetPoints(pts);cells=vtk.vtkCellArray();cells.SetCells(len(f),numpy_to_vtkIdTypeArray(np.c_[np.full(len(f),3),f].astype(np.int64).ravel(),deep=True));poly.SetPolys(cells);d=vtk.vtkImplicitPolyDataDistance();d.SetInput(poly);return d
icaHulls={}
def choose_inlet(side,root):
 if side not in icaHulls:
  z=np.load(A/'anatomy/source/ica'/('repaired-'+side+'.npz'));poly=vtk.vtkPolyData();pts=vtk.vtkPoints();pts.SetData(numpy_to_vtk(z['p'],deep=True));poly.SetPoints(pts);ff=z['f'];c=vtk.vtkCellArray();c.SetCells(len(ff),numpy_to_vtkIdTypeArray(np.c_[np.full(len(ff),3),ff].astype(np.int64).ravel(),deep=True));poly.SetPolys(c);dd=vtk.vtkImplicitPolyDataDistance();dd.SetInput(poly);icaHulls[side]=(poly,dd)
 poly,dd=icaHulls[side];grid=np.array(np.meshgrid(np.arange(-3.5,3.6,.5),np.arange(-3.5,3.6,.5),np.arange(-3.5,3.6,.5))).reshape(3,-1).T+root;pts=vtk.vtkPoints();pts.SetData(numpy_to_vtk(grid,deep=True));test=vtk.vtkPolyData();test.SetPoints(pts);inside=vtk.vtkSelectEnclosedPoints();inside.SetInputData(test);inside.SetSurfaceData(poly);inside.SetTolerance(1e-9);inside.Update();candidates=[(np.linalg.norm(q-root),q,abs(dd.EvaluateFunction(q))) for k,q in enumerate(grid) if inside.IsInside(k)];candidates=[v for v in candidates if v[2]>=.95];assert candidates,(side,root);candidates.sort(key=lambda v:v[0]);return candidates[0][1],candidates[0][2]
for side in ['left','right']:
 parent='artery.anterior.internal_carotid_'+side+'.segment.terminus';d=distance_obj(parent)
 for stem in ['aca_a1_','mca_m1_']:
  i='artery.anterior.'+stem+side;q=curves[i];target,depth=choose_inlet(side,q[0]);delta=target-q[0];t=np.clip(arc(q)/7,0,1);w=1-t*t*(3-2*t);shift=w[:,None]*delta;p,f=shifted(i,shift);shapes[i]=(p,f);curves[i]+=shift;models[i]=solid(i,p,f);modifications.append({'id':i,'type':'ICA-T inlet extension','rootShiftMm':float(np.linalg.norm(delta)),'parentRootDepthMm':float(depth)})
# Separate three unrelated crossing branches with a smooth local translation.
fixes=[('artery.anterior.recurrent_artery_of_heubner_right','artery.anterior.aca_a1_right'),('artery.anterior.aca_frontopolar_left','artery.anterior.anterior_internal_frontal_left'),('artery.anterior.anterior_parietal_left','artery.anterior.central_left'),('artery.amendment.anterior_parietal_distal_ramus.right','artery.anterior.anterior_parietal_right')]
def remote_volume(obj,root):
 return sum(abs(c.volume()) for c in obj.decompose() if not c.is_empty() and np.linalg.norm(c.to_mesh().vert_properties[:,:3]-root,axis=1).min()>1.)
for i,j in fixes:
 hit=models[i]^models[j];v=hit.to_mesh().vert_properties[:,:3];centre=(v.min(0)+v.max(0))/2;q=curves[i];a=arc(q);idx=int(np.argmin(np.linalg.norm(q-centre,axis=1)));w=np.exp(-.5*((a-a[idx])/5.0)**2);w*=np.minimum(1,a/3)**2
 if 'heubner' in i:
  u=np.clip(a/5,0,1);w=u*u*(3-2*u)
 if i=='artery.anterior.anterior_parietal_left':w*=np.minimum(1,(a[-1]-a)/3)**2
 best=None
 for amount in [.35,.6,1.,1.5,2.,3.,4.5]:
  for axis in [[0,0,1],[0,0,-1],[1,0,0],[-1,0,0],[0,1,0],[0,-1,0]]:
   shift=w[:,None]*np.array(axis)*amount;p,f=shifted(i,shift);obj=solid(i,p,f)
   if remote_volume(obj^models[j],q[0])<1e-9:best=(p,f,obj,shift,amount,axis);break
  if best:break
 assert best is not None,(i,j,'cannot separate locally')
 p,f,obj,shift,amount,axis=best;shapes[i]=(p,f);curves[i]+=shift;models[i]=obj;modifications.append({'id':i,'type':'unrelated contact separation','other':j,'maximumShiftMm':float(np.linalg.norm(shift,axis=1).max()),'direction':axis});print('Separated',i,j,amount,axis,flush=True)
# Carry daughter roots when a proximal parent inlet moved.
for i,r in rr.items():
 pid=r['physicalParent']
 if pid not in curves:continue
 oldp,oldf=source[pid];k=sides[pid];oldq=oldp[:-2].reshape(-1,k,3).mean(1);root=source[i][0][-2];idx=cKDTree(oldq).query(root)[1];delta=curves[pid][idx]-oldq[idx]
 if np.linalg.norm(delta)<.002:continue
 q=curves[i];t=np.clip(arc(q)/5,0,1);shift=(1-t*t*(3-2*t))[:,None]*delta;p,f=shifted(i,shift);shapes[i]=(p,f);curves[i]+=shift;models[i]=solid(i,p,f);modifications.append({'id':i,'type':'root follows parent','maximumShiftMm':float(np.linalg.norm(delta))})
# Positive-volume contacts are audited before union. No new non-junction contacts.
contacts=[];bounds={i:(p.min(0),p.max(0)) for i,(p,f) in shapes.items()}
for k,i in enumerate(ids):
 for j in ids[k+1:]:
  if np.any(bounds[i][1]<bounds[j][0]) or np.any(bounds[j][1]<bounds[i][0]):continue
  volume=(models[i]^models[j]).volume()
  if volume>1e-7:contacts.append({'a':i,'b':j,'volume':volume})
# Record remote contacts even between siblings of the same parent.
remote=[]
for rec in contacts:
 i,j=rec['a'],rec['b']
 if i not in rr or j not in rr:continue
 aroot=curves[i][0];broot=curves[j][0];pi=rr[i]['physicalParent'];pj=rr[j]['physicalParent']
 for c in (models[i]^models[j]).decompose():
  if abs(c.volume())<1e-8:continue
  v=c.to_mesh().vert_properties[:,:3];di=float(np.linalg.norm(v-aroot,axis=1).min());dj=float(np.linalg.norm(v-broot,axis=1).min())
  allowed=(pi==j and di<3) or (pj==i and dj<3) or (pi==pj and di<3 and dj<3)
  # The ACom complex is a shared multiway junction, not separate distal links.
  inacom=np.linalg.norm(v-np.array([0,-27.1,84.7]),axis=1).max()<3
  # M1 bifurcation shares a short multiway ostial region.
  inmca=any(np.linalg.norm(v-curves['artery.anterior.mca_m1_'+side][-1],axis=1).max()<3 for side in ['left','right'])
  if not (allowed or inacom or inmca):remote.append({**rec,'di':di,'dj':dj,'centre':v.mean(0).tolist()})
(A/'docs/revision168-remote-contacts.json').write_text(json.dumps(remote,indent=2));print('REMOTE_CONTACTS',remote,flush=True)
(A/'docs/revision168-contacts.json').write_text(json.dumps(contacts,indent=2))
for i,j in fixes:assert remote_volume(models[i]^models[j],curves[i][0])<1e-8,(i,j)
# Native ICA walls are joined before capping, avoiding overlapping segment caps.
from scipy.spatial import cKDTree
wholeICA=[]
for side in ['left','right']:
 d=np.load(A/'anatomy/source/ica'/('repaired-'+side+'.npz'));v=d['p'].astype(np.float32);f=d['f'].astype(np.uint32);near=cKDTree(d['oldp'][d['oldf']].mean(1)).query(v[f].mean(1))[1];labels=d['labels'][near];ordered=[];runs=[0];oids=[]
 for k,i in enumerate(d['ids']):
  ff=f[labels==k];assert len(ff)>0;ordered.append(ff);runs.append(runs[-1]+ff.size);oids.append(idmap[str(i)])
 ica=md.Manifold(md.Mesh(v,np.concatenate(ordered),run_index=np.array(runs,np.uint32),run_original_id=np.array(oids,np.uint32)));assert ica.status()==md.Error.NoError;wholeICA.append(ica)
combined=md.Manifold.batch_boolean([models[i] for i in ids if i in rr]+wholeICA,md.OpType.Add).set_tolerance(.0001)
components=combined.decompose();components.sort(key=lambda c:abs(c.volume()),reverse=True);main=components[0];m=main.to_mesh();present={int(oid) for k,oid in enumerate(m.run_original_id) if m.run_index[k+1]>m.run_index[k]};assert set(idmap.values())<=present,'A named branch was lost';discarded=[{'volumeMm3':c.volume(),'triangles':c.num_tri()} for c in components[1:]];assert sum(abs(c.volume()) for c in components[1:])<.001
print('UNION',main.status(),main.num_tri(),'discarded',discarded,flush=True)
np.savez_compressed(A/'anatomy/source/aca/fused168.npz',p=m.vert_properties[:,:3],f=m.tri_verts,run_index=m.run_index,run_original_id=m.run_original_id,ids=np.array(ids),start=start)

exec((A/"tools/fusion168-writeback.py").read_text())
