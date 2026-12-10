from pathlib import Path
import sys,json,numpy as np,trimesh
A=Path(__file__).resolve().parents[1];sys.path.insert(0,str(A/'tools/foramina'));from geometry import Glb
from arterial_topology173 import audit,repair
M=json.load(open(A/'public/anatomy/manifest.json'));rows={s['id']:s for s in M['structures']};sur=json.load(open(A/'public/anatomy/dsa-surfaces.json'));checks=json.load(open(A/'docs/revision173-all-proxy-topology.json'));ids=json.load(open(A/'anatomy/source/repair173/isolation-targets.json'));g=Glb(A/'public/anatomy/models/complete-circulation.glb');report=[]
for k,i in enumerate(ids):
 p,f,_=g.mesh(rows[i]['asset']['node']);e=sur['entries'][i];fl=set(e['flips']);rm=set(e['removed']);sf=np.asarray([t[[0,2,1]] if e['reverse']!=(j in fl) else t for j,t in enumerate(f) if j not in rm],np.uint32).reshape(-1,3);sp=np.r_[p,np.asarray(e['extra']).reshape(-1,3)];sf=np.r_[sf,np.asarray(e['caps'],np.uint32).reshape(-1,3)];sp,sf,r=repair(sp,sf,2173+k);tm=trimesh.Trimesh(sp,sf,process=True);trimesh.repair.fix_normals(tm,multibody=True);sp=np.asarray(tm.vertices,np.float32);sf=np.asarray(tm.faces,np.uint32);assert tm.is_watertight and tm.is_winding_consistent and tm.is_volume,i;r['id']=i;assert audit(sp,sf)['disconnectedVertexFans']==0
 pool={tuple(v):j for j,v in enumerate(p.astype(np.float32))};extra=[];mp=[]
 for v in sp:
  key=tuple(v)
  if key not in pool:pool[key]=len(p)+len(extra);extra.append(v.tolist())
  mp.append(pool[key])
 proxy=np.asarray(mp,np.uint32)[sf];raw={tuple(sorted(map(int,t))):j for j,t in enumerate(f)};ret=set();flips=[];caps=[]
 for tri in proxy:
  j=raw.get(tuple(sorted(map(int,tri))))
  if j is None:caps.extend(tri.tolist())
  else:
   ret.add(j)
   if not any(np.array_equal(tri,np.roll(f[j],a)) for a in range(3)):flips.append(j)
 sur['entries'][i]={'vertexCount':len(p),'extra':extra,'reverse':False,'flips':flips,'removed':[j for j in range(len(f)) if j not in ret],'caps':caps,'faces':len(sf),'volumeMm3':float(tm.volume)};report.append(r);print('REPAIRED PROXY',i,flush=True)
(A/'public/anatomy/dsa-surfaces.json').write_text(json.dumps(sur));(A/'docs/revision173-isolation-repairs.json').write_text(json.dumps(report,indent=2));change=A/'anatomy/source/foramina/revision173-flow-changes.json';change.write_text(json.dumps(sorted(set(json.load(open(change)))|set(ids))))
