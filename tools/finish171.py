from pathlib import Path
s=Path(__file__).with_name('optimise171.py').read_text();exec(s[:s.index('for k,i in enumerate(ids):')]);data=[];oldshapes=[]
for k,i in enumerate(ids):
 z=np.load(A/'anatomy/source/optimisation'/('part-'+str(k)+'.npz'));data.append({v:z[v] for v in z.files});p,f,_=g.mesh(rows[i]['asset']['node']);oldshapes.append((p,f))
reverted=[]
for iteration in range(6):
 out=[z['p'] for z in data];offsets=np.r_[0,np.cumsum([len(p) for p in out])];ff=np.concatenate([z['f']+offsets[k] for k,z in enumerate(data)]);pp,inv=np.unique(np.concatenate(out).astype(np.float32),axis=0,return_inverse=True);ff=inv[ff];m=trimesh.Trimesh(pp,ff,process=False);print('Closure pass',iteration,m.is_watertight,m.is_winding_consistent,flush=True)
 if m.is_watertight and m.is_winding_consistent and m.is_volume:break
 e=np.sort(np.stack([ff[:,[0,1]],ff[:,[1,2]],ff[:,[2,0]]],axis=1).reshape(-1,2),axis=1);_,ei,counts=np.unique(e,axis=0,return_inverse=True,return_counts=True);bad=np.where((counts[ei].reshape(-1,3)!=2).any(1))[0];owner=np.repeat(np.arange(len(ids)),[len(z['f']) for z in data]);which=np.unique(owner[bad]);assert len(which)>0
 for k in which:
  p,f=oldshapes[k];data[k]['p']=p;data[k]['f']=f;reverted.append(ids[k]);print('Protected shared join',ids[k],flush=True)
else:raise RuntimeError('Cannot preserve closure')
results=[];out=[];faces=[];offset=0
for k,(i,z) in enumerate(zip(ids,data)):
 q,t=z['p'],z['f'];op,of=oldshapes[k];tol=.002 if i in perfs else .015;results.append({'id':i,'oldTriangles':len(of),'newTriangles':len(t),'validatedSampleErrorUpperBoundMm':tol*1.5,'retainedForJoinedClosure':i in reverted});np.savez_compressed(A/'anatomy/source/optimisation'/('part-'+str(k)+'.npz'),**z);out.append(q);faces.append(t+offset);offset+=len(q)
(A/'docs/revision171-join-protection.json').write_text(json.dumps(sorted(set(reverted)),indent=2));exec(s[s.index('p,inv=np.unique(np.concatenate(out)'):])
