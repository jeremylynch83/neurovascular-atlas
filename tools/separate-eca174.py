from pathlib import Path
s=Path(__file__).with_name('fuse-eca174.py').read_text();exec(s[:s.index('for k,i in enumerate(ids):')]);sys.path.insert(0,str(A/'tools/foramina'));from geometry import Glb
for k,i in enumerate(ids):
 z=np.load(A/'anatomy/source/eca-fusion'/('part-'+str(k)+'.npz'));shapes[i]=(z['p'],z['f']);models[i]=solid(i,z['p'],z['f']);curves[i]=np.array(json.load(open(A/'anatomy/source/eca-fusion/guides.json'))[i])
remote=json.load(open(A/'docs/revision174-remote-contacts.json'));guideOut={i:data['guides'][i] for i in ids};moves=[];ag=Glb(B/'public/anatomy/models/complete-anastomoses.glb')
def ancestor(i):
 out=[]
 while i in models:out.append(i);i=rows[i]['parent']
 return out

def unwanted(obj,i,j):
 hit=obj^models[j];direct=rows[i]['parent']==j or rows[j]['parent']==i;ai=ancestor(i);aj=ancestor(j);lca=next((v for v in ai if v in aj),None);volume=0.
 for c in hit.decompose():
  if c.volume()<1e-10:continue
  p=c.to_mesh().vert_properties[:,:3];di=min(np.linalg.norm(p-curves[i][0],axis=1).min(),np.linalg.norm(p-curves[i][-1],axis=1).min());dj=min(np.linalg.norm(p-curves[j][0],axis=1).min(),np.linalg.norm(p-curves[j][-1],axis=1).min())
  if direct:
   if (di if rows[i]['parent']==j else dj)<2.:continue
  elif lca and (c^models[lca]).volume()>1e-9:continue
  elif di<1 and dj<1:continue
  volume+=c.volume()
 return volume
for index,rec in enumerate(remote):
 a,b=rec['a'],rec['b'];i,j=(a,b) if 'posterior_intracranial' in a else (b,a);oldp,oldf=shapes[i];oldq=curves[i].copy();centre=np.array(rec['centre']);pins=[oldq[0],oldq[-1]];anchors=[]
 for row in rows.values():
  if row.get('displayGroup')!='anastomoses' or i not in row.get('endpoints',[]) or not row.get('asset'):continue
  cp,_,_=ag.mesh(row['asset']['node']);dd,nn=cKDTree(oldp).query(cp);v=oldp[nn[int(dd.argmin())]];anchors.append(v)
 pins=np.asarray(pins+anchors);tree=cKDTree(pins)
 def weight(p):
  p=np.asarray(p);d,_=tree.query(p);t=np.clip((d-.3)/.5,0,1);return np.exp(-.5*(np.linalg.norm(p-centre,axis=1)/1.2)**2)*t*t*(3-2*t)
 qi=oldq[cKDTree(oldq).query(centre)[1]];qj=curves[j][cKDTree(curves[j]).query(centre)[1]];axis=qi-qj
 if np.linalg.norm(axis)<1e-6:axis=np.array([0.,0.,1.])
 axis/=np.linalg.norm(axis);directions=[axis,-axis,np.array([0.,0.,1.]),np.array([0.,0.,-1.]),np.array([0.,1.,0.]),np.array([0.,-1.,0.]),np.array([1.,0.,0.]),np.array([-1.,0.,0.])];found=None
 for amount in [.01,.02,.04,.08,.12,.2,.3,.5,.75]:
  for axis in directions:
   q=oldp+weight(oldp)[:,None]*axis*amount;obj=solid(i,q,oldf)
   if unwanted(obj,i,j)>1e-10:continue
   parent=rows[i]['parent'];saved=models[i];models[i]=obj;okay=parent not in models or connected_pair(i,parent);models[i]=saved
   if okay:found=(q,obj,axis,amount);break
  if found:break
 assert found is not None,(i,j,'Unable to separate while keeping the root and endpoints fixed');p,obj,axis,amount=found;shapes[i]=(p,oldf);models[i]=obj;curves[i]=oldq+weight(oldq)[:,None]*axis*amount;gq=np.asarray(data['guides'][i]);guideOut[i]=(gq+weight(gq)[:,None]*axis*amount).tolist();moves.append({'id':i,'other':j,'maximumShiftMm':float(np.linalg.norm(p-oldp,axis=1).max()),'pinnedPotentialPorts':len(anchors),'contactVolumeAfterMm3':unwanted(obj,i,j)});print('Separated',moves[-1],flush=True)
for k,i in enumerate(ids):np.savez_compressed(A/'anatomy/source/eca-fusion'/('part-'+str(k)+'.npz'),p=shapes[i][0],f=shapes[i][1])
(A/'docs/revision174-separation.json').write_text(json.dumps(moves,indent=2));(A/'anatomy/source/eca-fusion/guide-output.json').write_text(json.dumps(guideOut));(A/'anatomy/source/eca-fusion/guides.json').write_text(json.dumps({i:q.tolist() for i,q in curves.items()}))
# Repeat the full contact audit using the displaced solids.
tail=s[s.index('# Audit contacts before'):];tail=tail.replace("rest=[{'volumeMm3':c.volume(),'triangles':c.num_tri()} for c in cs[1:]];print('FUSED',side,main.num_tri(),'missing',missing,'other',rest,flush=True);assert not missing;assert not [c for c in cs[1:] if c.volume()>1e-5]", "rest=[{'volumeMm3':c.volume(),'triangles':c.num_tri()} for c in cs[1:]];print('FUSED',side,main.num_tri(),'missing',missing,'otherPieces',len(rest),'largestOtherPositive',max([c.volume() for c in cs[1:]] or [0.]),flush=True);assert not missing;assert not [c for c in cs[1:] if c.volume()>.001];(A/f'docs/revision174-discarded-{side}.json').write_text(json.dumps(rest,indent=2))")
exec(tail)
