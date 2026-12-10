from pathlib import Path
import json,struct
A=Path(__file__).resolve().parents[1];B=A.parent/'inr-anatomy-atlas-v0.9.171'
def read(path):
 f=open(path,'rb');h=f.read(20);n=struct.unpack_from('<I',h,12)[0];j=json.loads(f.read(n));f.read(8);return f,j,28+n

def accessor(r,ai):
 f,j,base=r;a=j['accessors'][ai].copy();v=j['bufferViews'][a.pop('bufferView')];ext=v.get('extensions',{}).get('EXT_meshopt_compression')
 if ext:
  data=ext.copy();off=data.pop('byteOffset',0);data.pop('buffer',None);length=data['byteLength']
 else:off=v.get('byteOffset',0);length=v['byteLength'];data={}
 f.seek(base+off);return a,{k:v[k] for k in ['byteStride','byteLength','target'] if k in v},data,f.read(length)
report=[]
for name in ['brain-context.glb','craniofacial.glb','venous.glb','complete-anastomoses.glb']:
 old=read(B/'public/anatomy/models'/name);new=read(A/'public/anatomy/models'/name);od,nd=old[1],new[1];assert od['nodes']==nd['nodes'];assert od.get('materials')==nd.get('materials');count=0;tris=0
 for n in od['nodes']:
  if 'mesh' not in n:continue
  op=od['meshes'][n['mesh']]['primitives'];np_=nd['meshes'][n['mesh']]['primitives'];assert len(op)==len(np_)
  for x,y in zip(op,np_):
   assert set(x['attributes'])==set(y['attributes'])
   for key in x['attributes']:assert accessor(old,x['attributes'][key])==accessor(new,y['attributes'][key]),(name,n['name'],key)
   assert accessor(old,x['indices'])==accessor(new,y['indices']),(name,n['name']);tris+=od['accessors'][x['indices']]['count']//3
  count+=1
 report.append({'file':name,'meshes':count,'triangles':tris,'allLiveAccessorBytesAndFormatsIdentical':True})
oldflow=json.load(open(B/'public/anatomy/dsa-flow.json'));newflow=json.load(open(A/'public/anatomy/dsa-flow.json'));assert oldflow['entries']==newflow['entries'];oldsur=json.load(open(B/'public/anatomy/dsa-surfaces.json'));newsur=json.load(open(A/'public/anatomy/dsa-surfaces.json'));assert oldsur['entries']==newsur['entries'];assert (A/'public/anatomy/models/complete-circulation.glb').read_bytes()==(B/'public/anatomy/models/complete-circulation.glb').read_bytes();M=json.load(open(A/'anatomy/generated/complete_manifest.json'));oldM=json.load(open(B/'anatomy/generated/complete_manifest.json'));assert M['relationships']==oldM['relationships'];assert [(s['id'],s['parent'],s.get('children'),s.get('asset')) for s in M['structures']]==[(s['id'],s['parent'],s.get('children'),s.get('asset')) for s in oldM['structures']]
r={'assets':report,'arterialContainerByteIdentical':True,'flowCoursesByteEquivalent':len(newflow['entries']),'contrastSurfacesUnchanged':True,'branchesAndConnectionsUnchanged':True};(A/'docs/revision172-lossless-proof.json').write_text(json.dumps(r,indent=2));print(r)
