import {MeshoptSimplifier as S} from 'meshoptimizer';import readline from 'node:readline';await S.ready;
for await(const line of readline.createInterface({input:process.stdin})){
 const r=JSON.parse(line),pb=Buffer.from(r.p,'base64'),fb=Buffer.from(r.f,'base64'),ps=new Float32Array(pb.buffer,pb.byteOffset,pb.byteLength/4),fs=new Uint32Array(fb.buffer,fb.byteOffset,fb.byteLength/4),remap=S.generatePositionRemap(ps,3),locks=new Uint8Array(ps.length/3),attrs=new Float32Array(locks.length);let t,e;for(const i of r.locks??[])locks[i]=1;
 for(let iteration=0;iteration<8;iteration++){
  [t,e]=S.simplifyWithAttributes(fs,ps,3,attrs,1,[0],locks,Math.floor(fs.length*(1-r.reduction)/3)*3,r.tol,['LockBorder','ErrorAbsolute','PreserveFolds']);
  const edges=new Map();for(let i=0;i<t.length;i+=3)for(let k=0;k<3;k++){const a=remap[t[i+k]],b=remap[t[i+(k+1)%3]],key=a<b?a+','+b:b+','+a;const row=edges.get(key);if(row)row.push(i);else edges.set(key,[i]);}
  const bad=new Set();for(const [key,faces] of edges)if(faces.length>2||key.split(',')[0]===key.split(',')[1])for(const i of faces)for(let k=0;k<3;k++)bad.add(remap[t[i+k]]);
  const parent=new Uint32Array(t.length);for(let i=0;i<parent.length;i++)parent[i]=i;
  const find=(i)=>{while(parent[i]!==i){parent[i]=parent[parent[i]];i=parent[i];}return i;};
  const corner=(f,v)=>{for(let k=0;k<3;k++)if(remap[t[f+k]]===v)return f+k;return f;};
  for(const [key,faces] of edges)if(faces.length===2){for(const v of key.split(',').map(Number)){const a=find(corner(faces[0],v)),b=find(corner(faces[1],v));parent[a]=b;}}
  const first=new Map();for(let c=0;c<t.length;c++){const v=remap[t[c]],root=find(c);if(first.has(v)&&first.get(v)!==root)bad.add(v);else if(!first.has(v))first.set(v,root);}
  if(!bad.size)break;
  const halo=new Set(bad);for(let i=0;i<fs.length;i+=3)if(bad.has(remap[fs[i]])||bad.has(remap[fs[i+1]])||bad.has(remap[fs[i+2]]))for(let k=0;k<3;k++)halo.add(remap[fs[i+k]]);
  for(let i=0;i<locks.length;i++)if(halo.has(remap[i]))locks[i]=1;
 }
 process.stdout.write(JSON.stringify({f:Buffer.from(t.buffer,t.byteOffset,t.byteLength).toString('base64'),error:e})+'\n');
}
