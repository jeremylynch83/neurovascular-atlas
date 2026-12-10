from decimation176 import *
B=A.parent/'inr-anatomy-atlas-v0.9.175';M=json.load(open(B/'anatomy/generated/complete_manifest.json'));g=Glb(B/'public/anatomy/models/complete-circulation.glb');flow=json.load(open(B/'public/anatomy/dsa-flow.json'))['entries'];sur=json.load(open(B/'public/anatomy/dsa-surfaces.json'));rows=[s for s in M['structures'] if s.get('asset',{}).get('file')=='models/complete-circulation.glb'];selected=[]
for term in ['ICA cavernous right','ICA cervical right','ICA petrous left','MCA M1 right','External carotid','Superficial temporal','Middle meningeal','Basilar','ICA cavernous left']:
 match=next((s for s in rows if term.lower()==s['asset']['node'].lower()),None)
 if match:selected.append(match)
selected+=sorted([s for s in rows if s.get('vesselCourse',{}).get('meshQuality',{}).get('networkId')=='eca-bilateral-174'],key=lambda s:len(g.mesh(s['asset']['node'])[1]),reverse=True)[:3]
out=[]
for s in selected:
 p,f,n=g.mesh(s['asset']['node']);sp,sf=proxy(p,f,sur['entries'][s['id']]);r=(abs(trimesh.Trimesh(sp,sf,process=False).volume)/(np.pi*max(flow[s['id']]['length'],.1)))**.5;tol=min(.02,max(.0015,r*.0075))
 for method,red in [('pro',.4),('pro',.6),('pro',.75),('quadric',.6)]:
  q,t,rec=simplify(p,f,tol,red,method=method);rec.update(id=s['id'],reductionTarget=red);out.append(rec);print(rec,flush=True)
(A/'docs/revision176-trials.json').write_text(json.dumps(out,indent=2))
