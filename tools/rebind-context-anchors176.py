from decimation176 import *
B=A.parent/'inr-anatomy-atlas-v0.9.175';M=json.load(open(A/'anatomy/generated/complete_manifest.json'));old=json.load(open(B/'anatomy/generated/complete_manifest.json'));rows={s['id']:s for s in M['structures']};oldrows={s['id']:s for s in old['structures']};og=Glb(B/'public/anatomy/models/brain-context.glb');ng=Glb(A/'public/anatomy/models/brain-context.glb');cache={};count=0
for sid,s in rows.items():
 aa=([s['surfaceAnchor']] if s.get('surfaceAnchor') else [])+s.get('secondarySurfaceAnchors',[]);oo=([oldrows[sid]['surfaceAnchor']] if oldrows[sid].get('surfaceAnchor') else [])+oldrows[sid].get('secondarySurfaceAnchors',[])
 for a,o in zip(aa,oo):
  tid=a['structureId'];node=rows[tid]['asset']['node']
  if tid not in cache:
   p,f,n=og.mesh(node);q,t,nn=ng.mesh(node);cache[tid]=(p,f,q,t,{tuple(sorted(tuple(x) for x in q[tri])):j for j,tri in enumerate(t)})
  p,f,q,t,faceMap=cache[tid];op=p[f[o['triangleIndex']]];j=faceMap[tuple(sorted(tuple(x) for x in op))];weights={tuple(x):v for x,v in zip(op,o['barycentric'])};a['triangleIndex']=j;a['barycentric']=[weights[tuple(x)] for x in q[t[j]]];assert np.max(np.abs(np.array(a['barycentric'])@q[t[j]]-o['position']))<1e-4;count+=1
(A/'anatomy/generated/complete_manifest.json').write_text(json.dumps(M,indent=2));print('Rebound exact decoded anchor triangles',count)
