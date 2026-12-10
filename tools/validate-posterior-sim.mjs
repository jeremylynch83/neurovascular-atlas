import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {createServer} from 'vite';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import {Raycaster, Vector3} from 'three';

const load = name=>JSON.parse(fs.readFileSync('public/anatomy/'+name,'utf8'));
const hash = bytes=>createHash('sha256').update(bytes).digest('hex');
const reference = load('manifest.json');
const index = load('simulator-anatomy/index.json');
const hidden = new Set(index.vertebralTrim?.hiddenSegments ?? []);
const changed = new Set(index.posteriorUpgrade.includedAtlasIds.filter(id=>!hidden.has(id)));
const critical = Object.keys(index.posteriorUpgrade.mainVesselCoverage).filter(id=>!hidden.has(id));
assert.equal(critical.length,27-hidden.size);
assert.deepEqual(index.importedTriangles,index.bindings.reduce((n,b)=>n+b.triangles,0));
assert.equal(index.structures.length,index.bindings.length);
assert.equal(index.structures.length,new Set(index.structures.map(r=>r.id)).size);
assert(!index.structures.some(r=>r.id.includes('.preview.') || r.name==='Unnamed branch'));
const indexById = new Map(index.structures.map(r=>[r.id,r]));
const bindings = new Map(index.bindings.map(r=>[r.id,r]));
const loadedNodes = new Map();
const ray = new Raycaster();
const record = new Set();
const seamVertices = new Map();
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
for (const pack of index.packs) {
  if (!pack.ids.some(id=>changed.has(id) || id==='sim.vessel.unresolved')) continue;
  const raw = fs.readFileSync('public/anatomy/'+pack.file);
  assert.equal(hash(raw),pack.sha256);
  assert.equal(raw.length,pack.bytes);
  const gltf = await loader.parseAsync(raw.buffer.slice(raw.byteOffset,raw.byteOffset+raw.byteLength),'');
  gltf.scene.updateMatrixWorld(true);
  gltf.scene.traverse(mesh=>{
    if (!mesh.isMesh) return;
    const node = gltf.parser.json.nodes[gltf.parser.associations.get(mesh)?.nodes];
    loadedNodes.set(node.name,mesh);
  });
  for (const id of pack.ids) {
    const row=indexById.get(id), mesh=loadedNodes.get(row.node);
    assert.equal(row.file,pack.file);
    assert(mesh,id+' missing from its pack');
    const {index: faces,attributes}=mesh.geometry;
    assert.equal(faces.count/3,bindings.get(id).triangles);
    assert(faces.count>0 && attributes.position.count>0);
    assert(attributes.position.array.every(Number.isFinite));
    assert(attributes.normal.array.every(Number.isFinite));
    if (critical.includes(id)) {
      const p = attributes.position;
      let hit = false;
      for (let i=0;i<Math.min(faces.count/3,80)&&!hit;i++) {
        const triangle = [0,1,2].map(j=>new Vector3().fromBufferAttribute(p,faces.getX(i*3+j)));
        const direction = triangle[1].clone().sub(triangle[0]).cross(triangle[2].clone().sub(triangle[0]));
        if (direction.lengthSq()<1e-10) continue;
        direction.normalize();
        const origin = triangle[0].clone().add(triangle[1]).add(triangle[2]).divideScalar(3).addScaledVector(direction,.05);
        ray.set(origin,direction.negate()); ray.far=.06;
        hit = ray.intersectObject(mesh,false).some(r=>r.object===mesh);
      }
      assert(hit,id+' cannot be ray-picked');
      assert(index.posteriorUpgrade.mainVesselCoverage[id].largestConnectedFaceFraction>=.90,id+' disconnected');
      const key = (x,y,z) => `${x},${y},${z}`;
      seamVertices.set(id,new Set(Array.from({length:p.count},(_,i)=>key(p.getX(i),p.getY(i),p.getZ(i)))));
      record.add(id);
    }
  }
  loadedNodes.clear();
}
assert.deepEqual(record,new Set(critical));
for (const side of ['left','right']) for (const [group, letter, end] of [['vertebral','v',4],['pica','p',5]]) {
  for (let i=1;i<end;i++) {
    const name = j => `artery.posterior.${group}_${side}.segment.${letter}${j}`;
    if (hidden.has(name(i))) continue;
    const a=seamVertices.get(name(i)), b=seamVertices.get(name(i+1));
    assert([...a].filter(point=>b.has(point)).length>=3,`Missing continuous seam: ${name(i)}`);
  }
}

const server = await createServer({server:{middlewareMode:true},appType:'custom'});
const realFetch=globalThis.fetch;
try {
  const {loadSimulatorAnatomy}=await server.ssrLoadModule('/src/simulatorAnatomy.ts');
  const {loadingAssets}=await server.ssrLoadModule('/src/stagedLoading.ts');
  const {presetVesselIds,presetVisibility}=await server.ssrLoadModule('/src/presets.ts');
  const before = JSON.stringify(reference);
  globalThis.fetch=async()=>new Response(JSON.stringify(index));
  const model=await loadSimulatorAnatomy(reference);
  assert.equal(JSON.stringify(reference),before,'The Sim loader mutated the source catalogue');
  assert.deepEqual(model.relationships,reference.relationships);
  const mapped = new Map(loadingAssets(model).flatMap(a=>a.structures.map(s=>[s.id,a.file])));
  for (const id of critical) assert.equal(mapped.get(id), indexById.get(id).file);
  for (const id of hidden) {
    assert(!mapped.has(id));
    const row=model.structures.find(s=>s.id===id);
    assert(row && !row.asset && row.description.includes('below the atlas cut level'));
  }
  for (const side of ['left','right','both']) {
    const ids=presetVesselIds(model,'vertebrobasilar',side);
    const visibility=presetVisibility(model,new Map(),ids);
    for (const t of ['left','right']) {
      const show=side==='both'||side===t;
      for (const id of critical.filter(id=>id.includes(t)&&(/\.segment\.[pv][1-5]$/.test(id)))) {
        assert.equal(ids.includes(id),show,`${side} ${id}`);
        assert.equal(visibility.get(id),show?'on':'off');
      }
    }
  }
} finally {globalThis.fetch=realFetch;await server.close()}
console.log(`Passed: ${changed.size} updated Atlas IDs; ${record.size} primary named meshes decoded and ray-picked; staged loading, all three vertebrobasilar presets, reference relationships and input immutability.`);
