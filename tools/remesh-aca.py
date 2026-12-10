"""ACA/ACom smooth tube reconstruction; individual capped branches overlap at joins."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
from scipy.interpolate import splprep,splev,CubicSpline
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
A=Path(__file__).resolve().parents[1];B=A.parent/'inr-anatomy-atlas-v0.9.162';sys.path.insert(0,str(A/'tools/foramina'))
from geometry import Glb
M=json.loads((B/'anatomy/generated/complete_manifest.json').read_text());rows={s['id']:s for s in M['structures']};plan=json.loads((A/'anatomy/source/aca/courses.json').read_text());rr={r['id']:r for r in plan['routes']};surface=json.loads((B/'public/anatomy/dsa-surfaces.json').read_text());env=np.load(A/'anatomy/source/mca/skull-envelope.npz');centre=env['centre'];dirs=env['points']-centre;limits=np.linalg.norm(dirs,axis=1);dirs/=limits[:,None];tree=cKDTree(dirs);glbs={f:Glb(B/'public/anatomy'/f) for f in ['models/complete-circulation.glb','models/complete-anastomoses.glb']}
for f,g in glbs.items():g.path=A/'public/anatomy'/f
new={};radii={};original={}
for i,r in rr.items():
 s=rows[i];p,f,n=glbs[s['asset']['file']].mesh(s['asset']['node']);old=np.asarray(r['originalPoints']);old[:,1]*=-1;dist=cKDTree(old).query(p)[0];radius=float(np.clip(np.percentile(dist,45),.08,2.0));radius*=.5 if 'lenticulostriate' in i else (.35 if 'acom_' in i else (.6 if 'subcallosal' in i else (.7 if 'heubner' in i else 1.)));radius=min(radius,.12) if 'acom_' in i else radius;radius=min(radius,.72) if i=='artery.anterior.anterior_communicating' else radius;radius=.10 if r['potential'] else radius;radii[i]=radius;original[i]=(p,f)
 q=np.array(r['points']);q[:,1]*=-1
 if r['potential']:
  # Potential-link distal ends outside the MCA follow the unchanged baseline.
  for j,e in enumerate(r['connection']['endpoints']):
   if e not in rr:
    delta=old[0 if j==0 else -1]-q[0 if j==0 else -1];u=np.linspace(0,1,len(q));q+=((1-u) if j==0 else u)[:,None]*delta
 if 'aca_a1_' in i:
  delta=old[0]-q[0];u=np.r_[0,np.linalg.norm(np.diff(q,axis=0),axis=1).cumsum()];q+=np.clip(1-u/5,0,1)[:,None]*delta
 # Smooth in physical millimetres, then fit sparse C2 anchors.
 keep=np.r_[True,np.linalg.norm(np.diff(q,axis=0),axis=1)>1e-6];q=q[keep]
 arc=np.r_[0,np.linalg.norm(np.diff(q,axis=0),axis=1).cumsum()];length=arc[-1];u=np.linspace(0,length,max(80,int(length/.25)));q=np.column_stack([np.interp(u,arc,q[:,k]) for k in range(3)])
 ends=q[[0,-1]].copy();q=gaussian_filter1d(q,sigma=(1.4 if r['mainFramework'] else 2.3)/max(u[1]-u[0],.01),axis=0,mode='nearest');q[0]=ends[0];q[-1]=ends[1]
 step=4.5 if r['mainFramework'] else 5.5;v=np.linspace(0,1,max(6,int(length/step)+1));anchors=np.column_stack([np.interp(v,np.linspace(0,1,len(q)),q[:,k]) for k in range(3)])
 delta=anchors-centre;d=np.linalg.norm(delta,axis=1);cap=np.min(limits[tree.query(delta/d[:,None],k=6)[1]],axis=1)-radius-2.;anchors=centre+delta*np.minimum(1,cap/d)[:,None]
 q=CubicSpline(v,anchors,bc_type='natural')(np.linspace(0,1,max(60,int(length/.22))))
 new[i]=q
# One smooth backbone across the separately named A2-A5 mesh parts.
pcprofiles={}
for side in ['right','left']:
 ids=[f'artery.anterior.aca_pericallosal_{side}.segment.a{k}' for k in [2,3,4,5]]
 chunks=[np.array(rr[i]['points']) for i in ids];p=np.concatenate(chunks);p[:,1]*=-1
 keep=np.r_[True,np.linalg.norm(np.diff(p,axis=0),axis=1)>1e-6];p=p[keep];arc=np.r_[0,np.linalg.norm(np.diff(p,axis=0),axis=1).cumsum()];length=arc[-1];u=np.linspace(0,length,max(300,int(length/.22)));q=np.column_stack([np.interp(u,arc,p[:,k]) for k in range(3)]);ends=q[[0,-1]].copy();q=gaussian_filter1d(q,sigma=1.6/(u[1]-u[0]),axis=0,mode='nearest');q[[0,-1]]=ends
 v=np.linspace(0,1,max(10,int(length/5)));anchors=np.column_stack([np.interp(v,np.linspace(0,1,len(q)),q[:,k]) for k in range(3)]);delta=anchors-centre;rad=np.linalg.norm(delta,axis=1);cap=np.min(limits[tree.query(delta/rad[:,None],k=6)[1]],axis=1)-3.3;anchors=centre+delta*np.minimum(1,cap/rad)[:,None];sp=CubicSpline(v,anchors,bc_type='natural')
 lens=[np.linalg.norm(np.diff(c,axis=0),axis=1).sum() for c in chunks];bounds=np.r_[0,np.cumsum(lens)];bounds/=bounds[-1]
 for j,i in enumerate(ids):
  uu=np.linspace(bounds[j],bounds[j+1],max(60,int(lens[j]/.22)));new[i]=sp(uu);pcprofiles[i]=.95-(.95-.25)*(uu*uu*(3-2*uu));radii[i]=float(pcprofiles[i][0])
# Broad basal curvature, with unchanged ICA and ACom endpoints.
for side,sgn in [('right',1),('left',-1)]:
 sid='artery.anterior.aca_a1_'+side;q=new[sid];ss=np.r_[0,np.linalg.norm(np.diff(q,axis=0),axis=1).cumsum()];u=ss/ss[-1];bell=16*u*u*(1-u)*(1-u)
 q[:,2]-=(1.8 if side=='right' else 1.55)*bell;q[:,1]+=(.7 if side=='right' else .9)*bell;new[sid]=q
 sid='artery.anterior.aca_pericallosal_'+side+'.segment.a2';q=new[sid];ss=np.r_[0,np.linalg.norm(np.diff(q,axis=0),axis=1).cumsum()];u=np.clip(ss/23.,0,1);bell=np.sin(np.pi*u)**2
 q[:,0]+=sgn*((1.65 if side=='right' else 1.4)*bell-.35*np.sin(2*np.pi*u)**3);q[:,1]+=.55*bell;new[sid]=q
# Reattach each daughter to the final parent curve, with a short smooth blend.
for _ in range(3):
 for i,r in rr.items():
  parent=r['physicalParent']
  if parent in new and not r['potential']:
   p=new[i];target=new[parent][cKDTree(new[parent]).query(p[0])[1]];u=np.r_[0,np.linalg.norm(np.diff(p,axis=0),axis=1).cumsum()];delta=target-p[0];new[i]=p+(1-(np.clip(u/5,0,1)**2*(3-2*np.clip(u/5,0,1))))[:,None]*delta
for i,r in rr.items():
 if not r['potential']:continue
 old=np.array(r['originalPoints']);old[:,1]*=-1
 for j,e in enumerate(r['connection']['endpoints']):
  if e not in new:
   k=0 if j==0 else -1;p=new[i];u=np.linspace(0,1,len(p));target=old[k]
   if 'mca_' in e or any(x in e for x in ['prefrontal_cortical','anterior_parietal_cortical']):
    native,_,_=glbs[rows[i]['asset']['file']].mesh(rows[i]['asset']['node']);target=native[-2+j]
   new[i]+=((1-u) if j==0 else u)[:,None]*(target-p[k])
 for j,e in enumerate(r['connection']['endpoints']):
  if e not in new and '.aca_pericallosal_' in e:
   candidates=[e+'.segment.a'+str(k) for k in [2,3,4,5]];e=min(candidates,key=lambda z:cKDTree(new[z]).query(new[i][0 if j==0 else -1])[0])
  if e in new:
   k=0 if j==0 else -1;p=new[i];target=new[e][cKDTree(new[e]).query(p[k])[1]];u=np.linspace(0,1,len(p));new[i]+=((1-u) if j==0 else u)[:,None]*(target-p[k])
acom='artery.anterior.anterior_communicating'
qa=new[acom];u=np.linspace(0,1,len(qa));qa+=(1-u[:,None])*(new['artery.anterior.aca_a1_left'][-1]-qa[0])+u[:,None]*(new['artery.anterior.aca_a1_right'][-1]-qa[-1]);new[acom]=qa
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
 c=s['vesselCourse'];c['radiusPolicy']='reconstruct-illustrative-tube';c['reviewStatus']='requires-anatomical-target' if c.get('missingTargets') else 'requires-anatomical-review';c['fitting']={'radiusProfile':{'method':'Illustrative ACA/ACom tube radii; six ACom perforators at 0.35 baseline diameter; continuous pericallosal taper and finer free tips; not patient measurements','node':i,'measuredPatientProfile':False,'tubeRadiusP05MedianP95':np.percentile(profile,[5,50,95]).tolist()},'aca164':{'brainIntersections':'accepted for approximate regional fit','source':'complete course scaffold version 3','externalConnections':'MCA ends follow revised parents; external endpoints retained'}};c['meshQuality']={'watertightScope':'individual branch exterior','parentJoinType':'overlapping exteriors'}
 if not r['potential']:s['flowCourseGuide']={'geometrySha256':'pending','points':q.tolist()}
 report.append({'id':i,'vertices':len(p),'faces':len(f),'radiusMm':radius,'distalRadiusRatio':float(profile[-1]/profile[0]),'maxTurnDegrees':float(np.degrees(np.arccos(np.clip((t[:-1]*t[1:]).sum(1),-1,1))).max())})
for file,g in glbs.items():
 h=g.save();surface['sourceHashes'][file]=h;surface.setdefault('assetRevisions',{})[file]=h[:20];actual=Glb(A/'public/anatomy'/file)
 for s in rows.values():
  if s.get('asset',{}).get('file')!=file:continue
  if s.get('vesselCourse'):s['vesselCourse']['geometrySha256']=h
  if s['id'] in new and s.get('flowCourseGuide'):
   p,f,_=actual.mesh(s['asset']['node']);s['flowCourseGuide']['geometrySha256']=hashlib.sha256(np.asarray(p,'<f4').tobytes()+np.asarray(f,'<u4').tobytes()).hexdigest()
M['release']='0.9.164';(A/'anatomy/generated/complete_manifest.json').write_text(json.dumps(M,indent=2));(A/'public/anatomy/dsa-surfaces.json').write_text(json.dumps(surface));v=json.loads((B/'public/anatomy/vessel-courses.json').read_text());v['release']='0.9.164';v['courses']=[s['vesselCourse'] for s in M['structures'] if s.get('vesselCourse')];(A/'public/anatomy/vessel-courses.json').write_text(json.dumps(v));(A/'docs/revision164-aca.json').write_text(json.dumps({'release':'0.9.164','method':'Smooth individual capped tubes with overlapping exterior junctions','ACAandAComParts':48,'connectionParts':8,'changed':report,'MCAmeshChanges':0},indent=2));print('Saved ACA/ACom meshes',len(new),flush=True)
