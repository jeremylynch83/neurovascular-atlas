"""Posterior perforator calibre reduction, smooth walls and joined closed network.
Uses saved v169 meshes and flow guides. No patient-specific calibre inference.
"""
from pathlib import Path
import sys,json,hashlib,numpy as np,manifold3d as md,trimesh,vtk
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray,vtk_to_numpy
A=Path(__file__).resolve().parents[1];B=A.parent/'inr-anatomy-atlas-v0.9.169'
sys.path.insert(0,str(A/'tools/foramina'));from geometry import Glb
M=json.load(open(B/'anatomy/generated/complete_manifest.json'));rows={s['id']:s for s in M['structures']};sur=json.load(open(B/'public/anatomy/dsa-surfaces.json'));g=Glb(B/'public/anatomy/models/complete-circulation.glb');g.path=A/'public/anatomy/models/complete-circulation.glb';oldflow=json.load(open(B/'public/anatomy/dsa-flow.json'))['entries']
post={i for i,s in rows.items() if i.startswith('artery.posterior.') and s.get('asset')}
while True:
 n=len(post);post.update(i for i,s in rows.items() if i.startswith('artery.amendment.') and s.get('asset') and s.get('parent') in post)
 if n==len(post):break
post.update(i for i in rows if i.startswith('artery.amendment.') and any(w in i for w in ['tuberothalamic','anterior_thalamoperforating']))
post.update('artery.anterior.posterior_communicating_'+s for s in ['left','right'])
old=np.load(B/'anatomy/source/aca/fused169.npz');coreids=[str(i) for i in old['ids']];ids=sorted(post|set(coreids));start=md.Manifold.reserve_ids(len(ids));idmap={i:start+k for k,i in enumerate(ids)};shapes={};models={};curves={};source={};modifications=[];perfs=[]
def weld(p,f):
 p,remap=np.unique(np.asarray(p,np.float32),axis=0,return_inverse=True);return p,remap[f].astype(np.uint32)
def solid(i,p,f):
 p,f=weld(p,f);o=md.Manifold(md.Mesh(p,f,run_index=np.array([0,f.size],np.uint32),run_original_id=np.array([idmap[i]],np.uint32)));assert o.status()==md.Error.NoError,(i,o.status());return o

def poly(p,f):
 o=vtk.vtkPolyData();q=vtk.vtkPoints();q.SetData(numpy_to_vtk(np.asarray(p,float),deep=True));o.SetPoints(q);c=vtk.vtkCellArray();c.SetCells(len(f),numpy_to_vtkIdTypeArray(np.c_[np.full(len(f),3),f].astype(np.int64).ravel(),deep=True));o.SetPolys(c);return o

def distance(p,f):
 d=vtk.vtkImplicitPolyDataDistance();d.SetInput(poly(p,f));return d

def arc(q):return np.r_[0,np.linalg.norm(np.diff(q,axis=0),axis=1).cumsum()]
def spline(q,step=.15):
 q=np.asarray(q,float);a=arc(q);keep=np.r_[True,np.diff(a)>1e-5];q=q[keep];a=a[keep];t=np.linspace(0,a[-1],max(5,int(a[-1]/step)+1));return CubicSpline(a,q,bc_type='natural')(t)
def tube(q,r,k=20):
 q=np.asarray(q);r=np.broadcast_to(r,len(q));t=np.gradient(q,axis=0);t/=np.linalg.norm(t,axis=1)[:,None];u=np.empty_like(t);u[0]=np.cross(t[0],[1,0,0] if abs(t[0,0])<.8 else [0,1,0]);u[0]/=np.linalg.norm(u[0])
 for j in range(1,len(q)):
  u[j]=u[j-1]-t[j]*np.dot(u[j-1],t[j]);u[j]/=np.linalg.norm(u[j])
 v=np.cross(t,u);ang=np.arange(k)*2*np.pi/k;p=(q[:,None]+r[:,None,None]*(u[:,None]*np.cos(ang)[None,:,None]+v[:,None]*np.sin(ang)[None,:,None])).reshape(-1,3);p=np.r_[p,q[[0,-1]]];f=[]
 for j in range(len(q)-1):
  for l in range(k):
   a=j*k+l;b=j*k+(l+1)%k;c=b+k;d=a+k;f.extend([[a,b,c],[a,c,d]])
 for l in range(k):f.extend([[len(p)-2,(l+1)%k,l],[len(p)-1,(len(q)-1)*k+l,(len(q)-1)*k+(l+1)%k]])
 f=np.array(f,np.uint32);test=trimesh.Trimesh(p,f,process=False)
 if test.volume<0:f=f[:,[0,2,1]]
 return p,f
for i in ids:
 p,f,_=g.mesh(rows[i]['asset']['node']);r=sur['entries'][i];flips=set(r['flips']);removed=set(r['removed']);f=np.array([t[[0,2,1]] if r['reverse']!=(j in flips) else t for j,t in enumerate(f) if j not in removed],np.uint32).reshape(-1,3);p=np.r_[p,np.asarray(r['extra']).reshape(-1,3)];f=np.r_[f,np.asarray(r['caps']).reshape(-1,3)];p,f=weld(p,f);shapes[i]=(p,f);source[i]=(p.copy(),f.copy());models[i]=solid(i,p,f)
 if i in post:curves[i]=spline(rows[i].get('flowCourseGuide',{}).get('points',oldflow[i]['points']))
# Smooth native intracranial walls modestly, keeping skull-base/cervical routes fixed.
for i in sorted(post):
 perforator=any(w in i for w in ['perforator','thalamoperfor','thalamogeniculate','pontine','peduncular','tuberothalamic','pca_short_circumflex','pca_long_circumflex'])
 if perforator:perfs.append(i);continue
 if '.vertebral_' in i and '.v4' not in i:continue
 p,f=shapes[i];sm=vtk.vtkWindowedSincPolyDataFilter();sm.SetInputData(poly(p,f));sm.SetNumberOfIterations(18);sm.SetPassBand(.12);sm.BoundarySmoothingOff();sm.FeatureEdgeSmoothingOff();sm.NonManifoldSmoothingOn();sm.NormalizeCoordinatesOn();sm.Update();q=vtk_to_numpy(sm.GetOutput().GetPoints().GetData())
 if '.vertebral_' in i:
  t=np.clip((p[:,2]-26)/8,0,1);q=p+(q-p)*(t*t*(3-2*t))[:,None]
 try:o=solid(i,q,f)
 except AssertionError:continue
 shift=float(np.linalg.norm(q-p,axis=1).max());shapes[i]=(q,f);models[i]=o;modifications.append({'id':i,'type':'native wall smoothing','maximumWallDisplacementMm':shift})
for i in perfs:
 q=curves[i];p,f=source[i];a=arc(q);dd,at=cKDTree(q).query(p)
 # Estimate the delivered radius along the source course, rather than using
 # an off-centre distance to the nearest wall as a radius measurement.
 stations=np.arange(len(q));rr=np.array([np.median(dd[abs(at-j)<=2]) if np.any(abs(at-j)<=2) else np.nan for j in stations]);good=np.isfinite(rr);rr=np.interp(stations,stations[good],rr[good]);from scipy.ndimage import gaussian_filter1d
 rr=gaussian_filter1d(rr,max(1.,.5/(a[-1]/(len(a)-1))));rr[:3]=rr[3];rr[-3:]=rr[-4];t=a/a[-1];tip=np.clip((t-.88)/.12,0,1);r=np.maximum(.012,.5*rr*(1-.60*tip*tip*(3-2*tip)));oldr=float(np.median(rr[(t>.2)&(t<.6)]));r0=float(r[0]);p,f=tube(q,r);models[i]=solid(i,p,f);shapes[i]=(p,f);modifications.append({'id':i,'type':'perforator reconstruction','diameterScale':.5,'oldRepresentativeRadiusMm':oldr,'newProximalRadiusMm':r0,'newDistalRadiusMm':float(r[-1]),'courseSource':'smoothed existing flow course','newMedianRadiusMm':float(np.median(r[(t>.2)&(t<.6)]))})
 print('PERF',i,round(oldr,3),round(r0,3),flush=True)
print('Prepared smooth inputs',flush=True)
for i,(pp,ff) in shapes.items():np.savez_compressed(A/'anatomy/source/posterior'/('input-'+str(idmap[i]-start)+'.npz'),p=pp,f=ff)
(A/'anatomy/source/posterior/inputs170.json').write_text(json.dumps({'ids':ids,'perfs':perfs,'post':sorted(post),'curves':{i:q.tolist() for i,q in curves.items()},'modifications':modifications}))
# Every catalogue parent join is checked as a solid intersection. A short root
# extension terminates inside its original parent; it does not create a new link.
joins=[]
physicalParents={i:rows[i]['parent'] for i in post}
for i in post:
 if '.segment.p' in i:
  base,num=i.rsplit('.segment.p',1);physicalParents[i]=base+'.segment.p'+str(int(num)-1) if int(num)>1 else rows[base]['parent']
 if '.vertebral_' in i and '.segment.v' in i:
  base,num=i.rsplit('.segment.v',1);physicalParents[i]=base+'.segment.v'+str(int(num)-1) if int(num)>1 else rows[base]['parent']
def depth(i,seen=None):
 seen=set() if seen is None else seen
 if i not in post or i in seen:return 0
 return 1+depth(physicalParents[i],seen|{i})
for i in sorted(post,key=lambda i:(depth(i),i)):
 # Repair each named solid before daughters are attached, including solids
 # whose old caps concealed disconnected pieces in the native mesh.
 cs=sorted(models[i].decompose(),key=lambda o:abs(o.volume()),reverse=True)
 if len(cs)>1:
  significant=[c for c in cs[1:] if c.volume()>max(.001,.01*cs[0].volume())]
  if significant:
   q=curves[i];pp,ff=shapes[i];vd,ix=cKDTree(q).query(pp);rr=np.array([np.median(vd[abs(ix-j)<=3]) if np.any(abs(ix-j)<=3) else np.nan for j in range(len(q))]);ok=np.isfinite(rr);rr=np.interp(np.arange(len(q)),np.where(ok)[0],rr[ok]);from scipy.ndimage import gaussian_filter1d
   rr=np.maximum(.025,gaussian_filter1d(rr,4)*.85);bp,bf=tube(q,rr);new=models[i]+solid(i,bp,bf);cs=sorted(new.decompose(),key=lambda o:abs(o.volume()),reverse=True)
   assert not [c for c in cs[1:] if c.volume()>max(.001,.01*cs[0].volume())],(i,'unrepaired native gaps',[(c.volume(),c.num_tri()) for c in cs])
   modifications.append({'id':i,'type':'native disconnected wall repair','maximumSpineRadiusMm':float(max(rr))})
  models[i]=cs[0];mm=cs[0].to_mesh();shapes[i]=(mm.vert_properties[:,:3],mm.tri_verts)
 parent=physicalParents[i]
 if parent not in models:continue
 contact=(models[i]^models[parent]).volume()
 if contact>1e-6:joins.append({'id':i,'parent':parent,'overlapMm3':contact,'rootExtensionMm':0});continue
 q=curves[i];parentq=curves.get(parent)
 if parentq is None:parentq=spline(oldflow[parent]['points'])
 # Use the closer of either endpoint, because segmented vessels may have a
 # centreline stored in the opposite orientation.
 dd,jj=cKDTree(parentq).query(q[[0,-1]]);end=int(dd.argmin());target=parentq[jj[end]];root=q[0 if end==0 else -1];d=distance(*shapes[i]);rad=max(.03,min(.9,float(np.percentile([abs(d.EvaluateFunction(v)) for v in q[1: max(3,len(q)//4)]],70))))
 if i in perfs:rad=next(x['newProximalRadiusMm'] for x in modifications if x['id']==i and x['type']=='perforator reconstruction')
 # Interpenetrate source wall at endpoint by a short additional section.
 direction=root-target;L=np.linalg.norm(direction);assert L<12,(i,'excessive root correction',L)
 if L<1e-5:direction=q[min(2,len(q)-1)]-q[0];L=np.linalg.norm(direction)
 direction/=L;at=min(len(q)-2,max(3,int(1.0/.15)));inside=q[at if end==0 else -1-at];connector=np.linspace(target,inside,max(4,int(np.linalg.norm(inside-target)/.12)+1));bp,bf=tube(connector,rad,20);bridge=solid(i,bp,bf);new=models[i]+bridge
 cs=sorted(new.decompose(),key=lambda o:abs(o.volume()),reverse=True)
 if len([c for c in cs if c.volume()>max(.001,.02*cs[0].volume())])>1:
  # Close pre-existing longitudinal gaps by a small smooth internal spine.
  pp,ff=shapes[i];vd,ix=cKDTree(q).query(pp);rr=np.array([np.median(vd[abs(ix-j)<=3]) if np.any(abs(ix-j)<=3) else np.nan for j in range(len(q))]);ok=np.isfinite(rr);rr=np.interp(np.arange(len(q)),np.where(ok)[0],rr[ok]);from scipy.ndimage import gaussian_filter1d
  rr=gaussian_filter1d(rr,4)*.7;bp,bf=tube(q,np.maximum(rr,.025));new=new+solid(i,bp,bf);cs=sorted(new.decompose(),key=lambda o:abs(o.volume()),reverse=True);modifications.append({'id':i,'type':'internal smooth gap repair','maximumSpineRadiusMm':float(max(rr))})
 assert len([c for c in cs if c.volume()>max(.001,.02*cs[0].volume())])==1,(i,'root bridge disconnected',[(c.volume(),c.num_tri()) for c in cs])
 new=cs[0];mm=new.to_mesh();models[i]=new;shapes[i]=(mm.vert_properties[:,:3],mm.tri_verts);contact=(new^models[parent]).volume();assert contact>1e-7,(i,parent,contact)
 joins.append({'id':i,'parent':parent,'overlapMm3':contact,'rootExtensionMm':float(np.linalg.norm(target-root))});print('JOIN',i,round(float(np.linalg.norm(target-root)),3),flush=True)
(A/'docs/revision170-root-joins.json').write_text(json.dumps(joins,indent=2));(A/'docs/revision170-changes.json').write_text(json.dumps(modifications,indent=2))
# Preserve provenance on the accepted anterior exterior.
labels=old['labels'];ff=old['f'];ordered=[];runs=[0];oids=[]
for k,i in enumerate(coreids):
 f=ff[labels==k];ordered.append(f);runs.append(runs[-1]+f.size);oids.append(idmap[i])
core=md.Manifold(md.Mesh(old['p'].astype(np.float32),np.concatenate(ordered).astype(np.uint32),run_index=np.array(runs,np.uint32),run_original_id=np.array(oids,np.uint32)));assert core.status()==md.Error.NoError
print('UNION begin',len(post),'posterior/PCOM parts',len(coreids),'anterior',flush=True)
combined=md.Manifold.batch_boolean([core]+[models[i] for i in sorted(post)],md.OpType.Add).set_tolerance(.00002)
cs=sorted(combined.decompose(),key=lambda c:abs(c.volume()),reverse=True);main=cs[0];mm=main.to_mesh();present={int(oid) for k,oid in enumerate(mm.run_original_id) if mm.run_index[k+1]>mm.run_index[k]};missing=[i for i in ids if idmap[i] not in present];discard=[{'volumeMm3':c.volume(),'triangles':c.num_tri()} for c in cs[1:]]
print('UNION',main.status(),main.num_tri(),'missing',missing,'nonMainVolume',sum(abs(c.volume()) for c in cs[1:]),flush=True)
(A/'docs/revision170-union-components.json').write_text(json.dumps({'missing':missing,'discarded':discard},indent=2));assert not missing;assert not [c for c in cs[1:] if c.volume()>.001], 'Disconnected positive branch volume'
np.savez_compressed(A/'anatomy/source/posterior/fused170.npz',p=mm.vert_properties[:,:3],f=mm.tri_verts,run_index=mm.run_index,run_original_id=mm.run_original_id,ids=np.array(ids),start=start,perfs=np.array(perfs),posterior=np.array(sorted(post)))
for i,(p,f) in shapes.items():np.savez_compressed(A/'anatomy/source/posterior'/('part-'+str(idmap[i]-start)+'.npz'),p=p,f=f)
(A/'anatomy/source/posterior/guides170.json').write_text(json.dumps({i:q.tolist() for i,q in curves.items()}))
print('SAVED geometry',flush=True)
