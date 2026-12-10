from decimation176 import *
import hashlib,struct,base64
B=A.parent/'inr-anatomy-atlas-v0.9.175';M=json.load(open(A/'anatomy/generated/complete_manifest.json'));rows={s['id']:s for s in M['structures']};sur=json.load(open(B/'public/anatomy/dsa-surfaces.json'));file='models/complete-circulation.glb';g=Glb(B/'public/anatomy'/file);g.path=A/'public/anatomy'/file;results=json.load(open(A/'docs/revision176-candidates.json'));ids=[v['id'] for v in results];data={i:dict(np.load(A/'.build-cache/reduction176'/(str(k)+'.npz'))) for k,i in enumerate(ids)};reverted=json.load(open(A/'docs/revision176-protected-joins.json'));checks=[];sharedN={}
groups={'cerebral':[i for i in ids if rows[i].get('vesselCourse',{}).get('meshQuality',{}).get('networkId')=='ica-aca-mca-168']}
for side,root in [('right','artery.carotid.external.right'),('left','artery.carotid.external.right.left')]:
 fam={root}
 while True:
  n=len(fam);fam.update(i for i in ids if rows[i].get('parent') in fam and rows[i].get('displayGroup')!='anastomoses')
  if n==len(fam):break
 groups['eca-'+side]=sorted(fam)
verified={r['name']:r for r in json.load(open(A/'.build-cache/verified176.json'))}
for name,group in groups.items():
 sizes=[len(data[i]['p']) for i in group];off=np.r_[0,np.cumsum(sizes)];p,inv=np.unique(np.concatenate([data[i]['p'] for i in group]).astype(np.float32),axis=0,return_inverse=True);f=inv[np.concatenate([data[i]['f']+off[k] for k,i in enumerate(group)])];N=normals(p,f)
 for k,i in enumerate(group):sharedN[i]=N[inv[off[k]:off[k+1]]]
 checks.append(verified[name]);print('Previously verified',name,flush=True)
# Preserve branch labels and build a separate closed isolation proxy for each.
oldflow=json.load(open(B/'public/anatomy/dsa-flow.json'))['entries'];changed=[]
for k,i in enumerate(ids):
 if i not in sur['entries']:continue
 z=data[i];q,t=z['p'],z['f'];op,of,on=g.mesh(rows[i]['asset']['node']);changedWall=not(np.array_equal(q,op) and np.array_equal(t,of)) or (i in sharedN and not np.allclose(sharedN[i],on,atol=1/32767));sq,st=z['proxyP'],z['proxyF'];sp,sf=proxy(op,of,sur['entries'][i]);changedProxy=not(np.array_equal(sq,sp) and np.array_equal(st,sf))
 if not changedWall and not changedProxy:continue
 if changedWall:
  nn=sharedN.get(i,normals(q,t));g.replace(rows[i]['asset']['node'],q,t,nn)
  nq=np.zeros((len(q),4),dtype='<i2');nq[:,:3]=np.rint(np.clip(nn,-1,1)*32767).astype(np.int16);view=len(g.doc['bufferViews']);g.doc['bufferViews'].append({'target':34962});g.pending.append((view,{'bytes':base64.b64encode(nq.tobytes()).decode(),'count':len(q),'stride':8,'mode':'ATTRIBUTES'}));acc=len(g.doc['accessors']);g.doc['accessors'].append({'bufferView':view,'componentType':5122,'normalized':True,'count':len(q),'type':'VEC3'});g.doc['meshes'][g.nodes[rows[i]['asset']['node']]['mesh']]['primitives'][0]['attributes']['NORMAL']=acc
 pool={tuple(v):j for j,v in enumerate(q)};extra=[];mp=[]
 for v in sq:
  key=tuple(v)
  if key not in pool:pool[key]=len(q)+len(extra);extra.append(v.tolist())
  mp.append(pool[key])
 pf=np.asarray(mp,np.uint32)[st];raw={tuple(sorted(map(int,v))):j for j,v in enumerate(t)};ret=set();fl=[];caps=[]
 for tri in pf:
  j=raw.get(tuple(sorted(map(int,tri))))
  if j is None:caps.extend(tri.tolist())
  else:
   ret.add(j)
   if tuple(tri) not in (tuple(t[j]),tuple(t[j][[1,2,0]]),tuple(t[j][[2,0,1]])):fl.append(j)
 sur['entries'][i]={'vertexCount':len(q),'extra':extra,'reverse':False,'flips':fl,'removed':[j for j in range(len(t)) if j not in ret],'caps':caps,'faces':len(st),'volumeMm3':float(trimesh.Trimesh(sq,st,process=False).volume)}
 if i=='artery.anterior.meningohypophyseal_trunk_left':sur['entries'][i]={'vertexCount':len(q),'extra':sq.tolist(),'reverse':False,'flips':[],'removed':list(range(len(t))),'caps':(st+len(q)).ravel().tolist(),'faces':len(st),'volumeMm3':float(trimesh.Trimesh(sq,st,process=False).volume)}
 changed.append(i)
 s=rows[i];s.setdefault('flowCourseGuide',{'points':oldflow[i]['points']});s['flowCourseGuide']['geometrySha256']=hashlib.sha256(np.asarray(q,'<f4').tobytes()+np.asarray(t,'<u4').tobytes()).hexdigest();s.setdefault('anatomy',{}).update(bounds=[q.min(0).tolist(),q.max(0).tolist()],centroid=q.mean(0).tolist(),positionSha256=hashlib.sha256(np.asarray(q,'<f4').tobytes()).hexdigest(),indicesSha256=hashlib.sha256(np.asarray(t,'<u4').tobytes()).hexdigest())
g.save();del g
src=(A/'tools/repair-arteries173.py').read_text();exec(src[src.index('def compact('):src.index("for file in ['models/complete-circulation.glb'")]);h=compact(A/'public/anatomy'/file)
decoded=Glb(A/'public/anatomy'/file)
for i in changed:
 s=rows[i];q,t,n=decoded.mesh(s['asset']['node']);s['flowCourseGuide']['geometrySha256']=hashlib.sha256(np.asarray(q,'<f4').tobytes()+np.asarray(t,'<u4').tobytes()).hexdigest();s['anatomy']['indicesSha256']=hashlib.sha256(np.asarray(t,'<u4').tobytes()).hexdigest()
for s in rows.values():
 if s.get('asset',{}).get('file')==file and s.get('vesselCourse'):
  c=s['vesselCourse'];c['geometrySha256']=h
  if 'fusion168' in c.get('fitting',{}):c['fitting']['fusion168']['geometrySha256']=h
M['release']='0.9.176';M.setdefault('assetRevisions',{})[file]=h[:20];M.setdefault('assetByteSizes',{})[file]=(A/'public/anatomy'/file).stat().st_size;sur['sourceHashes'][file]=h;sur['assetRevisions'][file]=h[:20];(A/'anatomy/generated/complete_manifest.json').write_text(json.dumps(M,indent=2));(A/'public/anatomy/dsa-surfaces.json').write_text(json.dumps(sur));v=json.load(open(B/'public/anatomy/vessel-courses.json'));v['release']='0.9.176';v['brainRegistration']=M['brainRegistration'];v['courses']=[s['vesselCourse'] for s in M['structures'] if s.get('vesselCourse')];(A/'public/anatomy/vessel-courses.json').write_text(json.dumps(v));(A/'docs/revision176-network-checks.json').write_text(json.dumps({'groups':checks,'reverted':reverted,'changed':changed,'oldBytes':(B/'public/anatomy'/file).stat().st_size,'newBytes':(A/'public/anatomy'/file).stat().st_size},indent=2));print('WRITTEN',len(changed),'parts',checks,flush=True)
