from pathlib import Path
import sys,json,numpy as np,trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
A=Path(__file__).resolve().parents[1];sys.path.insert(0,str(A/'tools'));from arterial_topology173 import audit,repair
reports=[]
for side in ['right','left']:
 path=A/'anatomy/source/eca-fusion'/('fused-'+side+'.npz');z=np.load(path);d={k:z[k] for k in z.files};p=d['p'];f=d['f'];before=audit(p,f);print('Before',side,before,flush=True)
 if before['nonManifoldEdges'] or before['disconnectedVertexFans'] or before['degenerateIndexTriangles']:
  p,f,rec=repair(p,f,3174 if side=='right' else 4174)
 else:rec={'before':before,'after':before,'maximumVertexDisplacementMm':0.}
 tm=trimesh.Trimesh(p,f,process=False);assert tm.is_watertight and tm.is_winding_consistent and tm.is_volume
 a=np.r_[f[:,0],f[:,0]];b=np.r_[f[:,1],f[:,2]];cc=int(connected_components(coo_matrix((np.ones(len(a),np.uint8),(a,b)),shape=(len(p),len(p))).tocsr(),directed=False,return_labels=False));assert cc==1,(side,cc)
 d.update(p=p,f=f);np.savez_compressed(path,**d);rec.update(side=side,components=cc,watertight=True,windingConsistent=True,positiveVolume=True,volumeMm3=float(tm.volume),eulerNumber=tm.euler_number);reports.append(rec);print('Cleaned',side,rec['after'],flush=True)
(A/'docs/revision174-network-topology.json').write_text(json.dumps(reports,indent=2))
data=json.load(open(A/'anatomy/source/eca-fusion/inputs.json'));proxies=[]
for k,i in enumerate(data['ids']):
 path=A/'anatomy/source/eca-fusion'/('part-'+str(k)+'.npz');z=np.load(path);p,f=z['p'],z['f'];vi,iv=np.unique(f.ravel(),return_inverse=True);p=p[vi];f=iv.reshape(-1,3).astype(np.uint32);before=audit(p,f)
 if before['nonManifoldEdges'] or before['disconnectedVertexFans'] or before['degenerateIndexTriangles']:p,f,rec=repair(p,f,5174+k)
 else:rec={'before':before,'after':before,'maximumVertexDisplacementMm':0.}
 tm=trimesh.Trimesh(p,f,process=True);trimesh.repair.fix_normals(tm,multibody=True);assert tm.is_watertight and tm.is_winding_consistent and tm.is_volume,(i,tm.is_watertight,tm.is_winding_consistent,tm.volume);p=np.asarray(tm.vertices,np.float32);f=np.asarray(tm.faces,np.uint32);assert audit(p,f)['disconnectedVertexFans']==0
 np.savez_compressed(path,p=p,f=f);rec['id']=i;proxies.append(rec)
 if k%40==0:print('Proxy',k,flush=True)
(A/'docs/revision174-isolation-topology.json').write_text(json.dumps(proxies,indent=2))
