from decimation176 import *
B=A.parent/'inr-anatomy-atlas-v0.9.175';M=json.load(open(B/'anatomy/generated/complete_manifest.json'));rows={s['id']:s for s in M['structures']};g=Glb(B/'public/anatomy/models/complete-circulation.glb');results=json.load(open(A/'docs/revision176-candidates.json'));ids=[r['id'] for r in results];data={i:dict(np.load(A/'.build-cache/reduction176'/(str(k)+'.npz'))) for k,i in enumerate(ids)};groups={'cerebral':[i for i in ids if rows[i].get('vesselCourse',{}).get('meshQuality',{}).get('networkId')=='ica-aca-mca-168']};reverted=[];checks=[]
for side,root in [('right','artery.carotid.external.right'),('left','artery.carotid.external.right.left')]:
 fam={root}
 while True:
  n=len(fam);fam.update(i for i in ids if rows[i].get('parent') in fam and rows[i].get('displayGroup')!='anastomoses')
  if n==len(fam):break
 groups['eca-'+side]=sorted(fam)
for name,group in groups.items():
 for attempt in range(8):
  off=np.r_[0,np.cumsum([len(data[i]['p']) for i in group])];p,iv=np.unique(np.concatenate([data[i]['p'] for i in group]).astype(np.float32),axis=0,return_inverse=True);f=iv[np.concatenate([data[i]['f']+off[k] for k,i in enumerate(group)])];ar=audit(p,f);tm=trimesh.Trimesh(p,f,process=False);print(name,attempt,ar,flush=True)
  if ar['boundaryEdges']==0 and ar['nonManifoldEdges']==0 and ar['disconnectedVertexFans']==0 and ar['degenerateIndexTriangles']==0 and tm.is_winding_consistent and tm.is_volume:break
  e=np.sort(np.stack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],axis=1).reshape(-1,2),axis=1);_,ix,ct=np.unique(e,axis=0,return_inverse=True,return_counts=True);bad=np.where((ct[ix].reshape(-1,3)!=2).any(1))[0];owner=np.repeat(np.arange(len(group)),[len(data[i]['f']) for i in group]);which=np.unique(owner[bad]) if len(bad) else range(len(group))
  for k in which:
   i=group[k];p0,f0,n0=g.mesh(rows[i]['asset']['node']);data[i]['p']=p0;data[i]['f']=f0;reverted.append(i)
 else:raise RuntimeError(name)
 checks.append({'name':name,**ar,'watertight':True,'windingConsistent':True})
for k,i in enumerate(ids):np.savez_compressed(A/'.build-cache/reduction176'/(str(k)+'.npz'),**data[i])
(A/'.build-cache/verified176.json').write_text(json.dumps(checks));(A/'docs/revision176-protected-joins.json').write_text(json.dumps(sorted(set(reverted)),indent=2));print('SAVED PROTECTED JOINS',len(set(reverted)),flush=True)
