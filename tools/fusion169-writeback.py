# Executed after the provenance-preserving union in fuse-anterior-circulation.py.
import trimesh
from geometry import normals
p=np.asarray(m.vert_properties[:,:3],np.float32);f=np.asarray(m.tri_verts,np.uint32);test=trimesh.Trimesh(vertices=p,faces=f,process=True);assert test.is_watertight and test.is_winding_consistent and test.is_volume,'Float32 union is not a closed oriented volume'
# Assign the exterior triangles to the original named parts. Shared boundary
# positions and normals are identical, so the complete displayed tree is closed.
label=np.empty(len(f),np.uint32)
for k,oid in enumerate(m.run_original_id):label[int(m.run_index[k])//3:int(m.run_index[k+1])//3]=oid
N=normals(p,f);oldflow=json.load(open(B/'public/anatomy/dsa-flow.json'))['entries'];nodeReports=[]
for i in ids:
 owned=f[label==idmap[i]];assert len(owned)>0,i;vi,inv=np.unique(owned.ravel(),return_inverse=True);np_=p[vi];nf=inv.reshape(-1,3).astype(np.uint32);g.replace(rows[i]['asset']['node'],np_,nf,N[vi])
 # DSA keeps a separately closed isolation surface for each selectable part.
 # Reuse unchanged exterior triangles, then restore only the isolating faces.
 op,of=shapes[i];op=np.asarray(op,np.float32);pool={tuple(v):k for k,v in enumerate(np_)};extra=[];oldToNew=[]
 for v in op:
  key=tuple(v)
  if key not in pool:pool[key]=len(np_)+len(extra);extra.append(v.tolist())
  oldToNew.append(pool[key])
 oldtri=np.asarray(oldToNew,np.uint32)[of];raw={tuple(sorted(map(int,t))):k for k,t in enumerate(nf)};retained=set();flips=[];caps=[]
 for tri in oldtri:
  key=tuple(sorted(map(int,tri)));idx=raw.get(key)
  if idx is None:caps.append(tri.tolist())
  else:
   retained.add(idx);t=nf[idx];oriented=any(np.array_equal(tri,np.roll(t,k)) for k in range(3))
   if not oriented:flips.append(idx)
 sur['entries'][i]={'vertexCount':len(np_),'extra':extra,'reverse':False,'flips':flips,'removed':[k for k in range(len(nf)) if k not in retained],'caps':np.asarray(caps,dtype=np.uint32).ravel().tolist(),'faces':len(of),'volumeMm3':models[i].volume()}
 s=rows[i];guide=curves[i].tolist() if i in curves else oldflow[i]['points'];s['flowCourseGuide']={'geometrySha256':'pending','points':guide}
 if s.get('vesselCourse'):
  s['vesselCourse']['meshQuality']={'watertightScope':'ICA/ACA/MCA combined exterior; named parts are shared-border patches','junctions':'Boolean-unioned; interior caps removed','DSAisolation':'separate per-part closed proxy'}
 nodeReports.append({'id':i,'exteriorTriangles':len(nf),'vertices':len(np_),'DSAextraVertices':len(extra),'DSAisolationFaces':len(caps)})
h=g.save();file='models/complete-circulation.glb';sur['sourceHashes'][file]=h;sur.setdefault('assetRevisions',{})[file]=h[:20];decoded=Glb(A/'public/anatomy'/file);outp=[];outf=[];offset=0
for s in rows.values():
 if s.get('asset',{}).get('file')!=file:continue
 if s.get('vesselCourse'):
  c=s['vesselCourse'];c['geometrySha256']=h
  if s['id'] in ids:
   c['radiusPolicy']='fuse-reviewed-network-wall';c.setdefault('fitting',{})['fusion168']={'networkId':'ica-aca-mca-168','method':'Boolean union of reviewed walls','geometrySha256':h};c['meshQuality'].update(networkId='ica-aca-mca-168',watertightScope='combined exterior network wall',individualParts='shared-border exterior patches')
 if s['id'] in ids or s['id'] in externalIds:
  q,t,n=decoded.mesh(s['asset']['node']);s['flowCourseGuide']['geometrySha256']=hashlib.sha256(np.asarray(q,'<f4').tobytes()+np.asarray(t,'<u4').tobytes()).hexdigest()
  if s['id'] in ids:outp.append(q);outf.append(t+offset);offset+=len(q)
# Verify the exact decoded app surface, not only the authoring object.
wp,wf=weld(np.concatenate(outp),np.concatenate(outf));actual=trimesh.Trimesh(wp,wf,process=False);assert actual.is_watertight and actual.is_winding_consistent and actual.is_volume
components=actual.split(only_watertight=False);assert len(components)==1,len(components)
poly=vtk.vtkPolyData();pts=vtk.vtkPoints();pts.SetData(numpy_to_vtk(wp,deep=True));poly.SetPoints(pts);cells=vtk.vtkCellArray();cells.SetCells(len(wf),numpy_to_vtkIdTypeArray(np.c_[np.full(len(wf),3),wf].astype(np.int64).ravel(),deep=True));poly.SetPolys(cells);distance=vtk.vtkImplicitPolyDataDistance();distance.SetInput(poly);clearance=[];outside=[]
samplePoints=[];sampleIDs=[]
for i,q in curves.items():
 ix=np.unique(np.linspace(0,len(q)-1,35).astype(int))
 for k in ix:samplePoints.append(q[k]);sampleIDs.append((i,int(k)))
samplePoints=np.array(samplePoints);samplePoly=vtk.vtkPolyData();sampleVertices=vtk.vtkPoints();sampleVertices.SetData(numpy_to_vtk(samplePoints,deep=True));samplePoly.SetPoints(sampleVertices);inside=vtk.vtkSelectEnclosedPoints();inside.SetInputData(samplePoly);inside.SetSurfaceData(poly);inside.SetTolerance(1e-9);inside.Update()
# Signed nearest-normal tests can misclassify the old tightly curved tubes.
# Use ray enclosure for the sign and unsigned nearest distance for clearance.
for k,(i,idx) in enumerate(sampleIDs):
 d=abs(float(distance.EvaluateFunction(samplePoints[k])))
 if not inside.IsInside(k) and d>.0002:outside.append({'id':i,'sample':idx,'outsideMm':d})
for i in curves:
 vals=[abs(float(distance.EvaluateFunction(samplePoints[k]))) for k,(j,idx) in enumerate(sampleIDs) if j==i and idx>0 and idx<len(curves[i])-1];clearance.append({'id':i,'minimumInteriorClearanceMm':min(vals)})
assert not outside,outside
rootChecks=[]
for side in ['left','right']:
 for stem in ['aca_a1_','mca_m1_']:
  i='artery.anterior.'+stem+side;d=abs(float(distance.EvaluateFunction(curves[i][0])));assert d>.8,(i,d);rootChecks.append({'id':i,'inletInteriorClearanceMm':d})
export=A/'anatomy/generated/anterior-circulation-watertight.stl';actual.export(export)
# Recheck the standalone float32 STL as well.
roundtrip=trimesh.load(export,force='mesh',process=True);assert roundtrip.is_watertight and roundtrip.is_winding_consistent and roundtrip.is_volume
M['release']='0.9.169';(A/'anatomy/generated/complete_manifest.json').write_text(json.dumps(M,indent=2));(A/'public/anatomy/dsa-surfaces.json').write_text(json.dumps(sur));v=json.load(open(B/'public/anatomy/vessel-courses.json'));v['release']='0.9.169';v['courses']=[s['vesselCourse'] for s in M['structures'] if s.get('vesselCourse')];(A/'public/anatomy/vessel-courses.json').write_text(json.dumps(v))
report={'release':'0.9.169','namedPartsRetained':len(ids),'decodedAppSurface':{'watertight':actual.is_watertight,'windingConsistent':actual.is_winding_consistent,'positiveVolume':actual.is_volume,'components':len(components),'vertices':len(wp),'triangles':len(wf),'volumeMm3':actual.volume,'eulerNumber':actual.euler_number},'STLroundtripWatertight':roundtrip.is_watertight,'ICA_T_clearance':rootChecks,'outsideCentrelineSamples':outside,'localChanges':modifications,'parts':nodeReports,'clearance':clearance,'limitations':['Potential anastomotic channels retain their separate catalogue classification and original geometry.','Closed DSA isolation proxies are separate from the fused display and export surface.','Other vascular territories are outside this fusion.']};(A/'docs/revision169-watertight.json').write_text(json.dumps(report,indent=2,default=lambda v:v.item()));print('VERIFIED DECODED APP AND STL',report['decodedAppSurface'],flush=True)
