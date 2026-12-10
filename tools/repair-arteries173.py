"""Separate pinched vertex fans and coincident float32 edges without deleting faces."""
from pathlib import Path
import sys,json,hashlib,struct,numpy as np,trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
A=Path(__file__).resolve().parents[1];B=A.parent/'inr-anatomy-atlas-v0.9.172';sys.path.insert(0,str(A/'tools/foramina'));from geometry import Glb
from arterial_topology173 import audit, repair
M=json.load(open(B/'anatomy/generated/complete_manifest.json'));rows={s['id']:s for s in M['structures']};sur=json.load(open(B/'public/anatomy/dsa-surfaces.json'));oldflow=json.load(open(B/'public/anatomy/dsa-flow.json'))['entries'];source=json.load(open(A/'anatomy/source/repair173/targets.json'));ids=source['ids'];reports=[];hashChanges={}

def compact(path):
 b=path.read_bytes();jlen=struct.unpack_from('<I',b,12)[0];doc=json.loads(b[20:20+jlen]);binary=b[28+jlen:];live=set()
 for mesh in doc['meshes']:
  for pr in mesh['primitives']:live.update(pr['attributes'].values());live.add(pr['indices'])
 amap={old:k for k,old in enumerate(sorted(live))};acc=[doc['accessors'][j] for j in sorted(live)];views=sorted({a['bufferView'] for a in acc});vmap={old:k for k,old in enumerate(views)};newbin=bytearray();newviews=[];logical=0
 for vi in views:
  v=doc['bufferViews'][vi].copy();v['extensions']=json.loads(json.dumps(v.get('extensions',{})));e=v.get('extensions',{}).get('EXT_meshopt_compression');newbin.extend(b'\0'*((-len(newbin))%4));off=len(newbin)
  if e:
   newbin.extend(binary[e['byteOffset']:e['byteOffset']+e['byteLength']]);e.update(buffer=0,byteOffset=off);logical=(logical+3)//4*4;v.update(buffer=1,byteOffset=logical);logical+=v['byteLength']
  else:newbin.extend(binary[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]);v.update(buffer=0,byteOffset=off)
  newviews.append(v)
 for a in acc:a['bufferView']=vmap[a['bufferView']]
 for mesh in doc['meshes']:
  for pr in mesh['primitives']:pr['indices']=amap[pr['indices']];pr['attributes']={k:amap[v] for k,v in pr['attributes'].items()}
 doc['accessors']=acc;doc['bufferViews']=newviews;newbin.extend(b'\0'*((-len(newbin))%4));doc['buffers']=[{'byteLength':len(newbin)},{'byteLength':logical,'extensions':{'EXT_meshopt_compression':{'fallback':True}}}];jj=json.dumps(doc,separators=(',',':')).encode();jj+=b' '*((-len(jj))%4);path.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(jj)+len(newbin))+struct.pack('<II',len(jj),0x4e4f534a)+jj+struct.pack('<II',len(newbin),0x004e4942)+newbin);return hashlib.sha256(path.read_bytes()).hexdigest()
for file in ['models/complete-circulation.glb','models/complete-anastomoses.glb']:
 g=Glb(B/'public/anatomy'/file);g.path=A/'public/anatomy'/file;selected=[i for i in ids if rows[i]['asset']['file']==file]
 for k,i in enumerate(selected):
  p,f,_=g.mesh(rows[i]['asset']['node']);q,t,rec=repair(p,f,173+k);wall=trimesh.Trimesh(q,t,process=False);trimesh.repair.fix_winding(wall);t=np.asarray(wall.faces,np.uint32);assert wall.is_winding_consistent;g.replace(rows[i]['asset']['node'],q,t);rec.update(id=i,file=file)
  if i in sur['entries']:
   e=sur['entries'][i];fl=set(e['flips']);rm=set(e['removed']);sf=np.asarray([v[[0,2,1]] if e['reverse']!=(j in fl) else v for j,v in enumerate(f) if j not in rm],np.uint32).reshape(-1,3);sp=np.r_[p,np.asarray(e['extra']).reshape(-1,3)];sf=np.r_[sf,np.asarray(e['caps']).reshape(-1,3)];sp,sf,srec=repair(sp,sf,1173+k);tm=trimesh.Trimesh(sp,sf,process=True);trimesh.repair.fix_normals(tm,multibody=True);sp=np.asarray(tm.vertices,np.float32);sf=np.asarray(tm.faces,np.uint32);assert tm.is_watertight and tm.is_winding_consistent and tm.is_volume,(i,tm.is_watertight,tm.is_winding_consistent,tm.volume);rec['contrastProxy']=srec
   pool={tuple(v):j for j,v in enumerate(q)};extra=[];mp=[]
   for v in sp:
    key=tuple(v)
    if key not in pool:pool[key]=len(q)+len(extra);extra.append(v.tolist())
    mp.append(pool[key])
   proxy=np.asarray(mp,np.uint32)[sf];raw={tuple(sorted(map(int,v))):j for j,v in enumerate(t)};ret=set();flips=[];caps=[]
   for tri in proxy:
    j=raw.get(tuple(sorted(map(int,tri))))
    if j is None:caps.extend(tri.tolist())
    else:
     ret.add(j)
     if not any(np.array_equal(tri,np.roll(t[j],a)) for a in range(3)):flips.append(j)
   sur['entries'][i]={'vertexCount':len(q),'extra':extra,'reverse':False,'flips':flips,'removed':[j for j in range(len(t)) if j not in ret],'caps':caps,'faces':len(sf),'volumeMm3':float(tm.volume)}
  guide=rows[i].get('flowCourseGuide',{}).get('points',oldflow.get(i,{}).get('points'))
  if guide:rows[i]['flowCourseGuide']={'geometrySha256':'pending','points':guide}
  reports.append(rec);print('REPAIRED',i,'shift',rec['maximumVertexDisplacementMm'],flush=True)
 oldh=hashlib.sha256((B/'public/anatomy'/file).read_bytes()).hexdigest();g.save();del g;h=compact(A/'public/anatomy'/file);hashChanges[oldh]=h;sur['sourceHashes'][file]=h;sur['assetRevisions'][file]=h[:20];decoded=Glb(A/'public/anatomy'/file)
 for i in selected:
  q,t,_=decoded.mesh(rows[i]['asset']['node']);assert audit(q,t)['nonManifoldEdges']==0 and audit(q,t)['disconnectedVertexFans']==0
  rows[i].setdefault('anatomy',{}).update(bounds=[q.min(0).tolist(),q.max(0).tolist()],centroid=q.mean(0).tolist(),positionSha256=hashlib.sha256(np.asarray(q,'<f4').tobytes()).hexdigest(),indicesSha256=hashlib.sha256(np.asarray(t,'<u4').tobytes()).hexdigest())
  if rows[i].get('flowCourseGuide'):rows[i]['flowCourseGuide']['geometrySha256']=hashlib.sha256(np.asarray(q,'<f4').tobytes()+np.asarray(t,'<u4').tobytes()).hexdigest()
 del decoded

def rebound(x):
 if isinstance(x,str):return hashChanges.get(x,x)
 if isinstance(x,list):return [rebound(v) for v in x]
 if isinstance(x,dict):return {k:rebound(v) for k,v in x.items()}
 return x
M=rebound(M);M['release']='0.9.173'
for file in ['models/complete-circulation.glb','models/complete-anastomoses.glb']:
 h=hashlib.sha256((A/'public/anatomy'/file).read_bytes()).hexdigest();M.setdefault('assetRevisions',{})[file]=h[:20];M.setdefault('assetByteSizes',{})[file]=(A/'public/anatomy'/file).stat().st_size
(A/'anatomy/generated/complete_manifest.json').write_text(json.dumps(M,indent=2));(A/'public/anatomy/dsa-surfaces.json').write_text(json.dumps(sur));v=rebound(json.load(open(B/'public/anatomy/vessel-courses.json')));v['release']='0.9.173';v['courses']=[s['vesselCourse'] for s in M['structures'] if s.get('vesselCourse')];(A/'public/anatomy/vessel-courses.json').write_text(json.dumps(v));(A/'docs/revision173-repairs.json').write_text(json.dumps(reports,indent=2))
