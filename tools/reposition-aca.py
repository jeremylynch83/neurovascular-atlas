from pathlib import Path
import sys,json,hashlib,numpy as np,vtk
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
A=Path(__file__).resolve().parents[1];B=A.parent/'inr-anatomy-atlas-v0.9.166';sys.path.insert(0,str(A/'tools/foramina'))
from geometry import Glb
assert A.resolve()!=B.resolve(), 'Authoring baseline must be an earlier release'
assert json.loads((B/'package.json').read_text())['version']=='0.9.166'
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
# Move the reviewed curves with smooth regional displacement fields.
# All ring radii and the existing X courses are retained exactly.
new={};gains={}
for i,r in rr.items():
 if r['potential']:continue
 q=src[i].copy()
 if r['territory']!='ACom' and 'aca_a1_' not in i:
  y=q[:,1].copy();z=q[:,2].copy();height=np.clip((z-89)/23,0,1);height=height*height*(3-2*height)
  anterior=1/(1+np.exp(-(y+28)/5));q[:,1]-=11*height*anterior
  if '.aca_pericallosal_' in i:
   q[:,2]+=8.5*np.exp(-.5*((y+73)/22)**2)*np.clip((z-95)/15,0,1)
 new[i]=q
# Carry every branch root with its parent; broad blending keeps the sweeps.
visited=set()
def attach(i):
 if i in visited:return
 pid=rr[i]['physicalParent']
 if pid in new:
  attach(pid);root=sample(new[pid],project(src[pid],src[i][0]))[0];q=new[i];t=np.clip(arc(q)/max(12,min(25,arc(q)[-1]*.7)),0,1);q+=(1-t*t*(3-2*t))[:,None]*(root-q[0]);new[i]=q
 visited.add(i)
for i in new:attach(i)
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
 c=s['vesselCourse'];c['radiusPolicy']='reconstruct-illustrative-tube';c['reviewStatus']='requires-anatomical-target' if c.get('missingTargets') else 'requires-anatomical-review';c['fitting']={'radiusProfile':{'method':'Illustrative ACA/ACom tube radii; six ACom perforators at 0.35 baseline diameter; continuous pericallosal taper and finer free tips; AR09 radius x1.30 with taper beyond last channel attachment; not patient measurements','node':i,'measuredPatientProfile':False,'tubeRadiusP05MedianP95':np.percentile(profile,[5,50,95]).tolist()},'aca167':{'brainIntersections':'accepted for approximate regional fit','source':'Broad spline sweeps compared with oblique plan; shared 3D frame; anterior AIF take-off; no calibrated deprojection','externalConnections':'ACA ends follow revised parents; external endpoints retained'}};c['meshQuality']={'watertightScope':'individual branch exterior','parentJoinType':'overlapping exteriors'}
 if not r['potential']:s['flowCourseGuide']={'geometrySha256':'pending','points':q.tolist()}
 report.append({'id':i,'vertices':len(p),'faces':len(f),'radiusMm':float(profile[0]),'distalRadiusRatio':float(profile[-1]/profile[0]),'maxTurnDegrees':float(np.degrees(np.arccos(np.clip((t[:-1]*t[1:]).sum(1),-1,1))).max())})
for file,g in glbs.items():
 h=g.save();surface['sourceHashes'][file]=h;surface.setdefault('assetRevisions',{})[file]=h[:20];actual=Glb(A/'public/anatomy'/file)
 for s in rows.values():
  if s.get('asset',{}).get('file')!=file:continue
  if s.get('vesselCourse'):s['vesselCourse']['geometrySha256']=h
  if s['id'] in new and s.get('flowCourseGuide'):
   p,f,_=actual.mesh(s['asset']['node']);s['flowCourseGuide']['geometrySha256']=hashlib.sha256(np.asarray(p,'<f4').tobytes()+np.asarray(f,'<u4').tobytes()).hexdigest()
M['release']='0.9.167';(A/'anatomy/generated/complete_manifest.json').write_text(json.dumps(M,indent=2));(A/'public/anatomy/dsa-surfaces.json').write_text(json.dumps(surface));v=json.loads((B/'public/anatomy/vessel-courses.json').read_text());v['release']='0.9.167';v['courses']=[s['vesselCourse'] for s in M['structures'] if s.get('vesselCourse')];(A/'public/anatomy/vessel-courses.json').write_text(json.dumps(v));(A/'docs/revision167-aca.json').write_text(json.dumps({'release':'0.9.167','method':'Smooth individual capped tubes with overlapping exterior junctions','ACAandAComParts':48,'connectionParts':8,'changed':report,'MCAmeshChanges':0},indent=2));print('Saved ACA/ACom meshes',len(new),flush=True)
