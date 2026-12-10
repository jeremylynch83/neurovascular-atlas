from pathlib import Path
import sys,json,numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
A=Path(__file__).resolve().parents[1];sys.path.insert(0,str(A/'tools/foramina'));from geometry import Glb
M=json.load(open(A/'anatomy/generated/complete_manifest.json'));ids={r['id'] for r in json.load(open(A/'docs/revision171-optimisation.json'))['parts']};allrows=[];out=[];ofs=[];offset=0

def audit(p,f):
 p,iv=np.unique(p.astype(np.float32),axis=0,return_inverse=True);f=iv[f];nf=len(f);deg=int(((f[:,0]==f[:,1])|(f[:,1]==f[:,2])|(f[:,2]==f[:,0])).sum());corn=np.arange(nf*3).reshape(-1,3);edges=np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]];cc=np.r_[corn[:,[0,1]],corn[:,[1,2]],corn[:,[2,0]]];swap=edges[:,0]>edges[:,1];edges[swap]=edges[swap,::-1];cc[swap]=cc[swap,::-1];order=np.lexsort((edges[:,1],edges[:,0]));edges=edges[order];cc=cc[order];starts=np.r_[0,np.where((edges[1:]!=edges[:-1]).any(1))[0]+1];counts=np.diff(np.r_[starts,len(edges)]);boundary=int((counts==1).sum());nonman=int((counts>2).sum());badvertices=None
 if nonman==0 and deg==0:
  pair=starts[counts==2];aa=cc[pair].ravel();bb=cc[pair+1].ravel();graph=coo_matrix((np.ones(len(aa),np.uint8),(aa,bb)),shape=(nf*3,nf*3)).tocsr();_,labels=connected_components(graph,directed=False);lo=np.full(len(p),len(labels),np.int64);hi=np.full(len(p),-1,np.int64);np.minimum.at(lo,f.ravel(),labels);np.maximum.at(hi,f.ravel(),labels);badvertices=int(((hi>=0)&(lo!=hi)).sum())
 return {'triangles':nf,'vertices':len(p),'boundaryEdges':boundary,'nonManifoldEdges':nonman,'disconnectedVertexFans':badvertices,'degenerateIndexTriangles':deg}
for file in sorted({s['asset']['file'] for s in M['structures'] if s.get('asset') and s.get('system')=='artery'}):
 g=Glb(A/'public/anatomy'/file);rr=[s for s in M['structures'] if s.get('asset',{}).get('file')==file]
 for k,s in enumerate(rr):
  p,f,_=g.mesh(s['asset']['node']);r={'id':s['id'],'file':file,**audit(p,f)};allrows.append(r)
  if s['id'] in ids:out.append(p);ofs.append(f+offset);offset+=len(p)
  if r['nonManifoldEdges'] or r['disconnectedVertexFans'] or r['degenerateIndexTriangles']:print('FLAG',r,flush=True)
  if k%100==0:print('CHECKED',file,k,flush=True)
 del g
print('CHECKING COMBINED',flush=True);combined=audit(np.concatenate(out),np.concatenate(ofs));bad=[r for r in allrows if r['id'] not in ids and (r['nonManifoldEdges'] or r['disconnectedVertexFans'] or r['degenerateIndexTriangles'])];assert not bad,bad;assert combined['boundaryEdges']==0 and combined['nonManifoldEdges']==0 and combined['disconnectedVertexFans']==0 and combined['degenerateIndexTriangles']==0;report={'arterialPartsAudited':len(allrows),'combinedICA_ACA_MCA_Posterior':combined,'remainingStandaloneArterialFaults':bad,'individualRawParts':allrows};(A/'docs/revision173-arterial-topology.json').write_text(json.dumps(report,indent=2));print('COMBINED',combined,'other arterial faults',len(bad),flush=True)
