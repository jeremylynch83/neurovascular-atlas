from pathlib import Path
import sys,json,hashlib,base64,struct,numpy as np,trimesh
A=Path(__file__).resolve().parents[1];B=A.parent/'inr-anatomy-atlas-v0.9.173';sys.path.insert(0,str(A/'tools/foramina'));from geometry import Glb,normals
sys.path.insert(0,str(A/'tools'));from arterial_topology173 import audit
M=json.load(open(B/'anatomy/generated/complete_manifest.json'));rows={s['id']:s for s in M['structures']};sur=json.load(open(B/'public/anatomy/dsa-surfaces.json'));data=json.load(open(A/'anatomy/source/eca-fusion/inputs.json'));ids=data['ids'];start=data['start'];idmap={i:start+k for k,i in enumerate(ids)};g=Glb(B/'public/anatomy/models/complete-circulation.glb');g.path=A/'public/anatomy/models/complete-circulation.glb';guides=json.load(open(A/'anatomy/source/eca-fusion/guide-output.json'));parts=[];sourceP=[];sourceF=[];offset=0
for side,fam in data['families'].items():
 d=np.load(A/'anatomy/source/eca-fusion'/('fused-'+side+'.npz'));p=d['p'];f=d['f'];lab=np.empty(len(f),np.uint32)
 for k,oid in enumerate(d['run_original_id']):lab[int(d['run_index'][k])//3:int(d['run_index'][k+1])//3]=oid
 N=normals(p,f)
 for i in fam:
  owned=f[lab==idmap[i]];assert len(owned)>0,i;vi,inv=np.unique(owned.ravel(),return_inverse=True);q=p[vi];t=inv.reshape(-1,3).astype(np.uint32);g.replace(rows[i]['asset']['node'],q,t,N[vi])
  # Normalised signed 16-bit normals keep shared lighting precise and compact.
  nq=np.zeros((len(vi),4),dtype='<i2');nq[:,:3]=np.rint(np.clip(N[vi],-1,1)*32767).astype(np.int16);view=len(g.doc['bufferViews']);g.doc['bufferViews'].append({'target':34962});g.pending.append((view,{'bytes':base64.b64encode(nq.tobytes()).decode(),'count':len(nq),'stride':8,'mode':'ATTRIBUTES'}));acc=len(g.doc['accessors']);g.doc['accessors'].append({'bufferView':view,'componentType':5122,'normalized':True,'count':len(nq),'type':'VEC3'});g.doc['meshes'][g.nodes[rows[i]['asset']['node']]['mesh']]['primitives'][0]['attributes']['NORMAL']=acc
  shape=np.load(A/'anatomy/source/eca-fusion'/('part-'+str(ids.index(i))+'.npz'));sp=np.asarray(shape['p'],np.float32);sf=shape['f'];pool={tuple(v):j for j,v in enumerate(q)};extra=[];mp=[]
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
  sur['entries'][i]={'vertexCount':len(q),'extra':extra,'reverse':False,'flips':flips,'removed':[j for j in range(len(t)) if j not in ret],'caps':caps,'faces':len(sf),'volumeMm3':float(trimesh.Trimesh(sp,sf,process=False).volume)}
  s=rows[i];s['flowCourseGuide']={'geometrySha256':'pending','points':guides[i]};c=s['vesselCourse'];c['radiusPolicy']='fuse-reviewed-network-wall';c.setdefault('fitting',{})['fusion168']={'networkId':'eca-bilateral-174','method':'Boolean union of reviewed walls','geometrySha256':'pending'};c['fitting']['eca174']={'side':side,'sourceRelease':'0.9.173','preserves':'named branches, catalogue attachments, distal tips and potential channels','normalStorage':'normalised int16 shared vertex normals'};c['meshQuality']={'networkId':'eca-bilateral-174','watertightScope':'combined exterior network wall','individualParts':'shared-border exterior patches','junctions':'Boolean-unioned; internal caps removed','DSAisolation':'separately closed per-part proxy'};parts.append({'id':i,'side':side,'vertices':len(q),'exteriorTriangles':len(t),'isolationTriangles':len(sf)});print('Written',len(parts),flush=True) if len(parts)%30==0 else None
 # Save a full-resolution closed volume for each side.
 trimesh.Trimesh(p,f,process=False).export(A/f'anatomy/generated/eca-{side}-watertight.stl')
oldh=hashlib.sha256((B/'public/anatomy/models/complete-circulation.glb').read_bytes()).hexdigest();g.save();del g;print('Saved source',flush=True)
# Compact away the obsolete accessors created by the edit.
s=(A/'tools/repair-arteries173.py').read_text();exec(s[s.index('def compact('):s.index("for file in ['models/complete-circulation.glb'")]);path=A/'public/anatomy/models/complete-circulation.glb';h=compact(path);decoded=Glb(path)
for s in rows.values():
 if s.get('asset',{}).get('file')!='models/complete-circulation.glb':continue
 c=s.get('vesselCourse')
 if c:
  c['geometrySha256']=h
  if 'fusion168' in c.get('fitting',{}):c['fitting']['fusion168']['geometrySha256']=h
 if s['id'] in ids:
  q,t,n=decoded.mesh(s['asset']['node']);s['flowCourseGuide']['geometrySha256']=hashlib.sha256(np.asarray(q,'<f4').tobytes()+np.asarray(t,'<u4').tobytes()).hexdigest();s.setdefault('anatomy',{}).update(bounds=[q.min(0).tolist(),q.max(0).tolist()],centroid=q.mean(0).tolist(),positionSha256=hashlib.sha256(np.asarray(q,'<f4').tobytes()).hexdigest(),indicesSha256=hashlib.sha256(np.asarray(t,'<u4').tobytes()).hexdigest())
# Verify exact decoded surfaces, including the independent closed isolation walls.
checks=[]
for side,fam in data['families'].items():
 pp=[];ff=[];off=0
 for i in fam:
  q,t,_=decoded.mesh(rows[i]['asset']['node']);pp.append(q);ff.append(t+off);off+=len(q)
 p,inv=np.unique(np.concatenate(pp).astype(np.float32),axis=0,return_inverse=True);f=inv[np.concatenate(ff)];report=audit(p,f);assert report['boundaryEdges']==0 and report['nonManifoldEdges']==0 and report['disconnectedVertexFans']==0 and report['degenerateIndexTriangles']==0,(side,report);m=trimesh.Trimesh(p,f,process=False);assert m.is_watertight and m.is_winding_consistent and m.is_volume
 d=np.load(A/'anatomy/source/eca-fusion'/('fused-'+side+'.npz'));assert len(f)==len(d['f']);sourceLookup={tuple(v):j for j,v in enumerate(d['p'])};assert all(tuple(v) in sourceLookup for v in p)
 stl=trimesh.load(A/f'anatomy/generated/eca-{side}-watertight.stl',force='mesh',process=True);assert stl.is_watertight and stl.is_winding_consistent and stl.is_volume;checks.append({'side':side,**report,'watertight':True,'windingConsistent':True,'volumeMm3':float(m.volume),'STLroundtripWatertight':True,'partsRetained':len(fam)})
 print('VERIFIED',side,report,flush=True)
M['release']='0.9.174';M.setdefault('assetRevisions',{})['models/complete-circulation.glb']=h[:20];M.setdefault('assetByteSizes',{})['models/complete-circulation.glb']=path.stat().st_size;sur['sourceHashes']['models/complete-circulation.glb']=h;sur['assetRevisions']['models/complete-circulation.glb']=h[:20]
(A/'anatomy/generated/complete_manifest.json').write_text(json.dumps(M,indent=2));(A/'public/anatomy/dsa-surfaces.json').write_text(json.dumps(sur));v=json.load(open(B/'public/anatomy/vessel-courses.json'));v['release']='0.9.174';v['courses']=[s['vesselCourse'] for s in M['structures'] if s.get('vesselCourse')];(A/'public/anatomy/vessel-courses.json').write_text(json.dumps(v));(A/'docs/revision174-watertight.json').write_text(json.dumps({'release':'0.9.174','sides':checks,'parts':parts,'scope':'Each ECA is a separate closed volume at its original common-carotid origin. Potential anastomotic channels retain separate classification and geometry.'},indent=2))
