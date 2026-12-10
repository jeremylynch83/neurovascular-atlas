from pathlib import Path
import sys,json,subprocess,base64,numpy as np,vtk,trimesh
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray,vtk_to_numpy
A=Path(__file__).resolve().parents[1];sys.path.insert(0,str(A/'tools/foramina'));from geometry import Glb,normals
sys.path.insert(0,str(A/'tools'));from arterial_topology173 import audit

def poly(p,f):
 o=vtk.vtkPolyData();q=vtk.vtkPoints();q.SetData(numpy_to_vtk(np.asarray(p,np.float32),deep=True));o.SetPoints(q);c=vtk.vtkCellArray();c.SetCells(len(f),numpy_to_vtkIdTypeArray(np.c_[np.full(len(f),3),f].astype(np.int64).ravel(),deep=True));o.SetPolys(c);return o

def border(p,f):
 p,iv=np.unique(p.astype(np.float32),axis=0,return_inverse=True);f=iv[f];e=np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],axis=1);e,c=np.unique(e,axis=0,return_counts=True);return {tuple(sorted(tuple(x) for x in v)) for v in p[e[c==1]]},bool(np.any(c>2))

def simplify(p,f,tol,reduction=.6,closed=False,method='pro',samples=1000,error_scale=.03,locks=None):
 old=poly(p,f)
 if method=='meshopt':
  request={'p':base64.b64encode(np.asarray(p,'<f4').tobytes()).decode(),'f':base64.b64encode(np.asarray(f,'<u4').tobytes()).decode(),'tol':tol*.1,'reduction':reduction,'locks':[] if locks is None else list(map(int,locks))}
  answer=json.loads(subprocess.check_output(['node',str(A/'tools/meshopt176.mjs')],input=(json.dumps(request)+'\n').encode()));t=np.frombuffer(base64.b64decode(answer['f']),dtype='<u4').reshape(-1,3).copy();vi,iv=np.unique(t,return_inverse=True);q=p[vi];t=iv.reshape(-1,3);o=poly(q,t)
 elif method=='pro':
  d=vtk.vtkDecimatePro();d.PreserveTopologyOn();d.SplittingOff();d.BoundaryVertexDeletionOff();d.AccumulateErrorOn();d.SetErrorIsAbsolute(1);d.SetAbsoluteError(tol*tol*error_scale)
 else:d=vtk.vtkQuadricDecimation();d.VolumePreservationOn()
 if method!='meshopt':
  d.SetInputData(old);d.SetTargetReduction(reduction);d.Update();o=d.GetOutput();q=vtk_to_numpy(o.GetPoints().GetData()).copy();t=vtk_to_numpy(o.GetPolys().GetData()).reshape(-1,4)[:,1:].copy()
 rec={'old':len(f),'new':len(t),'method':method,'toleranceMm':tol}
 def fallback(reason):return p,f,{**rec,'new':len(f),'fallback':reason}
 ob,bad=border(p,f);nb,nbad=border(q,t)
 if nbad or (closed and not ob and nb):
  try:
   from arterial_topology173 import repair
   q,t,rr=repair(q,t,176);nb,nbad=border(q,t);rec['contactRepairMaxShiftMm']=rr['maximumVertexDisplacementMm']
  except (AssertionError,RuntimeError):pass
 if ob!=nb or nbad:return fallback('boundary or manifold edges')
 tm=trimesh.Trimesh(q,t,process=True);om=trimesh.Trimesh(p,f,process=True)
 if tm.euler_number!=om.euler_number or not tm.is_winding_consistent:return fallback('topology or winding')
 if closed and not(tm.is_watertight and tm.is_volume):return fallback('closed volume')
 if len(t)>=len(f):return fallback('no safe reduction')
 err=[]
 for pp,ff,target in [(p,f,o),(q,t,old)]:
  dist=vtk.vtkImplicitPolyDataDistance();dist.SetInput(target);pts=np.r_[pp[::max(1,len(pp)//samples)],pp[ff[::max(1,len(ff)//samples)]].mean(1)];err.extend(abs(dist.EvaluateFunction(v)) for v in pts)
 rec['sampledBidirectionalMaxErrorMm']=float(max(err));rec['sampledPoints']=len(err)
 if max(err)>tol:return fallback('measured error')
 if closed:
  rec['relativeVolumeChange']=abs(tm.volume-om.volume)/max(abs(om.volume),1e-15)
  if rec['relativeVolumeChange']>.01:return fallback('volume change over 1%')
 return q.astype(np.float32),t.astype(np.uint32),rec

def proxy(p,f,e):
 fl=set(e['flips']);rm=set(e['removed']);sf=np.asarray([v[[0,2,1]] if e['reverse']!=(j in fl) else v for j,v in enumerate(f) if j not in rm],np.uint32).reshape(-1,3);sp=np.r_[p,np.asarray(e['extra']).reshape(-1,3)];sf=np.r_[sf,np.asarray(e['caps'],np.uint32).reshape(-1,3)];sp,iv=np.unique(sp.astype(np.float32),axis=0,return_inverse=True);return sp,iv[sf].astype(np.uint32)
