from pathlib import Path
import numpy as np,trimesh,json,manifold3d as md
A=Path(__file__).resolve().parents[1];z=np.load(A/'anatomy/source/posterior/fused170.npz');d={k:z[k] for k in z.files};p=d['p'].astype(np.float32);f=d['f'];raw=trimesh.Trimesh(p,f,process=False);print('Raw topology',raw.is_watertight,raw.is_winding_consistent,flush=True)
unique,inv,cnt=np.unique(p,axis=0,return_inverse=True,return_counts=True);bad=np.where(cnt[inv]>1)[0];print('Coincident verts',len(bad),'sets',int((cnt>1).sum()),flush=True)
cent=p[f].mean(1);vec=np.zeros(p.shape,float);count=np.zeros(len(p),int)
for j in range(3):np.add.at(vec,f[:,j],cent);np.add.at(count,f[:,j],1)
vec=vec/np.maximum(1,count)[:,None]-p;norm=np.linalg.norm(vec,axis=1);vec/=np.maximum(norm,1e-20)[:,None]
rng=np.random.default_rng(170);jitter=rng.normal(size=(len(bad),3));jitter/=np.linalg.norm(jitter,axis=1)[:,None]
for eps in [.00003,.0001,.0003]:
 q=p.copy();q[bad]+=eps*(vec[bad]+.35*jitter);t=trimesh.Trimesh(q,f,process=True);print(eps,t.is_watertight,t.is_winding_consistent,t.is_volume,len(t.vertices),flush=True)
 if t.is_watertight and t.is_winding_consistent and t.is_volume:
  obj=md.Manifold(md.Mesh(t.vertices.astype(np.float32),t.faces.astype(np.uint32)));print('Reimport',obj.status(),flush=True)
  if obj.status()!=md.Error.NoError:continue
  d['p']=q;np.savez_compressed(A/'anatomy/source/posterior/fused170.npz',**d);(A/'docs/revision170-export-cleanup.json').write_text(json.dumps({'method':'Resolve coincident float32 contact vertices towards their own incident-face centroids','verticesMoved':len(bad),'maximumDisplacementMm':float(np.linalg.norm(q-p,axis=1).max()),'watertightFloat32':True,'triangles':len(f)},indent=2));break
