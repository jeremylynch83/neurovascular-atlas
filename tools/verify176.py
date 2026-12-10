from decimation176 import *
import hashlib
M=json.load(open(A/'anatomy/generated/complete_manifest.json'));rows={s['id']:s for s in M['structures']};g=Glb(A/'public/anatomy/models/complete-circulation.glb');sur=json.load(open(A/'public/anatomy/dsa-surfaces.json'));rec=json.load(open(A/'docs/revision176-network-checks.json'));out=[];fail=[]
for k,i in enumerate(rec['changed']):
 p,f,n=g.mesh(rows[i]['asset']['node']);sp,sf=proxy(p,f,sur['entries'][i]);ar=audit(sp,sf);tm=trimesh.Trimesh(sp,sf,process=False);okay=ar['boundaryEdges']==0 and ar['nonManifoldEdges']==0 and ar['disconnectedVertexFans']==0 and ar['degenerateIndexTriangles']==0 and tm.is_winding_consistent and tm.is_volume
 if not okay:fail.append({'id':i,**ar})
 out.append({'id':i,'vertices':len(p),'triangles':len(f),'closedDSAisolation':okay})
 if k%80==0:print('Verified decoded isolation',k,flush=True)
assert not fail,fail
(A/'docs/revision176-decoded-checks.json').write_text(json.dumps(out,indent=2));print('ALL DECODED PROXIES PASSED',len(out),flush=True)
# Audit the exact decoded app walls, not just in-memory decimator candidates.
groups={'cerebral':[i for i,s in rows.items() if s.get('vesselCourse',{}).get('meshQuality',{}).get('networkId')=='ica-aca-mca-168']}
for side,root in [('right','artery.carotid.external.right'),('left','artery.carotid.external.right.left')]:
 fam={root}
 while True:
  n=len(fam);fam.update(i for i,s in rows.items() if s.get('parent') in fam and s.get('asset') and s.get('displayGroup')!='anastomoses')
  if n==len(fam):break
 groups['eca-'+side]=sorted(fam)
net=[]
for name,ids in groups.items():
 ps=[];fs=[];off=0
 for i in ids:
  p,f,n=g.mesh(rows[i]['asset']['node']);ps.append(p);fs.append(f+off);off+=len(p)
 p,iv=np.unique(np.concatenate(ps).astype(np.float32),axis=0,return_inverse=True);f=iv[np.concatenate(fs)];ar=audit(p,f);tm=trimesh.Trimesh(p,f,process=False);assert ar['boundaryEdges']==0 and ar['nonManifoldEdges']==0 and ar['disconnectedVertexFans']==0 and ar['degenerateIndexTriangles']==0 and tm.is_winding_consistent and tm.is_volume,(name,ar);net.append({'network':name,**ar,'watertight':True,'positiveVolume':True,'windingConsistent':True});print('Decoded network',name,ar,flush=True)
(A/'docs/revision176-decoded-networks.json').write_text(json.dumps(net,indent=2))
