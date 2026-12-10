from decimation176 import *
B=A.parent/'inr-anatomy-atlas-v0.9.175';M=json.load(open(B/'anatomy/generated/complete_manifest.json'));rows={s['id']:s for s in M['structures']};sur=json.load(open(B/'public/anatomy/dsa-surfaces.json'));g=Glb(B/'public/anatomy/models/complete-circulation.glb');flow=json.load(open(B/'public/anatomy/dsa-flow.json'))['entries'];cache=A/'.build-cache/reduction176';rs=[json.load(open(p)) for p in sorted(cache.glob('*.json'),key=lambda p:int(p.stem))];upgrades=0
def work(item):
 k,rec=item
 i=rec['id'];tol=rec.get('toleranceMm',0)
 if rec.get('meshoptTrialed3') or not tol or i not in sur['entries'] or rows[i].get('vesselCourse',{}).get('meshQuality',{}).get('networkId')!='eca-bilateral-174':return k,rec
 tol=min(.03,max(.001,(abs(sur['entries'][i]['volumeMm3'])/(np.pi*max(flow.get(i,{}).get('length',1),.1)))**.5*.05));z=dict(np.load(cache/(str(k)+'.npz')));p,f,_=g.mesh(rows[i]['asset']['node']);q,t,nr=simplify(p,f,tol,.75,method="meshopt")
 if len(t)<len(z['f']):
  ar=audit(q,t)
  if ar['nonManifoldEdges']==0 and ar['disconnectedVertexFans']==0 and ar['degenerateIndexTriangles']==0:z['p']=q;z['f']=t;rec={**nr,'id':i,'proxy':rec['proxy']}
 sp,sf=proxy(p,f,sur['entries'][i]);q,t,nr=simplify(sp,sf,tol,.75,closed=True,method="meshopt")
 if len(t)<len(z['proxyF']):
  ar=audit(q,t)
  if ar['boundaryEdges']==0 and ar['nonManifoldEdges']==0 and ar['disconnectedVertexFans']==0 and ar['degenerateIndexTriangles']==0:z['proxyP']=q;z['proxyF']=t;rec['proxy']=nr
 rec['meshoptTrialed3']=True
 np.savez_compressed(cache/(str(k)+'.npz'),**z);(cache/(str(k)+'.json')).write_text(json.dumps(rec));rs[k]=rec
 return k,rec

from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(max_workers=4) as pool:
 for done,(k,rec) in enumerate(pool.map(work,((k,r) for k,r in enumerate(rs) if k>=int(sys.argv[1] if len(sys.argv)>1 else 0)))):
  rs[k]=rec
  if done%25==0:print('Processed',done,'of',len(rs),flush=True)
(A/'docs/revision176-candidates.json').write_text(json.dumps(rs,indent=2));print('UPGRADED',upgrades,sum(r['old'] for r in rs),sum(r['new'] for r in rs),flush=True)
