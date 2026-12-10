from pathlib import Path
import numpy as np,trimesh,manifold3d as md,json
A=Path(__file__).resolve().parents[1];d=np.load(A/'anatomy/source/posterior/fused170.npz');ids=[str(i) for i in d['ids']];post=set(d['posterior']);report=[]
for k,i in enumerate(ids):
 if i not in post:continue
 path=A/'anatomy/source/posterior'/('part-'+str(k)+'.npz');z=np.load(path);p,f=z['p'],z['f'];t=trimesh.Trimesh(p,f,process=True)
 if t.is_watertight and t.is_winding_consistent and t.is_volume:continue
 raw=trimesh.Trimesh(p,f,process=False);assert raw.is_watertight,(i,'raw topology open')
 unique,inv,cnt=np.unique(p,axis=0,return_inverse=True,return_counts=True);bad=np.where(cnt[inv]>1)[0];cent=p[f].mean(1);vec=np.zeros(p.shape,float);count=np.zeros(len(p),int)
 for j in range(3):np.add.at(vec,f[:,j],cent);np.add.at(count,f[:,j],1)
 vec=vec/np.maximum(1,count)[:,None]-p;vec/=np.maximum(np.linalg.norm(vec,axis=1),1e-20)[:,None];rng=np.random.default_rng(170+k);jitter=rng.normal(size=(len(bad),3));jitter/=np.linalg.norm(jitter,axis=1)[:,None]
 for tol in [.00003,.0001,.0003]:
  q=p.copy();q[bad]+=tol*(vec[bad]+.35*jitter);t=trimesh.Trimesh(q,f,process=True)
  if t.is_watertight and t.is_winding_consistent and t.is_volume:
   obj=md.Manifold(md.Mesh(t.vertices.astype(np.float32),t.faces.astype(np.uint32)));assert obj.status()==md.Error.NoError,i
   np.savez_compressed(path,p=q,f=f);report.append({'id':i,'maximumDeviationMm':float(np.linalg.norm(q-p,axis=1).max()),'verticesAdjusted':len(bad)});print('Proxy',i,tol,flush=True);break
 else:raise RuntimeError(i+' proxy float32 repair failed')
(A/'docs/revision170-proxy-cleanup.json').write_text(json.dumps(report,indent=2));print('Proxy cleanup',len(report),flush=True)
