// Regenerate the published Atlas trim from its immediate pre-trim baseline.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {MeshoptDecoder, MeshoptEncoder} from 'meshoptimizer';
import {decodeGlb, encodeGlb} from './posterior-sim-glb.mjs';

const z = -55, base = 'public/anatomy';
const sha256 = b => createHash('sha256').update(b).digest('hex');
const indexFile = base + '/simulator-anatomy/index.json';
const d = JSON.parse(fs.readFileSync(indexFile, 'utf8'));
assert(!d.carotidTrim, 'Use the Atlas commit immediately before the carotid trim');
const ids = new Set(['artery.anterior.common_carotid_right','artery.anterior.common_carotid_left']);
const structures = new Map(d.structures.map(x=>[x.id,x]));
const bindings = new Map(d.bindings.map(x=>[x.id,x]));
const packs = d.packs.filter(p=>p.ids.some(id=>ids.has(id)));
assert.equal(packs.length,1);
assert.equal(packs[0].stage,0);
const source = packs[0];
assert(source.ids.length>2);
assert.equal(sha256(fs.readFileSync(base+'/'+source.file)),source.sha256);
await Promise.all([MeshoptDecoder.ready,MeshoptEncoder.ready]);
const temp = fs.mkdtempSync(path.join(os.tmpdir(),'atlas-cca-trim-'));
const pathAt = name=>path.join(temp,name);
try {
  const rows = [...ids].map((id,i)=>{
    const s = structures.get(id);
    assert(s);
    const [p,f,n] = decodeGlb(base+'/'+s.file,s.node,true);
    const bin = 'cca-'+i;
    for (const [key,value] of [['pos',p],['idx',f],['nrm',n]]) fs.writeFileSync(pathAt(bin+'.'+key),value);
    return {...s,bin};
  });
  fs.writeFileSync(pathAt('rows.json'),JSON.stringify(rows));
  // Limit the replacement starter packs to active names and split their
  // delivery in the original order. Compressed payloads are copied losslessly.
  const groups = [];
  let group = [], size = 0;
  for (const id of source.ids.filter(id=>!ids.has(id))) {
    const count = bindings.get(id).triangles;
    if (size+count>95000 && group.length) { groups.push(group);group=[];size=0; }
    group.push(id);size+=count;
  }
  if (group.length) groups.push(group);
  fs.writeFileSync(pathAt('residual.json'),JSON.stringify(groups.map(group=>({
    source:base+'/'+source.file,nodes:group.map(id=>structures.get(id).node),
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
  // The trimmed common carotids retain their own IDs and have loading priority.
  for (const row of trimmed) {
    writeFile(encodeGlb([row],temp,'Neurovascular Atlas common carotid trim'),[row.id]);
    bindings.get(row.id).triangles=row.triangles;
  }
  for (const [i,group] of groups.entries()) {
    const output = writeFile(fs.readFileSync(pathAt(`residual-${i}.glb`)),group);
    for (const id of group) {
      const oldMesh=decodeGlb(base+'/'+source.file,structures.get(id).node,true);
      const newMesh=decodeGlb(base+'/'+output,structures.get(id).node,true);
      assert(oldMesh.every((buffer,j)=>buffer.equals(newMesh[j])),id+' changed during lossless repack');
    }
  }
  d.packs = d.packs.flatMap(pack=>pack===source?out:[pack]);
  d.importedTriangles = d.bindings.reduce((n,b)=>n+b.triangles,0);
  d.carotidTrim = {
    planeZMm:z, coordinateSystem:'Atlas RAS', previousPack:source.file,
    affected:trimmed.map(({id,originalTriangles,triangles,capTriangles,capAreaMm2,removedHeightMm})=>({
      id,originalTriangles,triangles,capTriangles,capAreaMm2,removedHeightMm,
    })),
  };
  fs.writeFileSync(indexFile,JSON.stringify(d)+'\n');
  fs.unlinkSync(base+'/'+source.file);
  console.log('Carotid trim:',JSON.stringify(d.carotidTrim));
  console.log('Replacement stage-0 packets:',out.map(p=>p.bytes),'replacing',source.bytes,'bytes');
} finally {fs.rmSync(temp,{recursive:true,force:true});}
