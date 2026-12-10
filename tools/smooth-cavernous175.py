"""Smooth only the bilateral ascending petrous/cavernous transition.

Cross-section fits bridge the short source kink without mesh decimation or
Laplacian shrinkage. The same local map updates shared walls and DSA proxies.
"""
from pathlib import Path
import sys,json,hashlib,struct,numpy as np,trimesh
from scipy.interpolate import CubicSpline
A=Path(__file__).resolve().parents[1];B=A.parent/'inr-anatomy-atlas-v0.9.174'
sys.path.insert(0,str(A/'tools/foramina'));from geometry import Glb,normals
sys.path.insert(0,str(A/'tools'));from arterial_topology173 import audit
M=json.load(open(B/'anatomy/generated/complete_manifest.json'));rows={s['id']:s for s in M['structures']};sur=json.load(open(B/'public/anatomy/dsa-surfaces.json'));file='models/complete-circulation.glb';g=Glb(B/'public/anatomy'/file);g.path=A/'public/anatomy'/file;changed={};reports=[];params={}
def blend(t):
 t=np.clip(t,0,1);return t*t*t*(10+t*(-15+6*t))
def fit(side):
 parts=[g.mesh(rows[f'artery.anterior.internal_carotid_{side}.segment.{seg}']['asset']['node']) for seg in ['petrous','cavernous']];p=np.concatenate([r[0] for r in parts]);f=np.concatenate([parts[0][1],parts[1][1]+len(parts[0][0])]);tm=trimesh.Trimesh(p,f,process=True);samples=[]
 for z in np.arange(53,64.01,.125):
  v=trimesh.intersections.mesh_plane(tm,[0,0,1],[0,0,z]).reshape(-1,3)[:,:2];c=v.mean(0);x=v-c;co=np.linalg.lstsq(np.c_[x[:,0]**2,2*x[:,0]*x[:,1],x[:,1]**2,x[:,0],x[:,1]],np.ones(len(x)),rcond=None)[0];Q=np.array([[co[0],co[1]],[co[1],co[2]]]);cc=-np.linalg.solve(Q,co[3:])/2;Q/=1+cc@Q@cc;samples.append([z,*(c+cc),Q[0,0],Q[0,1],Q[1,1]])
 samples=np.array(samples);z=samples[:,0];safe=(z<=55.5)|(z>=60);coeff=np.polynomial.polynomial.polyfit((z[safe]-58)/5,samples[safe,1:],4);params[side]={'samples':samples.tolist(),'polynomial':coeff.tolist(),'activeZmm':[54.5,62.5]}
 return CubicSpline(z,samples[:,1:]),coeff
fits={s:fit(s) for s in ['right','left']}
def warp(p,side,wall=False):
 q=p.copy();sel=(p[:,2]>54.5)&(p[:,2]<62.5)
 if not sel.any():return q
 v=p[sel];z=v[:,2];old=fits[side][0](z);new=np.polynomial.polynomial.polyval((z-58)/5,fits[side][1]).T;delta=v[:,:2]-old[:,:2];den=np.sqrt(new[:,2]*delta[:,0]**2+2*new[:,3]*delta[:,0]*delta[:,1]+new[:,4]*delta[:,1]**2);r=np.sqrt(old[:,2]*delta[:,0]**2+2*old[:,3]*delta[:,0]*delta[:,1]+old[:,4]*delta[:,1]**2)
 radial=np.ones(len(v)) if wall else np.where((r>.85)&(r<1.15),1,r);target=new[:,:2]+delta*(radial/np.maximum(den,1e-12))[:,None];w=blend((z-54.5)/1.5)*blend((62.5-z)/1.5);q[sel,:2]=v[:,:2]+w[:,None]*(target-v[:,:2]);return q
for side in ['right','left']:
 ids=[f'artery.anterior.internal_carotid_{side}.segment.{seg}' for seg in ['petrous','cavernous']];pp=[];ff=[];off=0
 for i in ids:
  s=rows[i];p,f,n=g.mesh(s['asset']['node']);q=warp(p,side,True).astype(np.float32);changed[i]=(p,f,n,q);pp.append(q);ff.append(f+off);off+=len(q)
 wp,inv=np.unique(np.concatenate(pp),axis=0,return_inverse=True);wf=inv[np.concatenate(ff)];wn=normals(wp,wf);off=0
 for i in ids:
  p,f,n,q=changed[i];nnew=wn[inv[off:off+len(q)]];off+=len(q);active=np.linalg.norm(q-p,axis=1)>0;nnew[~active]=n[~active];s=rows[i];g.replace(s['asset']['node'],q,f,nnew)
  e=sur['entries'][i];e['extra']=warp(np.asarray(e['extra'],float).reshape(-1,3),side).astype(np.float32).tolist();extra=np.asarray(e['extra']).reshape(-1,3);sp=np.r_[q,extra];fl=set(e['flips']);rm=set(e['removed']);sf=np.asarray([v[[0,2,1]] if e['reverse']!=(j in fl) else v for j,v in enumerate(f) if j not in rm],np.uint32).reshape(-1,3);sf=np.r_[sf,np.asarray(e['caps'],np.uint32).reshape(-1,3)];proxy=trimesh.Trimesh(sp,sf,process=True);assert proxy.is_watertight and proxy.is_winding_consistent and proxy.is_volume,(i,'proxy');e['volumeMm3']=float(proxy.volume)
  guide=s.get('flowCourseGuide',{}).get('points')
  if guide:s['flowCourseGuide']['points']=warp(np.array(guide),side).tolist()
  rec={'id':i,'movedVertices':int(active.sum()),'maximumDisplacementMm':float(np.linalg.norm(q-p,axis=1).max()),'closedDSAisolation':True};reports.append(rec);print(rec,flush=True)
oldh=hashlib.sha256((B/'public/anatomy'/file).read_bytes()).hexdigest();g.save();del g
src=(A/'tools/repair-arteries173.py').read_text();exec(src[src.index('def compact('):src.index("for file in ['models/complete-circulation.glb'")]);h=compact(A/'public/anatomy'/file);g=Glb(A/'public/anatomy'/file)
for s in rows.values():
 if s.get('asset',{}).get('file')!=file:continue
 c=s.get('vesselCourse')
 if c:
  c['geometrySha256']=h
  if 'fusion168' in c.get('fitting',{}):c['fitting']['fusion168']['geometrySha256']=h
 if s['id'] in changed:
  q,t,n=g.mesh(s['asset']['node']);s.setdefault('anatomy',{}).update(bounds=[q.min(0).tolist(),q.max(0).tolist()],centroid=q.mean(0).tolist(),positionSha256=hashlib.sha256(np.asarray(q,'<f4').tobytes()).hexdigest(),indicesSha256=hashlib.sha256(np.asarray(t,'<u4').tobytes()).hexdigest());s['flowCourseGuide']['geometrySha256']=hashlib.sha256(np.asarray(q,'<f4').tobytes()+np.asarray(t,'<u4').tobytes()).hexdigest();c.setdefault('fitting',{})['localSmooth175']={'zRangeMm':[54.5,62.5],'method':'smooth elliptical cross-section bridge across the short petrous/cavernous kink'}
# Verify the whole decoded joined arterial exterior and unchanged other payloads.
old=Glb(B/'public/anatomy'/file);pp=[];ff=[];off=0;preserved=0
for s in rows.values():
 if s.get('asset',{}).get('file')!=file:continue
 p,f,n=g.mesh(s['asset']['node']);op,of,on=old.mesh(s['asset']['node'])
 if s['id'] not in changed:
  assert np.array_equal(p,op) and np.array_equal(f,of) and np.array_equal(n,on),s['id'];preserved+=1
 if s.get('vesselCourse',{}).get('meshQuality',{}).get('networkId')=='ica-aca-mca-168':
  pp.append(p);ff.append(f+off);off+=len(p)
p,inv=np.unique(np.concatenate(pp).astype(np.float32),axis=0,return_inverse=True);f=inv[np.concatenate(ff)];check=audit(p,f);assert check['boundaryEdges']==0 and check['nonManifoldEdges']==0 and check['disconnectedVertexFans']==0 and check['degenerateIndexTriangles']==0,check;tm=trimesh.Trimesh(p,f,process=False);assert tm.is_watertight and tm.is_winding_consistent and tm.is_volume
print('JOINED ICA NETWORK WALL',check,'unchanged parts',preserved,flush=True)
M['release']='0.9.175';M.setdefault('assetRevisions',{})[file]=h[:20];M.setdefault('assetByteSizes',{})[file]=(A/'public/anatomy'/file).stat().st_size;sur['sourceHashes'][file]=h;sur['assetRevisions'][file]=h[:20]
(A/'anatomy/generated/complete_manifest.json').write_text(json.dumps(M,indent=2));(A/'public/anatomy/dsa-surfaces.json').write_text(json.dumps(sur));v=json.load(open(B/'public/anatomy/vessel-courses.json'));v['release']='0.9.175';v['courses']=[s['vesselCourse'] for s in M['structures'] if s.get('vesselCourse')];(A/'public/anatomy/vessel-courses.json').write_text(json.dumps(v));(A/'docs/revision175-ica-smoothing.json').write_text(json.dumps({'release':'0.9.175','parts':reports,'joinedICA_ACA_MCA_PosteriorWall':check,'watertight':True,'windingConsistent':True,'unchangedOtherArterialParts':preserved},indent=2));(A/'anatomy/source/cavernous175').mkdir(exist_ok=True);(A/'anatomy/source/cavernous175/cross-section-map.json').write_text(json.dumps(params))
# Store the exact revised meshes for direct comparison rendering.
out=np.load(B/'ica-before.npy',allow_pickle=True).item()
for i in changed:out[i]=g.mesh(rows[i]['asset']['node'])
np.save(A/'ica-after.npy',out,allow_pickle=True)
