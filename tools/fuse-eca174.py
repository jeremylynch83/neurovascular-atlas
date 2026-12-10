"""Fuse the two ECA families, retaining per-part provenance and isolation solids."""
from pathlib import Path
import sys,json,numpy as np,trimesh,manifold3d as md,vtk
from scipy.spatial import cKDTree
from scipy.interpolate import CubicSpline
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
A=Path(__file__).resolve().parents[1];B=A.parent/'inr-anatomy-atlas-v0.9.173';M=json.load(open(B/'anatomy/generated/complete_manifest.json'));rows={r['id']:r for r in M['structures']};data=json.load(open(A/'anatomy/source/eca-fusion/inputs.json'));ids=data['ids'];start=data['start'];md.Manifold.reserve_ids(start+len(ids)+1);idmap={i:start+k for k,i in enumerate(ids)};models={};shapes={};curves={};changes=[];joins=[]
def solid(i,p,f):
 p,inv=np.unique(np.asarray(p,np.float32),axis=0,return_inverse=True);f=inv[f].astype(np.uint32);o=md.Manifold(md.Mesh(p,f,run_index=np.array([0,f.size],np.uint32),run_original_id=np.array([idmap[i]],np.uint32)));assert o.status()==md.Error.NoError,(i,o.status());return o

def arc(q):return np.r_[0,np.linalg.norm(np.diff(q,axis=0),axis=1).cumsum()]
def dense(q):
 q=np.asarray(q,float);ss=arc(q);keep=np.r_[True,np.diff(ss)>1e-6];q=q[keep];ss=ss[keep];return CubicSpline(ss,q,bc_type='natural')(np.linspace(0,ss[-1],max(3,int(ss[-1]/.12)+1)))
def tube(q,r,k=16):
 q=np.asarray(q,float);tt=np.gradient(q,axis=0);tt/=np.maximum(1e-12,np.linalg.norm(tt,axis=1))[:,None];u=np.empty_like(tt);u[0]=np.cross(tt[0],[1,0,0] if abs(tt[0,0])<.8 else [0,1,0]);u[0]/=np.linalg.norm(u[0])
 for j in range(1,len(q)):
  u[j]=u[j-1]-tt[j]*np.dot(u[j-1],tt[j]);u[j]/=max(1e-12,np.linalg.norm(u[j]))
 v=np.cross(tt,u);ang=np.arange(k)*2*np.pi/k;p=(q[:,None]+r*(u[:,None]*np.cos(ang)[None,:,None]+v[:,None]*np.sin(ang)[None,:,None])).reshape(-1,3);p=np.r_[p,q[[0,-1]]];f=[]
 for j in range(len(q)-1):
  for l in range(k):
   a=j*k+l;b=j*k+(l+1)%k;c=b+k;d=a+k;f.extend([[a,b,c],[a,c,d]])
 for l in range(k):f.extend([[len(p)-2,(l+1)%k,l],[len(p)-1,(len(q)-1)*k+l,(len(q)-1)*k+(l+1)%k]])
 f=np.asarray(f,np.uint32)
 if trimesh.Trimesh(p,f,process=False).volume<0:f=f[:,[0,2,1]]
 return p,f

def poly(p,f):
 o=vtk.vtkPolyData();v=vtk.vtkPoints();v.SetData(numpy_to_vtk(np.asarray(p,float),deep=True));o.SetPoints(v);c=vtk.vtkCellArray();c.SetCells(len(f),numpy_to_vtkIdTypeArray(np.c_[np.full(len(f),3),f].astype(np.int64).ravel(),deep=True));o.SetPolys(c);return o

def inside_points(surface,points):
 pp=vtk.vtkPolyData();v=vtk.vtkPoints();v.SetData(numpy_to_vtk(np.asarray(points,float),deep=True));pp.SetPoints(v);f=vtk.vtkSelectEnclosedPoints();f.SetInputData(pp);f.SetSurfaceData(surface);f.SetTolerance(1e-10);f.Update();return np.array([bool(f.IsInside(k)) for k in range(len(points))])

def interior(obj,seed,guide,clearance=.01):
 mm=obj.to_mesh();p=mm.vert_properties[:,:3];f=mm.tri_verts;surf=poly(p,f);dist=vtk.vtkImplicitPolyDataDistance();dist.SetInput(surf);near=np.asarray(guide)[np.argsort(np.linalg.norm(guide-seed,axis=1))[:120]];centres=np.r_[near,p.mean(0)[None]];ok=inside_points(surf,centres);candidates=[v for k,v in enumerate(centres) if ok[k] and abs(dist.EvaluateFunction(v))>=clearance]
 if not candidates:
  base=near[0];grid=np.array(np.meshgrid(np.linspace(-.8,.8,9),np.linspace(-.8,.8,9),np.linspace(-.8,.8,9))).reshape(3,-1).T+base;ok=inside_points(surf,grid);candidates=[v for k,v in enumerate(grid) if ok[k] and abs(dist.EvaluateFunction(v))>=clearance]
 if not candidates:
  ok=inside_points(surf,p*.99+p.mean(0)*.01);candidates=[v for k,v in enumerate(p*.99+p.mean(0)*.01) if ok[k]]
 assert candidates,('No interior point',seed.tolist());return min(candidates,key=lambda v:np.linalg.norm(v-seed))

def radial(i):
 p,f=shapes[i];q=curves[i];dd,ix=cKDTree(q).query(p);s=arc(q);sel=(s[ix]>.15*s[-1])&(s[ix]<.65*s[-1]);return max(.012,float(np.median(dd[sel] if sel.any() else dd)))

def save_model(i,o):
 models[i]=o;mm=o.to_mesh();shapes[i]=(mm.vert_properties[:,:3],mm.tri_verts)

def connected_pair(a,b):
 cs=(models[a]+models[b]).decompose()
 for c in cs:
  mm=c.to_mesh();present={int(oid) for k,oid in enumerate(mm.run_original_id) if mm.run_index[k+1]>mm.run_index[k]}
  if idmap[a] in present and idmap[b] in present:return True
 return False
for k,i in enumerate(ids):
 z=np.load(A/'anatomy/source/eca-fusion'/('input-'+str(k)+'.npz'));p,f=z['p'],z['f'];shapes[i]=(p,f);models[i]=solid(i,p,f);curves[i]=dense(data['guides'][i])
print('Loaded',len(ids),flush=True)
# Reconnect only genuine pre-existing breaks within an individual named solid.
for i in ids:
 components=sorted(models[i].decompose(),key=lambda c:abs(c.volume()),reverse=True)
 if len(components)<2:continue
 main=components.pop(0);r=radial(i);total=0
 while components:
  ma=main.to_mesh();a=ma.vert_properties[:,:3];best=None
  for k,c in enumerate(components):
   mb=c.to_mesh();b=mb.vert_properties[:,:3];dd,jj=cKDTree(a).query(b);j=int(dd.argmin());rec=(float(dd[j]),k,a[jj[j]],b[j])
   if best is None or rec[0]<best[0]:best=rec
  gap,k,aa,bb=best;c=components.pop(k)
  if abs(c.volume())<1e-9:continue
  cr=max(.004,min(.12,r*.65,abs(c.volume())**(1/3)*.3));pa=interior(main,aa,curves[i],min(cr*.15,.008));pb=interior(c,bb,curves[i],min(cr*.15,.008));assert gap<3.,(i,'large internal gap',gap);line=np.linspace(pa,pb,max(3,int(np.linalg.norm(pa-pb)/.05)+1));tp,tf=tube(line,cr);main=main+c+solid(i,tp,tf);total+=1
  components=sorted(main.decompose()+components,key=lambda c:abs(c.volume()),reverse=True);main=components.pop(0)
 save_model(i,main);changes.append({'id':i,'type':'internal disconnected surface repair','links':total});print('Internal',i,total,flush=True)
# Preserve existing coplanar port unions. Add a small root link only if the
# original parent and child would otherwise remain separate volumes.
def depth(i):return 0 if rows[i]['parent'] not in idmap else depth(rows[i]['parent'])+1
for i in sorted(ids,key=lambda i:(depth(i),i)):
 parent=rows[i]['parent']
 if parent not in models:continue
 if connected_pair(i,parent):joins.append({'id':i,'parent':parent,'rootLinkMm':0});continue
 q=curves[i];parentq=curves[parent];dd,_=cKDTree(parentq).query(q[[0,-1]]);end=int(dd.argmin());root=q[0 if end==0 else -1];r=max(.012,min(radial(i)*.85,.8));pa=interior(models[parent],root,parentq,min(r*.3,.04));at=min(len(q)-1,max(2,int(.6/.12)));seed=q[at if end==0 else -1-at];pb=interior(models[i],seed,q,min(r*.15,.015));length=float(np.linalg.norm(pa-pb));assert length<6,(i,'root distance',length);tp,tf=tube(np.linspace(pa,pb,max(3,int(length/.08)+1)),r);save_model(i,models[i]+solid(i,tp,tf));assert connected_pair(i,parent),(i,'root failed');joins.append({'id':i,'parent':parent,'rootLinkMm':length,'radiusMm':r});print('Root',i,length,flush=True)
(A/'docs/revision174-root-joins.json').write_text(json.dumps(joins,indent=2));(A/'docs/revision174-local-repairs.json').write_text(json.dumps(changes,indent=2))
for k,i in enumerate(ids):np.savez_compressed(A/'anatomy/source/eca-fusion'/('part-'+str(k)+'.npz'),p=shapes[i][0],f=shapes[i][1])
(A/'anatomy/source/eca-fusion/guides.json').write_text(json.dumps({i:q.tolist() for i,q in curves.items()}))
# Audit contacts before the Boolean fusion. Contacts contained in the common
# ancestor lumen are intended multiway ostia, rather than additional links.
def ancestors(i):
 out=[]
 while i in models:out.append(i);i=rows[i]['parent']
 return out
remote=[];contacts=[];bounds={i:(p.min(0),p.max(0)) for i,(p,f) in shapes.items()}
for side,fam in data['families'].items():
 for k,i in enumerate(fam):
  for j in fam[k+1:]:
   if np.any(bounds[i][1]<bounds[j][0]) or np.any(bounds[j][1]<bounds[i][0]):continue
   hit=models[i]^models[j]
   if hit.volume()<1e-7:continue
   contacts.append({'a':i,'b':j,'volumeMm3':hit.volume()});direct=rows[i]['parent']==j or rows[j]['parent']==i;ai=ancestors(i);aj=ancestors(j);lca=next((v for v in ai if v in aj),None)
   for c in hit.decompose():
    if c.volume()<1e-7:continue
    mm=c.to_mesh();p=mm.vert_properties[:,:3];di=min(float(np.linalg.norm(p-curves[i][0],axis=1).min()),float(np.linalg.norm(p-curves[i][-1],axis=1).min()));dj=min(float(np.linalg.norm(p-curves[j][0],axis=1).min()),float(np.linalg.norm(p-curves[j][-1],axis=1).min()))
    if direct:
     child=i if rows[i]['parent']==j else j;d=di if child==i else dj
     if d<2.:continue
    elif lca and (c^models[lca]).volume()>1e-9:continue
    elif di<1.0 and dj<1.0:continue
    remote.append({'a':i,'b':j,'volumeMm3':c.volume(),'centre':p.mean(0).tolist(),'aEndDistanceMm':di,'bEndDistanceMm':dj})
 print('Contacts audited',side,'remote',len(remote),flush=True)
(A/'docs/revision174-contacts.json').write_text(json.dumps(contacts,indent=2));(A/'docs/revision174-remote-contacts.json').write_text(json.dumps(remote,indent=2));print('REMOTE',remote,flush=True)
for side,fam in data['families'].items():
 o=md.Manifold.batch_boolean([models[i] for i in fam],md.OpType.Add);cs=sorted(o.decompose(),key=lambda c:abs(c.volume()),reverse=True);main=cs[0];mm=main.to_mesh();present={int(oid) for k,oid in enumerate(mm.run_original_id) if mm.run_index[k+1]>mm.run_index[k]};missing=[i for i in fam if idmap[i] not in present];rest=[{'volumeMm3':c.volume(),'triangles':c.num_tri()} for c in cs[1:]];print('FUSED',side,main.num_tri(),'missing',missing,'other',rest,flush=True);assert not missing;assert not [c for c in cs[1:] if c.volume()>0.001]
 np.savez_compressed(A/'anatomy/source/eca-fusion'/('fused-'+side+'.npz'),p=mm.vert_properties[:,:3],f=mm.tri_verts,run_index=mm.run_index,run_original_id=mm.run_original_id,ids=np.array(ids),start=start)
