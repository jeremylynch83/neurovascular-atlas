import{createRequire}from'node:module';import{writeFile}from'node:fs/promises';import assert from'node:assert/strict';
const require=createRequire(import.meta.url),{chromium}=require(process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES?process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES+'/playwright':'playwright');
const root=new URL('../../',import.meta.url).pathname,{preview}=await import(root+'node_modules/vite/dist/node/index.js'),server=await preview({root,preview:{host:'127.0.0.1',port:8800}});
const browser=await chromium.launch({executablePath:process.env.ATLAS_TEST_CHROMIUM,headless:true,args:['--no-sandbox','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const report={passed:false,errors:[],workerUrls:[],tests:[]};
try{
 const page=await browser.newPage({viewport:{width:1000,height:700},deviceScaleFactor:.15,reducedMotion:'reduce'});
 page.on('pageerror',e=>report.errors.push(e.message));page.on('console',m=>{if(m.type()==='error')report.errors.push(m.text())});page.on('worker',worker=>report.workerUrls.push(worker.url()));
 await page.goto('http://127.0.0.1:8800/?geometry=atlas',{waitUntil:'domcontentloaded'});
 await page.waitForFunction(()=>document.querySelector('[aria-label="Anatomical presets"]')?.disabled===false,{},{timeout:120000});
 assert.equal(await page.locator('.loading').count(),0);
 assert.equal(await page.locator('.geometry-switch,[aria-label="DSA mode"]').count(),0);
 const search=page.getByRole('textbox',{name:'Search anatomy'});
 await search.fill('PICA p1 anterior medullary left');
 await page.locator('.search-results button').getByText('PICA p1 anterior medullary left',{exact:true}).click();
 await page.locator('.structure-title').filter({hasText:'PICA p1 anterior medullary left'}).waitFor();
 report.tests.push('An old reference-view URL opens the simulator-derived viewer and allows selection of the imported PICA segment');
 if(!await page.locator('#anatomy-panel-body').isVisible())await page.locator('.left-panel > .panel-title').click();
 for(const id of ['bone','artery']){const row=page.locator(`.tree-row[data-structure-id="${id}"]`);await page.locator(`.tree-row[data-structure-id="${id}"][aria-busy="false"]`).waitFor({timeout:180000});assert.equal(await row.locator('.structure-retry').count(),0)}
 report.tests.push('Production bone/artery loading completes without errors or an overlay');
 await page.getByRole('button',{name:'Anatomical presets',exact:true}).click();await page.getByRole('button',{name:'MMA, left',exact:true}).click();
 await page.getByRole('dialog').waitFor({state:'hidden',timeout:180000});
 assert(report.workerUrls.some(url=>/\/assets\/geometryWorker-[^/]+\.js$/.test(url)));assert.equal(await page.locator('.structure-retry').count(),0);
 report.tests.push('Bundled geometry worker loads deferred vascular data and applies an anatomical preset');
 assert.equal(await page.evaluate(()=>document.querySelector('canvas').getContext('webgl2').isContextLost()),false);
 report.tests.push('Production canvas retains its WebGL context');assert.deepEqual(report.errors,[]);report.passed=true;
}finally{await writeFile(root+'docs/staged-loading-production.json',JSON.stringify(report,null,2)+'\n');await browser.close();await new Promise(r=>server.httpServer.close(r))}
console.log(report);
