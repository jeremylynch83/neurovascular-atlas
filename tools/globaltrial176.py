from decimation176 import *
B=A.parent/'inr-anatomy-atlas-v0.9.175';M=json.load(open(B/'anatomy/generated/complete_manifest.json'));rows={s['id']:s for s in M['structures']};g=Glb(B/'public/anatomy/models/complete-circulation.glb');groups={}
for side,root in [('right','artery.carotid.external.right'),('left','artery.carotid.external.right.left')]:
 fam={root}
 while True:
  n=len(fam);fam.update(i for i,s in rows.items() if s.get('parent') in fam and s.get('asset') and s.get('displayGroup')!='anastomoses')
  if n==len(fam):break
 groups[side]=sorted(fam)
for name,ids in groups.items():
 ps=[];fs=[];off=0;labels=[]
 for k,i in enumerate(ids):
  p,f,_=g.mesh(rows[i]['asset']['node']);ps.append(p);fs.append(f+off);labels.extend([k]*len(f));off+=len(p)
 p,iv=np.unique(np.concatenate(ps).astype(np.float32),axis=0,return_inverse=True);f=iv[np.concatenate(fs)];print('GLOBAL INPUT',name,len(f),flush=True)
 for scale in [.03,.001]:
  q,t,r=simplify(p,f,.025,.6,closed=True,samples=6000,error_scale=scale);print(name,scale,r,flush=True)
  if len(t)<len(f):
   target=poly(p,f);loc=vtk.vtkStaticCellLocator();loc.SetDataSet(target);loc.BuildLocator();lab=np.asarray(labels);newlab=[];cid=vtk.reference(0);sid=vtk.reference(0);d2=vtk.reference(0.);closest=[0.,0.,0.]
   for c in q[t].mean(1):loc.FindClosestPoint(c,closest,cid,sid,d2);newlab.append(lab[int(cid)])
   np.savez_compressed(A/'.build-cache'/('global176-'+name+'.npz'),p=q,f=t,labels=newlab,ids=ids);(A/'docs'/('revision176-global-'+name+'.json')).write_text(json.dumps(r,indent=2));break
