from decimation176 import *
B=A.parent/'inr-anatomy-atlas-v0.9.175';M=json.load(open(B/'anatomy/generated/complete_manifest.json'));rows={s['id']:s for s in M['structures']};cache=A/'.build-cache/extra176';cache.mkdir(exist_ok=True);report=[]
for file in ['models/brain-context.glb','models/craniofacial.glb']:
 g=Glb(B/'public/anatomy'/file)
 for k,s in enumerate(r for r in rows.values() if r.get('asset',{}).get('file')==file):
  path=cache/(s['id']+'.npz');rp=cache/(s['id']+'.json')
  if path.exists():report.append(json.load(open(rp)));continue
  p,f,n=g.mesh(s['asset']['node']);anchors=[]
  for r in rows.values():
   for a in ([r['surfaceAnchor']] if r.get('surfaceAnchor') else [])+r.get('secondarySurfaceAnchors',[]):
    if a['structureId']==s['id']:anchors.append(a)
  locked=np.unique([v for a in anchors for v in f[a['triangleIndex']]]) if anchors else None;tol=.04 if 'brain' in file else .025;old=trimesh.Trimesh(p,f,process=True);ar=audit(p,f)
  if ar['nonManifoldEdges'] or ar['disconnectedVertexFans'] or ar['degenerateIndexTriangles']:q,t=p,f;rec={'old':len(f),'new':len(f),'fallback':'retain existing complex topology'}
  else:q,t,rec=simplify(p,f,tol,.65,closed=old.is_watertight,method='meshopt',samples=3000,locks=locked)
  new=trimesh.Trimesh(q,t,process=True);check=audit(q,t)
  if check['nonManifoldEdges'] or check['disconnectedVertexFans'] or check['degenerateIndexTriangles']:q,t=p,f;rec.update(new=len(f),fallback='pinched topology')
  faces={tuple(sorted(tuple(x) for x in q[tri])):j for j,tri in enumerate(t)}
  if any(tuple(sorted(tuple(x) for x in p[f[a['triangleIndex']]])) not in faces for a in anchors):q,t=p,f;rec.update(new=len(f),fallback='anchor triangle protection')
  rec.update(id=s['id'],file=file,anchoredTriangles=len(anchors),closedBefore=bool(old.is_watertight));np.savez_compressed(path,p=q,f=t);rp.write_text(json.dumps(rec));report.append(rec);print(s['id'],len(f),len(t),rec.get('fallback','passed'),flush=True)
(A/'docs/revision176-context-candidates.json').write_text(json.dumps(report,indent=2))
