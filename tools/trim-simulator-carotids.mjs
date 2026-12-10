// Regenerate the common carotid trim or align the vertebrals to that plane.
// Run either step on its immediate pre-trim mesh baseline.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {MeshoptDecoder, MeshoptEncoder} from 'meshoptimizer';
import {decodeGlb, encodeGlb} from './posterior-sim-glb.mjs';

const isVertebral = process.argv.includes('--vertebrals');
const base = 'public/anatomy';
const sha256 = b => createHash('sha256').update(b).digest('hex');
const indexFile = base + '/simulator-anatomy/index.json';
const d = JSON.parse(fs.readFileSync(indexFile, 'utf8'));
const z = isVertebral ? d.carotidTrim?.planeZMm : -55;
assert(Number.isFinite(z), 'A published carotid plane is required');
const key = isVertebral ? 'vertebralTrim' : 'carotidTrim';
assert(!d[key], 'Use the Atlas commit immediately before this cut');
const sides = ['right','left'];
const vertebralId = (side, segment) => `artery.posterior.vertebral_${side}.segment.${segment}`;
const ids = new Set(sides.map(side => isVertebral ? vertebralId(side,'v2') : 'artery.anterior.common_carotid_'+side));
const hide = new Set(isVertebral ? sides.map(side=>vertebralId(side,'v1')) : []);
const edited = new Set([...ids,...hide]);
const structures = new Map(d.structures.map(x=>[x.id,x]));
const bindings = new Map(d.bindings.map(x=>[x.id,x]));
for (const id of edited) assert(structures.has(id),'Missing source structure: '+id);
const sources = d.packs.filter(p=>p.ids.some(id=>edited.has(id)));
assert.equal(sources.length,isVertebral?2:1);
for (const source of sources) {
  assert.equal(source.stage,0);
  assert.equal(sha256(fs.readFileSync(base+'/'+source.file)),source.sha256);
}
await Promise.all([MeshoptDecoder.ready,MeshoptEncoder.ready]);
const temp = fs.mkdtempSync(path.join(os.tmpdir(),'atlas-arterial-trim-'));
const pathAt = name=>path.join(temp,name);
try {
  const rows = [...ids].map((id,i)=>{
    const s = structures.get(id);
    const [p,f,n] = decodeGlb(base+'/'+s.file,s.node,true);
    const bin = 'vessel-'+i;
    for (const [key,value] of [['pos',p],['idx',f],['nrm',n]]) fs.writeFileSync(pathAt(bin+'.'+key),value);
    return {...s,bin};
  });
  for (const id of hide) {
    const s = structures.get(id);
    const [pb] = decodeGlb(base+'/'+s.file,s.node);
    const p = new Float32Array(pb.buffer,pb.byteOffset,pb.length/4);
    for(let i=2;i<p.length;i+=3)assert(p[i]<z,id+' has geometry above the planned cut');
  }
  fs.writeFileSync(pathAt('rows.json'),JSON.stringify(rows));
  // Keep an unchanged copy of the compressed payloads for other active nodes.
  const residual = [];
  for (const src of sources) {
    let group = [], size = 0;
    for (const id of src.ids.filter(id=>!edited.has(id))) {
      const count = bindings.get(id).triangles;
      if (size+count>95000 && group.length) { residual.push({src,group});group=[];size=0; }
      group.push(id);size+=count;
    }
    if (group.length) residual.push({src,group});
  }
  fs.writeFileSync(pathAt('residual.json'),JSON.stringify(residual.map(({src,group})=>({
    source:base+'/'+src.file,nodes:group.map(id=>structures.get(id).node),
  }))));
  const run = spawnSync('python3',['tools/trim-simulator-carotid-mesh.py',temp,String(z)],{stdio:'inherit'});
  assert.equal(run.status,0,run.error?.message);
  const trimmed = JSON.parse(fs.readFileSync(pathAt('trimmed.json'),'utf8'));
  const out = [];
  function writeFile(bytes, group) {
    const hash = sha256(bytes);
    const file = `simulator-anatomy/0-arteries-${hash.slice(0,20)}.glb`;
    fs.writeFileSync(base+'/'+file,bytes);
    for (const id of group) structures.get(id).file = file;
    out.push({file,stage:0,ids:group,sha256:hash,bytes:bytes.length});
    return file;
  }
  for (const row of trimmed) {
    writeFile(encodeGlb([row],temp,'Neurovascular Atlas shared inferior arterial trim'),[row.id]);
    bindings.get(row.id).triangles=row.triangles;
  }
  for (const [i,{src,group}] of residual.entries()) {
    const output = writeFile(fs.readFileSync(pathAt(`residual-${i}.glb`)),group);
    for (const id of group) {
      const oldMesh=decodeGlb(base+'/'+src.file,structures.get(id).node,true);
      const newMesh=decodeGlb(base+'/'+output,structures.get(id).node,true);
      assert(oldMesh.every((buffer,j)=>buffer.equals(newMesh[j])),id+' changed during lossless repack');
    }
  }
  d.packs = d.packs.flatMap(pack=>pack===sources[0]?out:sources.includes(pack)?[]:[pack]);
  d.structures = d.structures.filter(row=>!hide.has(row.id));
  d.bindings = d.bindings.filter(row=>!hide.has(row.id));
  d.namedSegments = d.bindings.filter(row=>row.id!=='sim.vessel.unresolved').length;
  d.importedTriangles = d.bindings.reduce((n,b)=>n+b.triangles,0);
  d[key] = {
    planeZMm:z, coordinateSystem:'Atlas RAS',
    ...(isVertebral ? {previousPacks:sources.map(src=>src.file),hiddenSegments:[...hide]} : {previousPack:sources[0].file}),
    affected:trimmed.map(({id,originalTriangles,triangles,capTriangles,capAreaMm2,removedHeightMm})=>({
      id,originalTriangles,triangles,capTriangles,capAreaMm2,removedHeightMm,
    })),
  };
  fs.writeFileSync(indexFile,JSON.stringify(d)+'\n');
  for(const source of sources)fs.unlinkSync(base+'/'+source.file);
  console.log(key+':',JSON.stringify(d[key]));
  console.log('Replacement stage-0 packets:',out.map(p=>p.bytes),'replacing',sources.reduce((n,p)=>n+p.bytes,0),'bytes');
} finally {fs.rmSync(temp,{recursive:true,force:true});}
