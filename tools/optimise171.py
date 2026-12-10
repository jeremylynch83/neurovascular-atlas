from pathlib import Path
import sys,json,numpy as np,vtk,trimesh,hashlib,struct
from scipy.spatial import cKDTree
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray,vtk_to_numpy
A=Path(__file__).resolve().parents[1];B=A.parent/'inr-anatomy-atlas-v0.9.170';sys.path.insert(0,str(A/'tools/foramina'));from geometry import Glb,normals
M=json.load(open(B/'anatomy/generated/complete_manifest.json'));rows={s['id']:s for s in M['structures']};sur=json.load(open(B/'public/anatomy/dsa-surfaces.json'));g=Glb(B/'public/anatomy/models/complete-circulation.glb');g.path=A/'public/anatomy/models/complete-circulation.glb';d=np.load(B/'anatomy/source/posterior/fused170.npz');ids=[str(i) for i in d['ids']];perfs=set(d['perfs']);results=[];out=[];faces=[];offset=0

def poly(p,f):
 o=vtk.vtkPolyData();q=vtk.vtkPoints();q.SetData(numpy_to_vtk(np.asarray(p,np.float32),deep=True));o.SetPoints(q);c=vtk.vtkCellArray();c.SetCells(len(f),numpy_to_vtkIdTypeArray(np.c_[np.full(len(f),3),f].astype(np.int64).ravel(),deep=True));o.SetPolys(c);return o

def border(p,f):
 pp,inv=np.unique(p.astype(np.float32),axis=0,return_inverse=True);ff=inv[f];e=np.sort(np.r_[ff[:,[0,1]],ff[:,[1,2]],ff[:,[2,0]]],axis=1);e,c=np.unique(e,axis=0,return_counts=True);return {tuple(v.ravel()) for v in pp[e[c==1]]},bool(np.any(c>2))

def simplify(p,f,tol,closed=False):
 vi,inv=np.unique(f.ravel(),return_inverse=True);p=p[vi];f=inv.reshape(-1,3)
 old=poly(p,f);flt=vtk.vtkDecimatePro();flt.SetInputData(old);flt.AccumulateErrorOn();flt.SetTargetReduction(.78);flt.PreserveTopologyOn();flt.SplittingOff();flt.BoundaryVertexDeletionOff();flt.SetErrorIsAbsolute(1);flt.SetAbsoluteError(tol*tol);flt.Update();o=flt.GetOutput();q=vtk_to_numpy(o.GetPoints().GetData()).copy();t=vtk_to_numpy(o.GetPolys().GetData()).reshape(-1,4)[:,1:].copy()
 if not closed:
  oldB,_=border(p,f);newB,bad=border(q,t)
  if oldB!=newB or bad or not trimesh.Trimesh(q,t,process=True).is_winding_consistent:return p,f,0.
 if closed:
  m=trimesh.Trimesh(q,t,process=True)
  if not(m.is_watertight and m.is_winding_consistent and m.is_volume):return p,f,0.
 # Bidirectional surface checks at vertices and triangle centroids. Fixed
 # patch boundaries preserve the shared seams exactly.
 errors=[]
 for pp,ff,target in [(p,f,o),(q,t,old)]:
  dist=vtk.vtkImplicitPolyDataDistance();dist.SetInput(target);samples=np.r_[pp[::max(1,len(pp)//1200)],pp[ff[::max(1,len(ff)//1200)]].mean(1),pp[::max(1,len(pp)//300)],pp[ff[::max(1,len(ff)//300)]].mean(1)];errors.extend(abs(dist.EvaluateFunction(v)) for v in samples)
 maxerr=float(max(errors,default=0.))
 if maxerr>tol*1.5:
  print('Tolerance fallback',len(f),tol,maxerr,flush=True);return p,f,0.
 return q,t,maxerr
for k,i in enumerate(ids):
 p,f,n=g.mesh(rows[i]['asset']['node']);r=sur['entries'][i];flips=set(r['flips']);removed=set(r['removed']);of=np.array([t[[0,2,1]] if r['reverse']!=(j in flips) else t for j,t in enumerate(f) if j not in removed],np.uint32).reshape(-1,3);op=np.r_[p,np.asarray(r['extra']).reshape(-1,3)];of=np.r_[of,np.asarray(r['caps']).reshape(-1,3)];op,inv=np.unique(op.astype(np.float32),axis=0,return_inverse=True);of=inv[of];tol=.002 if i in perfs else .015
 q,t,err=simplify(p,f,tol);sp,sf,se=simplify(op,of,tol,True)
 np.savez_compressed(A/'anatomy/source/optimisation'/('part-'+str(k)+'.npz'),p=q,f=t,proxyP=sp,proxyF=sf)
 out.append(q);faces.append(t+offset);offset+=len(q);results.append({'id':i,'oldTriangles':len(f),'newTriangles':len(t),'oldProxyTriangles':len(of),'newProxyTriangles':len(sf),'sampledBidirectionalMaximumErrorMm':err,'sampledProxyErrorMm':se,'toleranceMm':tol})
 if k%30==0:print('Simplified',k,'triangles',sum(r['oldTriangles'] for r in results),sum(r['newTriangles'] for r in results),flush=True)
exec(Path(__file__).with_name('finish171.py').read_text());raise SystemExit(0)
p,inv=np.unique(np.concatenate(out).astype(np.float32),axis=0,return_inverse=True);f=inv[np.concatenate(faces)];m=trimesh.Trimesh(p,f,process=False);assert m.is_watertight and m.is_winding_consistent and m.is_volume,'Combined simplified patches are not closed';print('Joined surface',len(f),m.is_watertight,flush=True)
# Shared normals are computed on the complete simplified network.
N=normals(p,f);tree=cKDTree(p)
for k,i in enumerate(ids):
 z=np.load(A/'anatomy/source/optimisation'/('part-'+str(k)+'.npz'));q=z['p'];t=z['f'];nn=N[tree.query(q)[1]];g.replace(rows[i]['asset']['node'],q,t,nn);sp=z['proxyP'];sf=z['proxyF'];pool={tuple(v):j for j,v in enumerate(q)};extra=[];remap=[]
 for v in sp:
  key=tuple(v)
  if key not in pool:pool[key]=len(q)+len(extra);extra.append(v.tolist())
  remap.append(pool[key])
 pf=np.asarray(remap,np.uint32)[sf];raw={tuple(sorted(map(int,v))):j for j,v in enumerate(t)};ret=set();flips=[];caps=[]
 for tri in pf:
  j=raw.get(tuple(sorted(map(int,tri))))
  if j is None:caps.extend(tri.tolist())
  else:
   ret.add(j)
   if not any(np.array_equal(tri,np.roll(t[j],a)) for a in range(3)):flips.append(j)
 sur['entries'][i]={'vertexCount':len(q),'extra':extra,'reverse':False,'flips':flips,'removed':[j for j in range(len(t)) if j not in ret],'caps':caps,'faces':len(sf),'volumeMm3':float(trimesh.Trimesh(sp,sf,process=False).volume)}
 print('Written',k,flush=True) if k%60==0 else None
h=g.save();del g
# Strip obsolete accessors and compressed bytes left by earlier mesh edits.
path=A/'public/anatomy/models/complete-circulation.glb';b=path.read_bytes();jlen=struct.unpack_from('<I',b,12)[0];doc=json.loads(b[20:20+jlen]);binary=b[28+jlen:];assert not doc.get('animations') and not doc.get('skins');live=set()
for mesh in doc['meshes']:
 for pr in mesh['primitives']:live.update(pr['attributes'].values());live.add(pr['indices'])
amap={old:k for k,old in enumerate(sorted(live))};acc=[doc['accessors'][j] for j in sorted(live)];views=sorted({a['bufferView'] for a in acc});vmap={old:k for k,old in enumerate(views)};newbin=bytearray();newviews=[];logical=0
for vi in views:
 v=doc['bufferViews'][vi].copy();v['extensions']=json.loads(json.dumps(v.get('extensions',{})));e=v.get('extensions',{}).get('EXT_meshopt_compression');newbin.extend(b'\0'*((-len(newbin))%4));off=len(newbin)
 if e:
  newbin.extend(binary[e['byteOffset']:e['byteOffset']+e['byteLength']]);e.update(buffer=0,byteOffset=off);logical=(logical+3)//4*4;v.update(buffer=1,byteOffset=logical);logical+=v['byteLength']
 else:
  assert v['buffer']==0;newbin.extend(binary[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]);v.update(buffer=0,byteOffset=off)
 newviews.append(v)
for a in acc:assert 'sparse' not in a;a['bufferView']=vmap[a['bufferView']]
for mesh in doc['meshes']:
 for pr in mesh['primitives']:pr['indices']=amap[pr['indices']];pr['attributes']={k:amap[v] for k,v in pr['attributes'].items()}
doc['accessors']=acc;doc['bufferViews']=newviews;newbin.extend(b'\0'*((-len(newbin))%4));doc['buffers']=[{'byteLength':len(newbin)},{'byteLength':logical,'extensions':{'EXT_meshopt_compression':{'fallback':True}}}];jj=json.dumps(doc,separators=(',',':')).encode();jj+=b' '*((-len(jj))%4);path.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(jj)+len(newbin))+struct.pack('<II',len(jj),0x4e4f534a)+jj+struct.pack('<II',len(newbin),0x004e4942)+newbin);del b,binary,doc,newbin
h=hashlib.sha256(path.read_bytes()).hexdigest();gg=Glb(path);ap=[];af=[];offset=0
for s in rows.values():
 if s.get('asset',{}).get('file')!='models/complete-circulation.glb':continue
 if s.get('vesselCourse'):
  c=s['vesselCourse'];c['geometrySha256']=h
  if c.get('radiusPolicy')=='fuse-reviewed-network-wall':c['fitting']['fusion168']['geometrySha256']=h
 if s['id'] in ids:
  q,t,_=gg.mesh(s['asset']['node']);s['flowCourseGuide']['geometrySha256']=hashlib.sha256(np.asarray(q,'<f4').tobytes()+np.asarray(t,'<u4').tobytes()).hexdigest();ap.append(q);af.append(t+offset);offset+=len(q)
pp,inv=np.unique(np.concatenate(ap).astype(np.float32),axis=0,return_inverse=True);ff=inv[np.concatenate(af)];actual=trimesh.Trimesh(pp,ff,process=False);assert actual.is_watertight and actual.is_winding_consistent and actual.is_volume
assert actual.euler_number==m.euler_number
actual.export(A/'anatomy/generated/cerebral-circulation-watertight.stl');sur['sourceHashes']['models/complete-circulation.glb']=h;sur['assetRevisions']['models/complete-circulation.glb']=h[:20];M['release']='0.9.171';(A/'anatomy/generated/complete_manifest.json').write_text(json.dumps(M,indent=2));(A/'public/anatomy/dsa-surfaces.json').write_text(json.dumps(sur));v=json.load(open(B/'public/anatomy/vessel-courses.json'));v['release']='0.9.171';v['courses']=[s['vesselCourse'] for s in M['structures'] if s.get('vesselCourse')];(A/'public/anatomy/vessel-courses.json').write_text(json.dumps(v))
report={'release':'0.9.171','parts':results,'oldTriangles':sum(r['oldTriangles'] for r in results),'newTriangles':len(ff),'watertight':actual.is_watertight,'windingConsistent':actual.is_winding_consistent,'positiveVolume':actual.is_volume,'eulerNumberPreserved':actual.euler_number==m.euler_number,'oldContainerBytes':(B/'public/anatomy/models/complete-circulation.glb').stat().st_size,'newContainerBytes':path.stat().st_size,'method':'Topology-preserving decimation with fixed patch borders; obsolete accessor and buffer removal','samplingLimitation':'Distances checked bidirectionally at up to about 1200 vertices and 1200 face centres per part; not an exhaustive Hausdorff proof.'};(A/'docs/revision171-optimisation.json').write_text(json.dumps(report,indent=2));print('COMPLETE',report['oldTriangles'],report['newTriangles'],report['newContainerBytes'],flush=True)
