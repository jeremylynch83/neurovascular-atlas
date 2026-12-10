from pathlib import Path
import json,numpy as np,trimesh,pymeshfix
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import factorized
A=Path(__file__).resolve().parents[1];B=A.parent/'inr-anatomy-atlas-v0.9.168';d=np.load(B/'anatomy/source/aca/fused168.npz');p=d['p'].astype(float);f=d['f'].astype(np.int64);ids=list(d['ids']);start=int(d['start']);labels=np.empty(len(f),np.int32)
for k,oid in enumerate(d['run_original_id']):labels[int(d['run_index'][k])//3:int(d['run_index'][k+1])//3]=int(oid)-start
centres=np.array([[-16,-40.5,84.5],[16,-40.5,84.5]])
def radius(v):return np.linalg.norm(v[:,None]-centres[None],axis=2).min(1)
major=np.array(['internal_carotid_' in i or 'aca_a1_' in i or 'mca_m1_' in i for i in ids])
# Conforming edge subdivision adds room for a rounded fillet at coarse lips.
refineSteps=[]
for iteration in range(3):
 mid=p[f].mean(1);local=(radius(mid)<9)&major[labels];edges=np.sort(np.concatenate([f[local][:,[0,1]],f[local][:,[1,2]],f[local][:,[2,0]]]),axis=1);edges=np.unique(edges,axis=0);edges=edges[np.linalg.norm(p[edges[:,0]]-p[edges[:,1]],axis=1)>.28]
 if not len(edges):break
 refineSteps.append((edges.copy(),np.arange(len(p),len(p)+len(edges),dtype=np.int64)));mids={tuple(e):len(p)+k for k,e in enumerate(edges)};p=np.r_[p,p[edges].mean(1)];out=[];labs=[]
 for tri,lab in zip(f,labels):
  a,b,c=map(int,tri);m=[mids.get(tuple(sorted(e)),-1) for e in [(a,b),(b,c),(c,a)]];count=sum(v>=0 for v in m)
  if count==0:ts=[tri]
  elif count==3:
   x,y,z=m;ts=[[a,x,z],[x,b,y],[z,y,c],[x,y,z]]
  else:
   # Rotate so split edges begin at AB; for two splits use AB and BC.
   rot=next(k for k in range(3) if m[k]>=0 and (count==1 or m[(k+1)%3]>=0));a,b,c=np.roll(tri,-rot);x,y,z=np.roll(m,-rot)
   ts=[[a,x,c],[x,b,c]] if count==1 else [[b,y,x],[a,x,c],[x,y,c]]
  out.extend(ts);labs.extend([lab]*len(ts))
 f=np.asarray(out,np.int64);labels=np.asarray(labs,np.int32);print('Refined',iteration,len(p),len(f),flush=True)
original=p.copy();dist=radius(p);protected=np.unique(f[~major[labels]].ravel());weight=np.clip((9-dist)/4,0,1);weight=weight*weight*(3-2*weight);weight[protected]=0;active=np.where(weight>1e-5)[0]
tri=p[f];u=tri[:,1]-tri[:,0];v=tri[:,2]-tri[:,0];area2=np.linalg.norm(np.cross(u,v),axis=1);mass=np.zeros(len(p))
for k in range(3):np.add.at(mass,f[:,k],area2/6)
rows=[];cols=[];vals=[]
for k in range(3):
 a=tri[:,(k+1)%3]-tri[:,k];b=tri[:,(k+2)%3]-tri[:,k];cot=np.clip(np.einsum('ij,ij->i',a,b)/np.maximum(area2,1e-20),0,100)*.5;i=f[:,(k+1)%3];j=f[:,(k+2)%3];rows.extend([i,j,i,j]);cols.extend([i,j,j,i]);vals.extend([cot,cot,-cot,-cot])
L=coo_matrix((np.concatenate(vals),(np.concatenate(rows),np.concatenate(cols))),shape=(len(p),len(p))).tocsr();La=L[active];Aop=La[:,active]+diags(mass[active]/(.8*weight[active]));solve=factorized(Aop.tocsc())
def smooth(q):
 out=q.copy();rhs=-La@q
 for k in range(3):out[active,k]+=solve(rhs[:,k])
 return out
for k in range(3):
 q=smooth(p);q2=smooth(q);p=q+1.02*(q-q2)
# Gentle outward compensation preserves the A1 inlet calibre after fairing.
manifest=json.load(open(B/'public/anatomy/manifest.json'));rowsById={v['id']:v for v in manifest['structures']};roots=np.array([rowsById['artery.anterior.aca_a1_'+side]['flowCourseGuide']['points'][0] for side in ['left','right']]);nearRoot=np.linalg.norm(p[:,None]-roots[None],axis=2).min(1);N=np.zeros_like(p);tri=p[f];nn=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
for k in range(3):np.add.at(N,f[:,k],nn)
N/=np.maximum(np.linalg.norm(N,axis=1)[:,None],1e-20);p+=N*(.18*np.exp(-.5*(nearRoot/2.4)**2)*weight)[:,None]
p=p.astype(np.float32)
# Repair the tightly folded legacy seam facets after the broad fairing.
from scipy.spatial import cKDTree
beforeP=p.copy();beforeF=f.copy();beforeLabels=labels.copy();rp,rf=pymeshfix.clean_from_arrays(p,f,joincomp=False,remove_smallest_components=False);rp=rp.astype(np.float32);lookup={tuple(v):k for k,v in enumerate(p)};allp=list(p);remap=[]
for v in rp:
 key=tuple(v)
 if key not in lookup:lookup[key]=len(allp);allp.append(v)
 remap.append(lookup[key])
p=np.asarray(allp,np.float32);f=np.asarray(remap,np.int64)[rf];nearest=cKDTree(beforeP[beforeF].mean(1)).query(p[f].mean(1))[1];labels=beforeLabels[nearest]
model=trimesh.Trimesh(p,f,process=True);assert model.is_watertight and model.is_winding_consistent and model.is_volume;assert len(model.split(only_watertight=False))==1
np.savez_compressed(A/'anatomy/source/aca/fused169.npz',p=p,f=f.astype(np.uint32),labels=labels,ids=np.array(ids),start=start,**{name:arr for k,(edges,midpoints) in enumerate(refineSteps) for name,arr in [(f'refine_edges_{k}',edges),(f'refine_midpoints_{k}',midpoints)]})
report={'activeVertices':len(active),'maxDisplacementMm':float(np.linalg.norm(p[:len(original)]-original,axis=1).max()),'watertight':model.is_watertight,'windingConsistent':model.is_winding_consistent,'volumeMm3':model.volume,'outsideRegionMaximumDisplacementMm':float(np.linalg.norm(p[:len(original)][dist>=9]-original[dist>=9],axis=1).max())};(A/'docs/revision169-smoothing.json').write_text(json.dumps(report,indent=2));print(report,flush=True)
