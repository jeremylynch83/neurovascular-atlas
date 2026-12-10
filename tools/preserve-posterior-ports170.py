"""Keep shared wall attachment rings of unchanged potential channels fixed."""
from pathlib import Path
path=Path(__file__).with_name('refine-posterior170.py');s=path.read_text();exec(s[:s.index('for i in ids:')]);cached=json.load(open(A/'anatomy/source/posterior/inputs170.json'));perfs=set(cached['perfs']);links=[r for r in rows.values() if r.get('asset',{}).get('file')=='models/complete-anastomoses.glb' and set(r.get('endpoints',[]))&post];ag=Glb(B/'public/anatomy/models/complete-anastomoses.glb');ports={};report=[]
for r in links:
 pp,_,_=ag.mesh(r['asset']['node'])
 for i in set(r.get('endpoints',[]))&post:ports.setdefault(i,[]).append(pp)
for i,clouds in ports.items():
 if i in perfs:continue
 pp,ff,_=g.mesh(rows[i]['asset']['node']);rr=sur['entries'][i];flips=set(rr['flips']);removed=set(rr['removed']);ff=np.array([t[[0,2,1]] if rr['reverse']!=(j in flips) else t for j,t in enumerate(ff) if j not in removed],np.uint32).reshape(-1,3);pp=np.r_[pp,np.asarray(rr['extra']).reshape(-1,3)];ff=np.r_[ff,np.asarray(rr['caps']).reshape(-1,3)];pp,ff=weld(pp,ff);k=ids.index(i);z=np.load(A/'anatomy/source/posterior'/('input-'+str(k)+'.npz'));np_,nf=z['p'],z['f'];assert len(np_)==len(pp),i
 dd,_=cKDTree(np.concatenate(clouds)).query(pp);shared=pp[dd<.0001]
 if not len(shared):report.append({'id':i,'sharedVertices':0,'action':'no shared wall ring in delivered source'});continue
 dist,_=cKDTree(shared).query(pp);t=np.clip((dist-.10)/2.,0,1);w=t*t*(3-2*t);out=pp+(np_-pp)*w[:,None];obj=solid(i,out,nf);np.savez_compressed(A/'anatomy/source/posterior'/('input-'+str(k)+'.npz'),p=out,f=nf);report.append({'id':i,'sharedVertices':len(shared),'maximumRestoredDisplacementMm':float(np.linalg.norm(out-np_,axis=1).max()),'action':'source attachment ring preserved'})
(A/'docs/revision170-potential-ports.json').write_text(json.dumps(report,indent=2));print('Pinned',len(report),'endpoint vessels',sum(x['sharedVertices'] for x in report),'vertices',flush=True)
