from pathlib import Path
import sys,json,hashlib,numpy as np,vtk
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
A=Path(__file__).resolve().parents[1];B=A.parent/'inr-anatomy-atlas-v0.9.165';sys.path.insert(0,str(A/'tools/foramina'))
from geometry import Glb
assert A.resolve()!=B.resolve(), 'Authoring baseline must be an earlier release'
assert json.loads((B/'package.json').read_text())['version']=='0.9.165'
M=json.load(open(B/'anatomy/generated/complete_manifest.json'));rows={s['id']:s for s in M['structures']};rr={r['id']:r for r in json.load(open(A/'anatomy/source/aca/courses.json'))['routes']};plan={r['id']:r for r in json.load(open(A/'anatomy/source/aca/oblique-contours.json'))['routes']};surface=json.load(open(B/'public/anatomy/dsa-surfaces.json'));glbs={f:Glb(B/'public/anatomy'/f) for f in ['models/complete-circulation.glb','models/complete-anastomoses.glb']}
for f,g in glbs.items():g.path=A/'public/anatomy'/f
src={};profiles={};radii={};pcprofiles={};acom='artery.anterior.anterior_communicating'
for i in rr:
 s=rows[i];p,f,n=glbs[s['asset']['file']].mesh(s['asset']['node']);expected=s['vesselCourse']['fitting']['radiusProfile']['tubeRadiusP05MedianP95'][-1];opts=[k for k in [12,20] if (len(p)-2)%k==0];k=min(opts,key=lambda k:abs(np.linalg.norm(p[:k]-p[:k].mean(0),axis=1).mean()-expected));v=p[:-2].reshape(-1,k,3);src[i]=v.mean(1);profiles[i]=np.linalg.norm(v-src[i][:,None],axis=2).mean(1);radii[i]=float(profiles[i][0])
e=np.load(A/'anatomy/source/mca/skull-envelope.npz');poly=vtk.vtkPolyData();pts=vtk.vtkPoints();pts.SetData(numpy_to_vtk(e['points'],deep=True));poly.SetPoints(pts);f=e['faces'];cells=vtk.vtkCellArray();cells.SetCells(len(f),numpy_to_vtkIdTypeArray(np.c_[np.full(len(f),3),f].astype(np.int64).ravel(),deep=True));poly.SetPolys(cells);sdf=vtk.vtkImplicitPolyDataDistance();sdf.SetInput(poly)
def arc(p):return np.r_[0,np.linalg.norm(np.diff(p,axis=0),axis=1).cumsum()]
def sample(p,u):
 t=arc(p);return np.column_stack([np.interp(np.atleast_1d(u)*t[-1],t,p[:,k]) for k in range(p.shape[1])])
def project(p,q):
 v=p[1:]-p[:-1];u=np.clip(((q-p[:-1])*v).sum(1)/np.maximum((v*v).sum(1),1e-12),0,1);x=p[:-1]+u[:,None]*v;j=np.argmin(np.linalg.norm(x-q,axis=1));a=arc(p);return (a[j]+u[j]*(a[j+1]-a[j]))/a[-1]
def safe(q,r):return max(sdf.EvaluateFunction(p)+v for p,v in zip(q[::2],r[::2]))<.015
new={i:p.copy() for i,p in src.items() if not rr[i]['potential']};gains={};controls={}
# One shared anatomical frame and broad splines. No per-branch image rotation.
def spline(points,n):
 p=np.asarray(points,float);t=arc(p);sp=CubicSpline(t,p,bc_type='natural');dense=sp(np.linspace(0,t[-1],max(1000,n*3)));return sample(dense,np.linspace(0,1,n))
def fit(i,q):
 # One whole-course blend retains a coherent sweep if the skull limits it.
 old=src[i];alpha=1.
 while alpha>.035 and not safe(old+alpha*(q-old),profiles[i]):alpha*=.85
 gains[i]=alpha;new[i]=old+alpha*(q-old)
def set_yz(i,yz):
 old=src[i];q=spline(yz,len(old));q=np.c_[sample(old,np.linspace(0,1,len(old)))[:,0],q];fit(i,q);controls[i]=np.asarray(yz).tolist()
for side in ['right','left']:
 pc=['artery.anterior.aca_pericallosal_'+side+'.segment.a'+str(k) for k in [2,3,4,5]]
 points=np.array([[-27.4,84.6],[-14,90],[-5.5,103],[-8.5,114],[-18,123],[-33.9,125],[-49,121],[-64,113],[-74.1,111.5],[-87,110],[-98,114]],float)
 if side=='left':points[:,0]-=1.1;points[:,1]-=.5;points[0]=src[pc[0]][0,1:]
 t=arc(points);sp=CubicSpline(t,points,bc_type='natural');breaks=[0,3,5,8,10]
 for k,i in enumerate(pc):
  yz=sp(np.linspace(t[breaks[k]],t[breaks[k+1]],len(src[i])));q=np.c_[src[i][:,0],yz];fit(i,q)
 # Core backbone stays C2 across named segment boundaries. All candidates fit
 # the skull without local point clamps; a shared gain avoids mismatched ends.
 gain=min(gains[i] for i in pc)
 for k,i in enumerate(pc):
  yz=sp(np.linspace(t[breaks[k]],t[breaks[k+1]],len(src[i])));new[i][:,1:]=src[i][:,1:]+gain*(yz-src[i][:,1:]);gains[i]=gain
 defs={
  'callosomarginal': [[-12,117],[-9,130],[-22,138],[-41,142],[-61.5,143]],
  'anterior_internal_frontal': [[-11,127],[-2,131],[-7,140],[-19,148],[-25,148]],
  'middle_internal_frontal': [[-46,141],[-35,149],[-40,157],[-55,158],[-63,152]],
  'posterior_internal_frontal': [[-61.5,143],[-54,151],[-61,157],[-74,156],[-79,151]],
  'aca_frontopolar': [[-8,102],[1,108],[-1,123],[-13,133]],
  'aca_orbitofrontal': [[-22,91],[-13,82],[1,84],[8,96]],
  'paracentral': [[-74.1,111.5],[-69,130],[-85,141],[-90,153],[-106,153],[-109,145]],
  'inferior_internal_parietal': [[-92,112],[-101,128],[-119,134],[-132.1,125.6]],
  'precuneal': [[-83,111],[-95,122],[-115,123],[-127.8,134]],
 }
 for key,yz in defs.items():
  i='artery.anterior.'+key+'_'+side;yz=np.array(yz,float)
  if side=='left':yz[:,0]-=.8;yz[:,1]-=.6
  set_yz(i,yz)
 # AR09/AL09 initially travel forwards in the parasagittal plane. Retain
 # depth variation later in the course, but remove the old lateral take-off.
 i='artery.anterior.anterior_internal_frontal_'+side;q=new[i];u=np.linspace(0,1,len(q));sgn=1 if side=='right' else -1
 q[:,0]=sgn*(7.7+3.5*(u*u*(3-2*u)));new[i]=q
# Save chosen controls for review and reproducible editing.
(A/'anatomy/source/aca/sweep-controls166.json').write_text(json.dumps({'frame':'RAS; control pairs are Y anterior, Z superior in mm','curves':controls,'skullBlend':gains},indent=2))
visited=set()
def attach(i):
 if i in visited:return
 pid=rr[i]['physicalParent']
 if pid in new:
  attach(pid);station=project(src[pid],src[i][0]);station=.10 if 'anterior_internal_frontal_' in i else station;root=sample(new[pid],station)[0];q=new[i];s=arc(q);t=np.clip(s/max(10,min(22,s[-1]*.7)),0,1);q+=(1-t*t*(3-2*t))[:,None]*(root-q[0]);new[i]=q
 visited.add(i)
for i in new:attach(i)
# Reattachment changes local courses. Recheck coherent whole-branch blends
# with fixed current parent roots before rebuilding the walls.
finished=set();postGains={}
def postfit(i):
 if i in finished:return
 pid=rr[i]['physicalParent']
 if pid in new:postfit(pid)
 target=new[i].copy();old=src[i].copy()
 if pid in new:
  station=.10 if 'anterior_internal_frontal_' in i else project(src[pid],src[i][0]);root=sample(new[pid],station)[0]
  for q in [target,old]:
   t=np.clip(arc(q)/max(10,min(22,arc(q)[-1]*.7)),0,1);q+=(1-t*t*(3-2*t))[:,None]*(root-q[0])
 profile=profiles[i]*(1.30 if i=='artery.anterior.anterior_internal_frontal_right' else 1.)
 alpha=1.
 def contained(q):return max(sdf.EvaluateFunction(p)+r for p,r in zip(q,profile))<-.04
 while alpha>.025 and not contained(old+alpha*(target-old)):alpha*=.85
 new[i]=old+alpha*(target-old);postGains[i]=alpha;finished.add(i)
for i in new:postfit(i)
(A/'anatomy/source/aca/sweep-postfit166.json').write_text(json.dumps(postGains,indent=2))
for i,r in rr.items():
 if not r['potential']:continue
 old=src[i];ends=[]
 for k,ep in enumerate(r['connection']['endpoints']):
  if ep not in new and '.aca_pericallosal_' in ep:
   opts=[ep+'.segment.a'+str(z) for z in [2,3,4,5]];ep=min(opts,key=lambda j:np.linalg.norm(src[j]-old[k*(len(old)-1)],axis=1).min())
  ends.append(sample(new[ep],project(src[ep],old[k*(len(old)-1)]))[0] if ep in new else old[k*(len(old)-1)])
 u=np.linspace(0,1,len(old));q=old+(1-u[:,None])*(ends[0]-old[0])+u[:,None]*(ends[1]-old[-1]);line=(1-u[:,None])*ends[0]+u[:,None]*ends[1];alpha=1.
 while alpha>.035 and not safe(line+alpha*(q-line),profiles[i]):alpha*=.8
 new[i]=line+alpha*(q-line)

report=[]
for i,q in new.items():
 r=rr[i];s=rows[i];radius=radii[i];n=len(q);t=np.gradient(q,axis=0);t/=np.linalg.norm(t,axis=1)[:,None];a=np.zeros_like(t);a[0]=np.cross(t[0],[0,0,1] if abs(t[0,2])<.9 else [1,0,0]);a[0]/=np.linalg.norm(a[0])
 for k in range(1,n):
  v=a[k-1]-t[k]*np.dot(a[k-1],t[k]);a[k]=v/np.linalg.norm(v)
 b=np.cross(t,a);sides=12 if radius<.3 else 20;ang=np.arange(sides)*2*np.pi/sides;u=np.linspace(0,1,n)
 children=[j for j in rr if rr[j]['physicalParent']==i and not rr[j]['potential']]
 at_connection=any(i in x['connection']['endpoints'] for x in rr.values() if x['potential'])
 ratio=.72 if children or at_connection or r['potential'] else .12
 profile=radius*(1-(1-ratio)*(u*u*(3-2*u)))
 if children:
  ats=[int(cKDTree(q).query(new[j][0])[1])/(n-1) for j in children];last=max(ats)
  if last<.85 and not at_connection:
   tail=np.clip((u-last)/(1-last),0,1);profile*=1-.80*tail*tail*(3-2*tail)
 if i in pcprofiles:profile=pcprofiles[i]
 if i==acom:profile=np.full(n,radius)
 profile=profiles[i].copy()
 if i=='artery.anterior.anterior_internal_frontal_right':
  profile*=1.30
  stations=[project(src[i],src[j][k*(len(src[j])-1)]) for j,rj in rr.items() if rj['potential'] for k,ep in enumerate(rj['connection']['endpoints']) if ep==i]
  tailStart=max(.65,max(stations,default=0)+.06);tail=np.clip((u-tailStart)/max(1-tailStart,.01),0,1);profile*=1-.80*tail*tail*(3-2*tail)
 p=(q[:,None,:]+profile[:,None,None]*(a[:,None,:]*np.cos(ang)[None,:,None]+b[:,None,:]*np.sin(ang)[None,:,None])).reshape(-1,3);f=[]
 for k in range(n-1):
  for j in range(sides):
   x=k*sides+j;y=k*sides+(j+1)%sides;f.extend([[x,y,y+sides],[x,y+sides,x+sides]])
 p=np.r_[p,q[:1],q[-1:]]
 for j in range(sides):f.extend([[n*sides,(j+1)%sides,j],[n*sides+1,(n-1)*sides+j,(n-1)*sides+(j+1)%sides]])
 f=np.array(f,dtype=np.uint32);vol=np.einsum('ij,ij->i',p[f[:,0]],np.cross(p[f[:,1]],p[f[:,2]])).sum()/6
 if vol<0:f=f[:,[0,2,1]];vol=-vol
 glbs[s['asset']['file']].replace(s['asset']['node'],p,f)
 if i in surface['entries']:surface['entries'][i]={'vertexCount':len(p),'extra':[],'reverse':False,'flips':[],'removed':[],'caps':[],'faces':len(f),'volumeMm3':float(vol)}
 c=s['vesselCourse'];c['radiusPolicy']='reconstruct-illustrative-tube';c['reviewStatus']='requires-anatomical-target' if c.get('missingTargets') else 'requires-anatomical-review';c['fitting']={'radiusProfile':{'method':'Illustrative ACA/ACom tube radii; six ACom perforators at 0.35 baseline diameter; continuous pericallosal taper and finer free tips; AR09 radius x1.30 with taper beyond last channel attachment; not patient measurements','node':i,'measuredPatientProfile':False,'tubeRadiusP05MedianP95':np.percentile(profile,[5,50,95]).tolist()},'aca166':{'brainIntersections':'accepted for approximate regional fit','source':'Broad spline sweeps compared with oblique plan; shared 3D frame; anterior AIF take-off; no calibrated deprojection','externalConnections':'ACA ends follow revised parents; external endpoints retained'}};c['meshQuality']={'watertightScope':'individual branch exterior','parentJoinType':'overlapping exteriors'}
 if not r['potential']:s['flowCourseGuide']={'geometrySha256':'pending','points':q.tolist()}
 report.append({'id':i,'vertices':len(p),'faces':len(f),'radiusMm':float(profile[0]),'distalRadiusRatio':float(profile[-1]/profile[0]),'maxTurnDegrees':float(np.degrees(np.arccos(np.clip((t[:-1]*t[1:]).sum(1),-1,1))).max())})
for file,g in glbs.items():
 h=g.save();surface['sourceHashes'][file]=h;surface.setdefault('assetRevisions',{})[file]=h[:20];actual=Glb(A/'public/anatomy'/file)
 for s in rows.values():
  if s.get('asset',{}).get('file')!=file:continue
  if s.get('vesselCourse'):s['vesselCourse']['geometrySha256']=h
  if s['id'] in new and s.get('flowCourseGuide'):
   p,f,_=actual.mesh(s['asset']['node']);s['flowCourseGuide']['geometrySha256']=hashlib.sha256(np.asarray(p,'<f4').tobytes()+np.asarray(f,'<u4').tobytes()).hexdigest()
M['release']='0.9.166';(A/'anatomy/generated/complete_manifest.json').write_text(json.dumps(M,indent=2));(A/'public/anatomy/dsa-surfaces.json').write_text(json.dumps(surface));v=json.loads((B/'public/anatomy/vessel-courses.json').read_text());v['release']='0.9.166';v['courses']=[s['vesselCourse'] for s in M['structures'] if s.get('vesselCourse')];(A/'public/anatomy/vessel-courses.json').write_text(json.dumps(v));(A/'docs/revision166-aca.json').write_text(json.dumps({'release':'0.9.166','method':'Smooth individual capped tubes with overlapping exterior junctions','ACAandAComParts':48,'connectionParts':8,'changed':report,'MCAmeshChanges':0},indent=2));print('Saved ACA/ACom meshes',len(new),flush=True)
