from decimation176 import *
import hashlib,struct,base64
from scipy.spatial import cKDTree
B=A.parent/'inr-anatomy-atlas-v0.9.175';M=json.load(open(A/'anatomy/generated/complete_manifest.json'));rows={s['id']:s for s in M['structures']};reports=json.load(open(A/'docs/revision176-context-candidates.json'));changes=[];hashes={}
for file in ['models/brain-context.glb','models/craniofacial.glb']:
 g=Glb(B/'public/anatomy'/file);g.path=A/'public/anatomy'/file;count=0
 for rec in [r for r in reports if r['file']==file]:
  if rec['new']==rec['old']:continue
  i=rec['id'];s=rows[i];d=np.load(A/'.build-cache/extra176'/(i+'.npz'));q,t=d['p'],d['f'];p,f,n=g.mesh(s['asset']['node']);nn=n[cKDTree(p).query(q)[1]]
  # Landmark triangles retain exact positions, barycentric weights and winding.
  faceMap={tuple(sorted(tuple(x) for x in q[tri])):j for j,tri in enumerate(t)}
  for row in rows.values():
   for a in ([row['surfaceAnchor']] if row.get('surfaceAnchor') else [])+row.get('secondarySurfaceAnchors',[]):
    if a['structureId']!=i:continue
    oldtri=p[f[a['triangleIndex']]];j=faceMap[tuple(sorted(tuple(x) for x in oldtri))];newtri=q[t[j]];weights={tuple(x):v for x,v in zip(oldtri,a['barycentric'])};a['triangleIndex']=j;a['barycentric']=[weights[tuple(x)] for x in newtri]
  g.replace(s['asset']['node'],q,t,nn);nq=np.zeros((len(q),4),dtype='<i2');nq[:,:3]=np.rint(np.clip(nn,-1,1)*32767).astype(np.int16);view=len(g.doc['bufferViews']);g.doc['bufferViews'].append({'target':34962});g.pending.append((view,{'bytes':base64.b64encode(nq.tobytes()).decode(),'count':len(q),'stride':8,'mode':'ATTRIBUTES'}));acc=len(g.doc['accessors']);g.doc['accessors'].append({'bufferView':view,'componentType':5122,'normalized':True,'count':len(q),'type':'VEC3'});g.doc['meshes'][g.nodes[s['asset']['node']]['mesh']]['primitives'][0]['attributes']['NORMAL']=acc
  s.setdefault('anatomy',{}).update(bounds=[q.min(0).tolist(),q.max(0).tolist()],centroid=q.mean(0).tolist(),positionSha256=hashlib.sha256(np.asarray(q,'<f4').tobytes()).hexdigest(),indicesSha256=hashlib.sha256(np.asarray(t,'<u4').tobytes()).hexdigest());changes.append(rec);count+=1
 if not count:continue
 oldh=hashlib.sha256((B/'public/anatomy'/file).read_bytes()).hexdigest();g.save();src=(A/'tools/repair-arteries173.py').read_text();exec(src[src.index('def compact('):src.index("for file in ['models/complete-circulation.glb'")]);h=compact(A/'public/anatomy'/file);hashes[oldh]=h;M.setdefault('assetRevisions',{})[file]=h[:20];M.setdefault('assetByteSizes',{})[file]=(A/'public/anatomy'/file).stat().st_size;print('Context written',file,count,flush=True)
def rebound(x):
 if isinstance(x,str):return hashes.get(x,x)
 if isinstance(x,list):return [rebound(v) for v in x]
 if isinstance(x,dict):return {k:rebound(v) for k,v in x.items()}
 return x
M=rebound(M);(A/'anatomy/generated/complete_manifest.json').write_text(json.dumps(M,indent=2));v=json.load(open(A/'public/anatomy/vessel-courses.json'));v=rebound(v);v['courses']=[s['vesselCourse'] for s in M['structures'] if s.get('vesselCourse')];(A/'public/anatomy/vessel-courses.json').write_text(json.dumps(v));(A/'docs/revision176-context-changes.json').write_text(json.dumps(changes,indent=2))
