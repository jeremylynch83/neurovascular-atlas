import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def audit(p,f):
 p,iv=np.unique(p.astype(np.float32),axis=0,return_inverse=True);f=iv[f];nf=len(f);deg=int(((f[:,0]==f[:,1])|(f[:,1]==f[:,2])|(f[:,2]==f[:,0])).sum());corn=np.arange(nf*3).reshape(-1,3);edges=np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]];cc=np.r_[corn[:,[0,1]],corn[:,[1,2]],corn[:,[2,0]]];swap=edges[:,0]>edges[:,1];edges[swap]=edges[swap,::-1];cc[swap]=cc[swap,::-1];order=np.lexsort((edges[:,1],edges[:,0]));edges=edges[order];cc=cc[order];starts=np.r_[0,np.where((edges[1:]!=edges[:-1]).any(1))[0]+1];counts=np.diff(np.r_[starts,len(edges)]);boundary=int((counts==1).sum());nonman=int((counts>2).sum());badvertices=None
 if nonman==0 and deg==0:
  pair=starts[counts==2];aa=cc[pair].ravel();bb=cc[pair+1].ravel();graph=coo_matrix((np.ones(len(aa),np.uint8),(aa,bb)),shape=(nf*3,nf*3)).tocsr();_,labels=connected_components(graph,directed=False);lo=np.full(len(p),len(labels),np.int64);hi=np.full(len(p),-1,np.int64);np.minimum.at(lo,f.ravel(),labels);np.maximum.at(hi,f.ravel(),labels);badvertices=int(((hi>=0)&(lo!=hi)).sum())
 return {'triangles':nf,'vertices':len(p),'boundaryEdges':boundary,'nonManifoldEdges':nonman,'disconnectedVertexFans':badvertices,'degenerateIndexTriangles':deg}

def repair(p,f,seed):
 p=np.asarray(p,np.float32);f=np.asarray(f,np.uint32);before=audit(p,f);nf=len(f);corn=np.arange(nf*3).reshape(-1,3);edges=np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]];cc=np.r_[corn[:,[0,1]],corn[:,[1,2]],corn[:,[2,0]]];swap=edges[:,0]>edges[:,1];edges[swap]=edges[swap,::-1];cc[swap]=cc[swap,::-1];order=np.lexsort((edges[:,1],edges[:,0]));edges=edges[order];cc=cc[order];starts=np.r_[0,np.where((edges[1:]!=edges[:-1]).any(1))[0]+1];counts=np.diff(np.r_[starts,len(edges)]);assert not (counts>2).any(),'Repair requires indexed two-manifold edges';indexedBoundary=int((counts==1).sum());pairs=starts[counts==2];left=list(pairs);right=list(pairs+1);used=np.zeros(len(edges),bool);used[pairs]=True;used[pairs+1]=True
 # Sew genuine coincident boundary edges, while preserving the original
 # indexed edge pairs at accidental surface contacts.
 _,gm=np.unique(p,axis=0,return_inverse=True);ge=gm[edges];gc=cc.copy();sw=ge[:,0]>ge[:,1];ge[sw]=ge[sw,::-1];gc[sw]=gc[sw,::-1];remain=np.where(~used)[0];go=remain[np.lexsort((ge[remain,1],ge[remain,0]))];gg=ge[go];gs=np.r_[0,np.where((gg[1:]!=gg[:-1]).any(1))[0]+1,len(go)] if len(go) else [0]
 faceN=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]);faceN/=np.maximum(1e-20,np.linalg.norm(faceN,axis=1))[:,None]
 for a,b in zip(gs[:-1],gs[1:]):
  group=list(go[a:b])
  while len(group)>=2:
   x=group.pop(0);y=max(group,key=lambda v:float(faceN[gc[x,0]//3]@faceN[gc[v,0]//3]));group.remove(y);left.append(x);right.append(y)
 aa=gc[np.asarray(left)].ravel();bb=gc[np.asarray(right)].ravel();indexedBoundary=len(edges)-2*len(left);
 graph=coo_matrix((np.ones(len(aa),np.uint8),(aa,bb)),shape=(nf*3,nf*3)).tocsr();_,labels=connected_components(graph,directed=False);_,first,remap=np.unique(labels,return_index=True,return_inverse=True);origin=f.ravel()[first];q=p[origin].copy();t=remap.reshape(-1,3).astype(np.uint32)
 _,coord,ct=np.unique(q,axis=0,return_inverse=True,return_counts=True);duplicate=np.where(ct[coord]>1)[0];keep=set(np.unique(coord[duplicate],return_index=True)[1]) if len(duplicate) else set();moving=np.array([v for j,v in enumerate(duplicate) if j not in keep],int)
 cent=q[t].mean(1);vec=np.zeros(q.shape,float);n=np.zeros(len(q),int)
 for j in range(3):np.add.at(vec,t[:,j],cent);np.add.at(n,t[:,j],1)
 vec=vec/np.maximum(1,n)[:,None]-q;vec/=np.maximum(1e-20,np.linalg.norm(vec,axis=1))[:,None];rng=np.random.default_rng(seed);jitter=rng.normal(size=(len(moving),3));jitter/=np.maximum(1e-20,np.linalg.norm(jitter,axis=1))[:,None];base=q.copy()
 for eps in [.00003,.00006,.0001]:
  q=base.copy();q[moving]+=eps*(vec[moving]+.35*jitter);after=audit(q,t)
  if after['nonManifoldEdges']==0 and after['disconnectedVertexFans']==0 and after['degenerateIndexTriangles']==0:break
 else:raise RuntimeError('Cannot resolve contact vertices within 0.0002 mm')
 assert len(t)==len(f);assert after['boundaryEdges']==indexedBoundary,(indexedBoundary,after);shift=float(np.linalg.norm(q-base,axis=1).max());assert shift<.0002
 return q,t,{'before':before,'after':after,'maximumVertexDisplacementMm':shift,'expectedBoundaryEdgesAfterRepair':indexedBoundary,'netVertexCountChange':len(q)-len(np.unique(f)),'separatedCoincidentVertices':len(moving)}

