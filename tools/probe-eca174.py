from pathlib import Path
import sys,json,numpy as np,trimesh,manifold3d as md
A=Path(__file__).resolve().parents[1];B=A.parent/'inr-anatomy-atlas-v0.9.173';sys.path.insert(0,str(A/'tools/foramina'));from geometry import Glb
M=json.load(open(B/'anatomy/generated/complete_manifest.json'));rows={r['id']:r for r in M['structures']};sur=json.load(open(B/'public/anatomy/dsa-surfaces.json'));flow=json.load(open(B/'public/anatomy/dsa-flow.json'))['entries'];families={}
for side,root in [('right','artery.carotid.external.right'),('left','artery.carotid.external.right.left')]:
 fam={root}
 while True:
  n=len(fam);fam.update(i for i,r in rows.items() if r.get('parent') in fam and r.get('displayGroup')!='anastomoses')
  if len(fam)==n:break
 families[side]=sorted(i for i in fam if rows[i].get('asset'))
ids=sorted(set(sum(list(families.values()),[])));start=md.Manifold.reserve_ids(len(ids));idmap={i:start+k for k,i in enumerate(ids)};g=Glb(B/'public/anatomy/models/complete-circulation.glb');models={};reports=[]
for k,i in enumerate(ids):
 p,f,_=g.mesh(rows[i]['asset']['node']);e=sur['entries'][i];fl=set(e['flips']);rm=set(e['removed']);f=np.array([t[[0,2,1]] if e['reverse']!=(j in fl) else t for j,t in enumerate(f) if j not in rm],np.uint32).reshape(-1,3);p=np.r_[p,np.asarray(e['extra']).reshape(-1,3)];f=np.r_[f,np.asarray(e['caps'],np.uint32).reshape(-1,3)];p,inv=np.unique(p.astype(np.float32),axis=0,return_inverse=True);f=inv[f].astype(np.uint32);tm=trimesh.Trimesh(p,f,process=False);trimesh.repair.fix_normals(tm,multibody=True);f=tm.faces.astype(np.uint32);o=md.Manifold(md.Mesh(p,f,run_index=np.array([0,f.size],np.uint32),run_original_id=np.array([idmap[i]],np.uint32)));assert o.status()==md.Error.NoError,(i,o.status());models[i]=o;np.savez_compressed(A/'anatomy/source/eca-fusion'/('input-'+str(k)+'.npz'),p=p,f=f);reports.append({'id':i,'triangles':len(f),'euler':tm.euler_number,'volume':float(tm.volume),'components':len(o.decompose())})
 if k%25==0:print('IMPORTED',k,flush=True)
del g
(A/'anatomy/source/eca-fusion/inputs.json').write_text(json.dumps({'families':families,'ids':ids,'start':start,'guides':{i:rows[i].get('flowCourseGuide',{}).get('points',flow[i]['points']) for i in ids}},indent=2));(A/'docs/revision174-inputs.json').write_text(json.dumps(reports,indent=2));print('TOTAL',sum(r['triangles'] for r in reports),flush=True)
for side,fam in families.items():
 root='artery.carotid.external.right' if side=='right' else 'artery.carotid.external.right.left';missing=[]
 for i in fam:
  if i==root:continue
  parent=rows[i]['parent'];hit=models[i]^models[parent]
  if hit.volume()<1e-7:missing.append(i)
 print('NONPOSITIVE_PARENT_JOINS',side,len(missing),missing,flush=True)
 o=md.Manifold.batch_boolean([models[i] for i in fam],md.OpType.Add);components=sorted(o.decompose(),key=lambda c:abs(c.volume()),reverse=True);summary=[]
 for c in components:
  if abs(c.volume())<.001:continue
  mm=c.to_mesh();names=[ids[int(oid)-start] for j,oid in enumerate(mm.run_original_id) if mm.run_index[j+1]>mm.run_index[j]];summary.append({'volume':c.volume(),'parts':len(names),'ids':names if len(names)<10 else []})
 print('UNION',side,o.status(),o.num_tri(),summary,flush=True)
