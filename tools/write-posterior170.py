"""Write exact shared-border exterior patches with closed per-part DSA proxies."""
from pathlib import Path
from types import SimpleNamespace
import sys,json,hashlib,numpy as np,trimesh
A=Path(__file__).resolve().parents[1];B=A.parent/'inr-anatomy-atlas-v0.9.169';sys.path.insert(0,str(A/'tools/foramina'));from geometry import Glb,normals
M=json.load(open(B/'anatomy/generated/complete_manifest.json'));rows={s['id']:s for s in M['structures']};sur=json.load(open(B/'public/anatomy/dsa-surfaces.json'));g=Glb(B/'public/anatomy/models/complete-circulation.glb');g.path=A/'public/anatomy/models/complete-circulation.glb';d=np.load(A/'anatomy/source/posterior/fused170.npz');ids=[str(i) for i in d['ids']];post=set(d['posterior']);perfs=set(d['perfs']);start=int(d['start']);idmap={i:start+k for k,i in enumerate(ids)};p=np.asarray(d['p'],np.float32);f=d['f'];label=np.empty(len(f),np.uint32)
for k,oid in enumerate(d['run_original_id']):label[int(d['run_index'][k])//3:int(d['run_index'][k+1])//3]=oid
actual=trimesh.Trimesh(p,f,process=True);print('Float32 source',actual.is_watertight,actual.is_winding_consistent,actual.is_volume,flush=True)
assert actual.is_watertight and actual.is_winding_consistent and actual.is_volume
N=normals(p,f);oldflow=json.load(open(B/'public/anatomy/dsa-flow.json'))['entries'];curves=json.load(open(A/'anatomy/source/posterior/guides170.json'));parts=[]
for j,i in enumerate(ids):
 owned=f[label==idmap[i]];assert len(owned)>0,i;vi,inv=np.unique(owned.ravel(),return_inverse=True);np_=p[vi];nf=inv.reshape(-1,3).astype(np.uint32);g.replace(rows[i]['asset']['node'],np_,nf,N[vi])
 shape=np.load(A/'anatomy/source/posterior'/('part-'+str(j)+'.npz'));op=np.asarray(shape['p'],np.float32);of=shape['f'];pool={tuple(v):k for k,v in enumerate(np_)};extra=[];remap=[]
 for v in op:
  key=tuple(v)
  if key not in pool:pool[key]=len(np_)+len(extra);extra.append(v.tolist())
  remap.append(pool[key])
 oldtri=np.asarray(remap,np.uint32)[of];raw={tuple(sorted(map(int,t))):k for k,t in enumerate(nf)};retained=set();flips=[];caps=[]
 for tri in oldtri:
  idx=raw.get(tuple(sorted(map(int,tri))))
  if idx is None:caps.append(tri.tolist())
  else:
   retained.add(idx)
   if not any(np.array_equal(tri,np.roll(nf[idx],k)) for k in range(3)):flips.append(idx)
 sur['entries'][i]={'vertexCount':len(np_),'extra':extra,'reverse':False,'flips':flips,'removed':[k for k in range(len(nf)) if k not in retained],'caps':np.asarray(caps,np.uint32).ravel().tolist(),'faces':len(of),'volumeMm3':float(trimesh.Trimesh(op,of,process=False).volume)}
 s=rows[i]
 # Keep old native guides; replace only reconstructed perforator courses.
 guide=curves[i] if i in perfs else s.get('flowCourseGuide',{}).get('points',oldflow[i]['points']);s['flowCourseGuide']={'geometrySha256':'pending','points':guide}
 parts.append({'id':i,'exteriorTriangles':len(nf),'vertices':len(np_),'DSAextraVertices':len(extra),'DSAisolationFaces':len(caps),'perforatorReduced':i in perfs})
 if j%40==0:print('Write parts',j,flush=True)
h=g.save();del g;print('Saved GLB',flush=True);file='models/complete-circulation.glb';sur['sourceHashes'][file]=h;sur.setdefault('assetRevisions',{})[file]=h[:20];decoded=Glb(A/'public/anatomy'/file);outp=[];outf=[];offset=0
for s in rows.values():
 if s.get('asset',{}).get('file')!=file:continue
 if s.get('vesselCourse'):
  c=s['vesselCourse'];c['geometrySha256']=h
  if s['id'] in ids:
   c['radiusPolicy']='fuse-reviewed-network-wall';c.setdefault('fitting',{})['fusion168']={'networkId':'ica-aca-mca-168','method':'Boolean union of reviewed walls','geometrySha256':h};c['meshQuality']={'networkId':'ica-aca-mca-168','watertightScope':'combined exterior network wall','individualParts':'shared-border exterior patches','junctions':'Boolean-unioned; interior caps removed','DSAisolation':'separate per-part closed proxy'}
   c['fitting']['posterior170']={'networkExtension':'posterior circulation and bilateral posterior communicating arteries','perforatorDiameterScale':.5 if s['id'] in perfs else 1.,'anatomicalCalibreMeasurement':False}
 if s['id'] in ids:
  q,t,n=decoded.mesh(s['asset']['node']);s['flowCourseGuide']['geometrySha256']=hashlib.sha256(np.asarray(q,'<f4').tobytes()+np.asarray(t,'<u4').tobytes()).hexdigest();outp.append(q);outf.append(t+offset);offset+=len(q)
del decoded;print('Decoded patches verified',flush=True)
wp,remap=np.unique(np.concatenate(outp).astype(np.float32),axis=0,return_inverse=True);wf=remap[np.concatenate(outf)];actual=trimesh.Trimesh(wp,wf,process=False);assert actual.is_watertight and actual.is_winding_consistent and actual.is_volume
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
a=np.r_[wf[:,0],wf[:,0]];b=np.r_[wf[:,1],wf[:,2]];componentCount=int(connected_components(coo_matrix((np.ones(len(a),np.uint8),(a,b)),shape=(len(wp),len(wp))).tocsr(),directed=False,return_labels=False));assert componentCount==1,componentCount
del a,b,outp,outf;print('Exact app closure and connectivity verified',flush=True)
export=A/'anatomy/generated/cerebral-circulation-watertight.stl';actual.export(export);roundtrip=trimesh.load(export,force='mesh',process=True);assert roundtrip.is_watertight and roundtrip.is_winding_consistent and roundtrip.is_volume
M['release']='0.9.170';(A/'anatomy/generated/complete_manifest.json').write_text(json.dumps(M,indent=2));(A/'public/anatomy/dsa-surfaces.json').write_text(json.dumps(sur));v=json.load(open(B/'public/anatomy/vessel-courses.json'));v['release']='0.9.170';v['courses']=[s['vesselCourse'] for s in M['structures'] if s.get('vesselCourse')];(A/'public/anatomy/vessel-courses.json').write_text(json.dumps(v))
report={'release':'0.9.170','namedPartsRetained':len(ids),'posteriorAndPCOMParts':len(post),'perforatorsReduced':len(perfs),'decodedAppSurface':{'watertight':actual.is_watertight,'windingConsistent':actual.is_winding_consistent,'positiveVolume':actual.is_volume,'components':componentCount,'vertices':len(wp),'triangles':len(wf),'volumeMm3':actual.volume,'eulerNumber':actual.euler_number},'STLroundtripWatertight':roundtrip.is_watertight,'parts':parts,'limitations':['Illustrative calibre reduction relative to existing model, not patient measurements.','Potential anastomotic channels retain original geometry and classification.','Tissue intersections are accepted; precise perforator entry sites require anatomical review.','Closed per-part DSA proxies are separate from the shared network exterior.']};(A/'docs/revision170-watertight.json').write_text(json.dumps(report,indent=2,default=lambda v:v.item()));print('VERIFIED',report['decodedAppSurface'],flush=True)
# Record baseline and changed IDs for downstream behaviour checks.
def full(r):return len(r.get('safeRanges',[]))==1 and r['safeRanges'][0][0]==0 and abs(r['safeRanges'][0][1]-r['length'])<1e-5
(A/'anatomy/source/foramina/revision170-flow-changes.json').write_text(json.dumps(ids));(A/'anatomy/source/foramina/revision170-flow-status-baseline.json').write_text(json.dumps({i:{'selectable':r.get('selectable',False),'fullSafe':full(r)} for i,r in oldflow.items()}))
