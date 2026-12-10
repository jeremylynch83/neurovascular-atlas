from pathlib import Path
import sys,json,numpy as np
A=Path(__file__).resolve().parents[1];sys.path.insert(0,str(A/'tools'));sys.path.insert(0,str(A/'tools/foramina'));from arterial_topology173 import audit
from geometry import Glb
M=json.load(open(A/'public/anatomy/manifest.json'));sur=json.load(open(A/'public/anatomy/dsa-surfaces.json'));rows={s['id']:s for s in M['structures']};report=[]
for file in ['models/complete-circulation.glb']:
 g=Glb(A/'public/anatomy'/file)
 for i,e in sur['entries'].items():
  if i not in rows or rows[i].get('asset',{}).get('file')!=file:continue
  p,f,_=g.mesh(rows[i]['asset']['node']);fl=set(e['flips']);rm=set(e['removed']);sf=np.asarray([t[[0,2,1]] if e['reverse']!=(j in fl) else t for j,t in enumerate(f) if j not in rm],np.uint32).reshape(-1,3);sp=np.r_[p,np.asarray(e['extra']).reshape(-1,3)];sf=np.r_[sf,np.asarray(e['caps'],np.uint32).reshape(-1,3)];r={'id':i,**audit(sp,sf)};report.append(r)
  if r['boundaryEdges'] or r['nonManifoldEdges'] or r['disconnectedVertexFans'] or r['degenerateIndexTriangles']:print('FLAG',r,flush=True)
  if len(report)%100==0:print('CHECKED',len(report),flush=True)
(A/'docs/revision173-all-proxy-topology.json').write_text(json.dumps(report,indent=2));print('DONE',len(report),flush=True)

bad=[r for r in report if r["boundaryEdges"] or r["nonManifoldEdges"] or r["disconnectedVertexFans"] or r["degenerateIndexTriangles"]]
assert not bad,bad
