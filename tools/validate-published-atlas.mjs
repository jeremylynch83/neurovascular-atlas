import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {createElement} from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
import {createServer} from 'vite';
import {applySimulatorAnatomy} from '../src/simulatorAnatomy.ts';

const root = path.resolve(import.meta.dirname, '..');
const read = name => JSON.parse(fs.readFileSync(path.join(root,name),'utf8'));
const source = read('public/anatomy/manifest.json');
const index = read('dist/anatomy/simulator-anatomy/index.json');
const actual = read('dist/anatomy/manifest.json');
const expected = applySimulatorAnatomy(source,index);
assert.deepEqual(actual,JSON.parse(JSON.stringify(expected)));
assert.deepEqual(actual.structures.filter(row=>row.system!=='artery'),
  source.structures.filter(row=>row.system!=='artery'),'Shared anatomy was changed');
assert.deepEqual(actual.relationships,source.relationships);
for (const pack of index.packs) {
  const bytes = fs.readFileSync(path.join(root,'dist/anatomy',pack.file));
  assert.equal(bytes.length,pack.bytes,pack.file);
  assert.equal(createHash('sha256').update(bytes).digest('hex'),pack.sha256,pack.file);
}
for (const row of actual.structures) if (row.asset) {
  assert(fs.existsSync(path.join(root,'dist/anatomy',row.asset.file)),row.id+' missing mesh');
  if (row.system==='artery') assert(row.asset.file.startsWith('simulator-anatomy/'),row.id);
}
for (const name of ['dsa-flow.json','dsa-surfaces.json','packs','vessel-courses.json',
                    'models/complete-circulation.glb','models/complete-anastomoses.glb']) {
  assert(!fs.existsSync(path.join(root,'dist/anatomy',name)),name+' should not be published');
  assert(!fs.existsSync(path.join(root,'dist/anatomy',name+'.gz')),name+' gzip was published');
}
assert(!fs.readdirSync(root+'/dist/assets').some(name=>/dsa(?:Renderer|Worker)/i.test(name)));
const server=await createServer({root,server:{middlewareMode:true},appType:'custom'});
try {
  const {App}=await server.ssrLoadModule('/src/App.tsx');
  const html=renderToStaticMarkup(createElement(App,{manifest:actual}));
  assert(!/geometry-switch|DSA mode|dsa-button|injection-controls/.test(html));
  for (const label of ['Search anatomy','Anatomical presets','Layers','Section']) assert(html.includes(label));
} finally {await server.close()}
console.log(`Passed: single-view controls, all ${index.packs.length} simulator mesh packages unchanged, non-arterial geometry retained, no DSA or reference arterial assets in publication.`);
