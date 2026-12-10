import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createHash} from 'node:crypto';
import {MeshoptDecoder} from 'meshoptimizer';
import {decodeGlb} from './posterior-sim-glb.mjs';

const base = 'public/anatomy/';
const d = JSON.parse(fs.readFileSync(base+'simulator-anatomy/index.json','utf8'));
const trim = d.carotidTrim;
const ids = ['artery.anterior.common_carotid_left','artery.anterior.common_carotid_right'];
assert.deepEqual(trim.affected.map(row=>row.id).sort(),ids);
assert.equal(trim.planeZMm,-55);
assert(!fs.existsSync(base+trim.previousPack),'Old untrimmed starter pack is still present');
await MeshoptDecoder.ready;
const plane = trim.planeZMm;
for (const row of trim.affected) {
  const s = d.structures.find(x=>x.id===row.id);
  const bind = d.bindings.find(x=>x.id===row.id);
  const pack = d.packs.find(x=>x.ids.includes(row.id));
  assert(pack && pack.file===s.file && pack.stage===0);
  assert.equal(createHash('sha256').update(fs.readFileSync(base+s.file)).digest('hex'),pack.sha256);
  const [pb,fb,nb] = decodeGlb(base+s.file,s.node,true);
  const positions = new Float32Array(pb.buffer,pb.byteOffset,pb.length/4);
  const faces = new Uint32Array(fb.buffer,fb.byteOffset,fb.length/4);
  const normals = new Float32Array(nb.buffer,nb.byteOffset,nb.length/4);
  assert.equal(faces.length/3,bind.triangles);
  assert.equal(faces.length/3,row.triangles);
  let lowest = Infinity, highest = -Infinity;
  for (let i=0;i<positions.length;i+=3) {
    const z=positions[i+2];lowest=Math.min(lowest,z); highest=Math.max(highest,z);
  }
  assert.equal(lowest,plane,'Geometry extends below the cut plane');
  assert(highest > plane+16 && highest < plane+20,'Unexpected loss of superior carotid wall');
  const capEdges=new Map(), wallEdges=new Map();
  const on=i=>positions[i*3+2]===plane;
  const point=i=>`${positions[i*3]},${positions[i*3+1]}`;
  function addEdge(map,i,j) {
    const key=[point(i),point(j)].sort().join('|');
    map.set(key,(map.get(key)??0)+1);
  }
  let capCount=0,capArea=0;
  for(let j=0;j<faces.length;j+=3){
    const [a,b,c]=faces.subarray(j,j+3);
    const cap=on(a)&&on(b)&&on(c);
    if(cap){
      for(const i of [a,b,c])assert.equal(normals[i*3+2],-1,'Cap normals must point inferiorly');
      const [ax,ay]=positions.subarray(a*3,a*3+2);
      const [bx,by]=positions.subarray(b*3,b*3+2);
      const [cx,cy]=positions.subarray(c*3,c*3+2);
      const signedArea=((bx-ax)*(cy-ay)-(by-ay)*(cx-ax))/2;
      assert(signedArea<0,'Cap faces must point inferiorly and have positive area');
      capArea-=signedArea;capCount++;
    }
    for(const [x,y] of [[a,b],[b,c],[c,a]]) if(on(x)&&on(y)) addEdge(cap?capEdges:wallEdges,x,y);
  }
  assert.equal(capCount,row.capTriangles);
  assert(Math.abs(capArea-row.capAreaMm2)<.001 && capArea>20 && capArea<35);
  assert([...capEdges.values()].every(n=>n===1||n===2),'Non-manifold edge within the cap');
  const boundary = map=>[...map.entries()].filter(([,count])=>count===1).map(([e])=>e).sort();
  assert.deepEqual(boundary(capEdges),boundary(wallEdges),'Cap boundary is not welded to the vessel wall');
  console.log(s.name+': flat closed end at '+lowest+' mm, cap area '+capArea.toFixed(2)+' mm².');
}
