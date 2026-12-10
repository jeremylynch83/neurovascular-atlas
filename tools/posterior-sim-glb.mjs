import fs from 'node:fs';
import {createHash} from 'node:crypto';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {MeshoptDecoder as decoder, MeshoptEncoder as encoder} from 'meshoptimizer';

const sha = b => createHash('sha256').update(b).digest('hex');
const padded = (b, byte = 0) => Buffer.concat([b, Buffer.alloc((4 - b.length % 4) % 4, byte)]);
const read = p => JSON.parse(fs.readFileSync(p, 'utf8'));
const base = 'public/anatomy';
const [mode, dir] = process.argv.slice(2);
export function decodeGlb(file, name, withNormals = false) {
  const src = fs.readFileSync(file);
  const end = 20 + src.readUInt32LE(12);
  const j = JSON.parse(src.subarray(20, end));
  const node = j.nodes.find(n => n.name === name);
  if (!node || node.matrix || node.translation || node.rotation || node.scale) throw Error('Unexpected node: ' + name);
  const [mesh, ...other] = j.meshes[node.mesh].primitives;
  if (other.length) throw Error('Unexpected primitive count: ' + name);
  function decode(i) {
    const a = j.accessors[i], v = j.bufferViews[a.bufferView], x = v.extensions?.EXT_meshopt_compression;
    if (a.byteOffset || a.sparse || !x || x.buffer !== 0) throw Error('Unexpected accessor: ' + name);
    const raw = Buffer.alloc(v.byteLength);
    const start = end + 8 + (x.byteOffset ?? 0);
    decoder.decodeGltfBuffer(raw, x.count, x.byteStride, src.subarray(start, start + x.byteLength), x.mode, x.filter);
    return [raw, a];
  }
  const [p, pa] = decode(mesh.attributes.POSITION), [f, fa] = decode(mesh.indices);
  if (pa.componentType !== 5126 || fa.componentType !== 5125) throw Error('Unexpected accessor types: ' + name);
  if (!withNormals) return [p, f];
  const [n, na] = decode(mesh.attributes.NORMAL);
  if (na.componentType === 5126 && n.length === p.length) return [p, f, n];
  if (na.componentType === 5122 && na.normalized && na.count * 8 === n.length) {
    const packed = Buffer.alloc(na.count * 12);
    for (let i=0; i<na.count; i++) for (let j=0; j<3; j++)
      packed.writeFloatLE(Math.max(n.readInt16LE(i*8+j*2)/32767,-1),i*12+j*4);
    return [p, f, packed];
  }
  throw Error('Unexpected normal accessor: ' + name);
}
export function encodeGlb(rows, directory = dir, generator = 'Neurovascular Atlas posterior transfer') {
  const chunks = [], bufferViews = [], accessors = [], nodes = [], meshes = [];
  let bytes = 0, fallback = 0;
  function acc(b, count, width, mode, type, componentType, bounds) {
    const enc = Buffer.from(encoder.encodeGltfBuffer(b, count, width, mode));
    const ext = {buffer: 0, byteOffset: bytes, byteLength: enc.length, byteStride: width, count, mode};
    bufferViews.push({buffer:1, byteOffset:fallback, byteLength:b.length,
      ...(mode === 'ATTRIBUTES' ? {byteStride:width} : {}),
      extensions:{EXT_meshopt_compression:ext}});
    fallback += b.length;
    const out = padded(enc); chunks.push(out); bytes += out.length;
    return accessors.push({bufferView:bufferViews.length - 1, componentType, count, type, ...bounds}) - 1;
  }
  for (const row of rows) {
    const file = path.join(directory, row.bin);
    const p = fs.readFileSync(file + '.pos'), n = fs.readFileSync(file + '.nrm'), f = fs.readFileSync(file + '.idx');
    const pos = acc(p, p.length / 12, 12, 'ATTRIBUTES', 'VEC3', 5126, {min:row.min,max:row.max});
    const norm = acc(n, n.length / 12, 12, 'ATTRIBUTES', 'VEC3', 5126);
    const ix = acc(f, f.length / 4, 4, 'TRIANGLES', 'SCALAR', 5125);
    nodes.push({name:row.node, mesh:meshes.length});
    meshes.push({primitives:[{attributes:{POSITION:pos,NORMAL:norm},indices:ix}]});
  }
  const ext = 'EXT_meshopt_compression';
  const doc = {asset:{version:'2.0',generator},scene:0,
    scenes:[{nodes:nodes.map((_,i)=>i)}], nodes,meshes,bufferViews,accessors,
    extensionsUsed:[ext],extensionsRequired:[ext],
    buffers:[{byteLength:bytes},{byteLength:fallback,extensions:{[ext]:{fallback:true}}}]};
  const json = padded(Buffer.from(JSON.stringify(doc)), 32);
  const header = Buffer.alloc(20), body = Buffer.alloc(8);
  header.write('glTF'); header.writeUInt32LE(2,4); header.writeUInt32LE(28+json.length+bytes,8);
  header.writeUInt32LE(json.length,12); header.write('JSON',16);
  body.writeUInt32LE(bytes,0); body.write('BIN\0',4);
  return Buffer.concat([header,json,body,...chunks]);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
if (mode === 'decode') {
  await decoder.ready;
  const index = read(base + '/simulator-anatomy/index.json');
  const unread = index.structures.find(s => s.id === 'sim.vessel.unresolved');
  const [p,f] = decodeGlb(base + '/' + unread.file, unread.node);
  fs.writeFileSync(path.join(dir,'unresolved.pos'),p);
  fs.writeFileSync(path.join(dir,'unresolved.idx'),f);
} else if (mode === 'pack') {
  await encoder.ready;
  const rows = read(path.join(dir,'meshes.json'));
  const indexFile = base + '/simulator-anatomy/index.json';
  const index = read(indexFile);
  const upgrade = read(path.join(dir,'audit.json'));
  const replace = new Set(rows.map(r => r.id));
  if (index.posteriorUpgrade) throw Error('Start from the untouched base simulator index');
  const nextPacks = index.packs.map(p => ({...p, ids:p.ids.filter(id => !replace.has(id))})).filter(p=>p.ids.length);
  const structures = index.structures.filter(s=>!replace.has(s.id));
  const bindings = index.bindings.filter(s=>!replace.has(s.id));
  let label = Math.max(...index.bindings.map(r=>r.label)) + 1;
  for (const stage of [0,1,2,4]) {
    const batches = [];
    let batch = [], size = 0;
    for (const row of rows.filter(r=>r.stage===stage)) {
      if (batch.length && size + row.triangles > 78000) { batches.push(batch);batch=[];size=0; }
      batch.push(row);size += row.triangles;
    }
    if (batch.length) batches.push(batch);
    for (const group of batches) {
      const data = encodeGlb(group), hash = sha(data);
      const file = `simulator-anatomy/${stage}-arteries-${hash.slice(0,20)}.glb`;
      fs.writeFileSync(base + '/' + file,data);
      nextPacks.push({file,stage,ids:group.map(r=>r.id),sha256:hash,bytes:data.length});
      for (const {id,name,node,triangles} of group) {
        const old = index.bindings.find(r=>r.id===id);
        structures.push({id,name,node,file}); bindings.push({id,name,triangles,label:old?.label ?? label++});
      }
    }
  }
  const nextFiles = new Set(nextPacks.map(p=>p.file));
  for (const pack of index.packs) if (!nextFiles.has(pack.file)) fs.unlinkSync(base+'/'+pack.file);
  index.structures = structures; index.bindings = bindings;
  index.packs = nextPacks.sort((a,b)=>a.stage-b.stage);
  index.posteriorUpgrade = upgrade;
  index.importedTriangles = bindings.reduce((n,b)=>n+b.triangles,0);
  index.unresolvedTriangles = bindings.find(b=>b.id==='sim.vessel.unresolved')?.triangles ?? 0;
  index.namedSegments = bindings.filter(b=>b.id!=='sim.vessel.unresolved').length;
  delete index.verbatimSourceTriangles;
  fs.writeFileSync(indexFile,JSON.stringify(index)+'\n');
} else throw Error('Usage: posterior-sim-glb.mjs decode|pack WORK_DIRECTORY');
}
