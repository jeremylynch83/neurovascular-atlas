from decimation176 import *
import hashlib,struct,base64
B=A.parent/'inr-anatomy-atlas-v0.9.175';M=json.load(open(B/'anatomy/generated/complete_manifest.json'));rows={s['id']:s for s in M['structures']};sur=json.load(open(B/'public/anatomy/dsa-surfaces.json'));flow=json.load(open(B/'public/anatomy/dsa-flow.json'))['entries'];file='models/complete-circulation.glb';g=Glb(B/'public/anatomy'/file);ids=sorted(i for i,s in rows.items() if s.get('asset',{}).get('file')==file);cache=A/'.build-cache/reduction176';cache.mkdir(parents=True,exist_ok=True);results=[]
for k,i in enumerate(ids):
 path=cache/(str(k)+'.npz');rp=cache/(str(k)+'.json')
 if path.exists() and rp.exists():results.append(json.load(open(rp)));continue
 p,f,n=g.mesh(rows[i]['asset']['node'])
 if i not in sur['entries']:
  rec={'id':i,'old':len(f),'new':len(f),'fallback':'protected without isolation proxy','proxy':{'old':len(f),'new':len(f)}};np.savez_compressed(path,p=p,f=f,proxyP=p,proxyF=f);rp.write_text(json.dumps(rec));results.append(rec);continue
 sp,sf=proxy(p,f,sur['entries'][i]);vol=abs(trimesh.Trimesh(sp,sf,process=False).volume);r=(vol/(np.pi*max(flow.get(i,{}).get('length',1),.1)))**.5;tol=min(.02,max(.001,r*.0075));q,t,rec=simplify(p,f,tol,.75)
 if rec.get('fallback')=='measured error':q,t,rec=simplify(p,f,tol,.75,error_scale=.001)
 if len(t)!=len(f):
  ar=audit(q,t)
  if ar['nonManifoldEdges'] or ar['disconnectedVertexFans'] or ar['degenerateIndexTriangles']:q,t=p,f;rec.update(new=len(f),fallback='pinched mesh')
 sq,st,srec=simplify(sp,sf,tol,.75,closed=True)
 if srec.get('fallback')=='measured error':sq,st,srec=simplify(sp,sf,tol,.75,closed=True,error_scale=.001)
 if len(st)!=len(sf):
  ar=audit(sq,st)
  if ar['boundaryEdges'] or ar['nonManifoldEdges'] or ar['disconnectedVertexFans'] or ar['degenerateIndexTriangles']:sq,st=sp,sf;srec.update(new=len(sf),fallback='pinched proxy')
 rec.update(id=i,proxy=srec);np.savez_compressed(path,p=q,f=t,proxyP=sq,proxyF=st);rp.write_text(json.dumps(rec));results.append(rec)
 if k%20==0:print('Candidate',k,'of',len(ids),'triangles',sum(v['old'] for v in results),sum(v['new'] for v in results),flush=True)
(A/'docs/revision176-candidates.json').write_text(json.dumps(results,indent=2));print('CANDIDATES COMPLETE',sum(v['old'] for v in results),sum(v['new'] for v in results),flush=True)
