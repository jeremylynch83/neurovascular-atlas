from pathlib import Path
import struct,json,hashlib
A=Path(__file__).resolve().parents[1];B=A.parent/'inr-anatomy-atlas-v0.9.171';changes={};records=[]
for name in ['brain-context.glb','craniofacial.glb','venous.glb','complete-anastomoses.glb']:
 path=A/'public/anatomy/models'/name;old=(B/'public/anatomy/models'/name).read_bytes();oldh=hashlib.sha256(old).hexdigest()
 b=old;jlen=struct.unpack_from('<I',b,12)[0];doc=json.loads(b[20:20+jlen]);binary=b[28+jlen:];assert not doc.get('animations') and not doc.get('skins');live=set()
 for mesh in doc['meshes']:
  for pr in mesh['primitives']:live.update(pr['attributes'].values());live.add(pr['indices'])
 amap={old:k for k,old in enumerate(sorted(live))};acc=[doc['accessors'][j] for j in sorted(live)];views=sorted({a['bufferView'] for a in acc});vmap={old:k for k,old in enumerate(views)};newbin=bytearray();newviews=[];logical=0
 for vi in views:
  v=doc['bufferViews'][vi].copy();v['extensions']=json.loads(json.dumps(v.get('extensions',{})));e=v.get('extensions',{}).get('EXT_meshopt_compression');newbin.extend(b'\0'*((-len(newbin))%4));off=len(newbin)
  if e:
   newbin.extend(binary[e['byteOffset']:e['byteOffset']+e['byteLength']]);e.update(buffer=0,byteOffset=off);logical=(logical+3)//4*4;v.update(buffer=1,byteOffset=logical);logical+=v['byteLength']
  else:
   assert v['buffer']==0;newbin.extend(binary[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]);v.update(buffer=0,byteOffset=off)
  newviews.append(v)
 for a in acc:assert 'sparse' not in a;a['bufferView']=vmap[a['bufferView']]
 for mesh in doc['meshes']:
  for pr in mesh['primitives']:pr['indices']=amap[pr['indices']];pr['attributes']={k:amap[v] for k,v in pr['attributes'].items()}
 doc['accessors']=acc;doc['bufferViews']=newviews;newbin.extend(b'\0'*((-len(newbin))%4));doc['buffers']=[{'byteLength':len(newbin)},{'byteLength':logical,'extensions':{'EXT_meshopt_compression':{'fallback':True}}}];jj=json.dumps(doc,separators=(',',':')).encode();jj+=b' '*((-len(jj))%4);path.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(jj)+len(newbin))+struct.pack('<II',len(jj),0x4e4f534a)+jj+struct.pack('<II',len(newbin),0x004e4942)+newbin);del b,binary,doc,newbin
 new=path.read_bytes();newh=hashlib.sha256(new).hexdigest();changes[oldh]=newh;records.append({'file':name,'beforeBytes':len(old),'afterBytes':len(new),'oldSha256':oldh,'newSha256':newh});print(records[-1],flush=True)
def replace(x):
 if isinstance(x,str):return changes.get(x,x)
 if isinstance(x,list):return [replace(v) for v in x]
 if isinstance(x,dict):return {k:replace(v) for k,v in x.items()}
 return x
M=replace(json.load(open(B/'anatomy/generated/complete_manifest.json')));M['release']='0.9.172'
for rec in records:
 f='models/'+rec['file'];M.setdefault('assetRevisions',{})[f]=rec['newSha256'][:20];M.setdefault('assetByteSizes',{})[f]=rec['afterBytes']
(A/'anatomy/generated/complete_manifest.json').write_text(json.dumps(M,indent=2))
v=replace(json.load(open(B/'public/anatomy/vessel-courses.json')));v['release']='0.9.172';v['courses']=[s['vesselCourse'] for s in M['structures'] if s.get('vesselCourse')];v['brainRegistration']=M['brainRegistration'];(A/'public/anatomy/vessel-courses.json').write_text(json.dumps(v))
# Rebind container checksums only. Geometry-bound guides and flow entries
# remain identical; a separate byte-level proof checks every live accessor.
for f in ['dsa-surfaces.json','dsa-flow.json']:
 data=replace(json.load(open(B/'public/anatomy'/f)))
 for rec in records:
  key='models/'+rec['file']
  if key in data.get('assetRevisions',{}):data['assetRevisions'][key]=rec['newSha256'][:20]
 (A/'public/anatomy'/f).write_text(json.dumps(data))
(A/'docs/revision172-compaction.json').write_text(json.dumps(records,indent=2))
