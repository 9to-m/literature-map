/* Optional interaction test. Supply Playwright with Chromium or CHROME_PATH. */
const {chromium} = require('playwright');
const path = require('node:path');
const assert = require('node:assert/strict');
const {pathToFileURL} = require('node:url');
const target = path.resolve(process.argv[2] || path.join(__dirname,'../examples/demo.html'));
const snap = process.env.MAP_SCREENSHOTS;
async function main(){
  const b = await chromium.launch({headless:true, executablePath:process.env.CHROME_PATH});
  try{
    const p = await b.newPage({viewport:{width:1420,height:870},colorScheme:'light'});
    const errors = [];
    p.setDefaultTimeout(2800);
    p.on('pageerror',e=>errors.push(String(e)));
    p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
    const shot = async name=>{
      await p.waitForTimeout(140);
      if(snap)await p.screenshot({path:path.join(snap,name+'.png')});
    };
    await p.goto(pathToFileURL(target).href);
    await shot('map');
    assert.deepEqual(errors,[]);
    const data = JSON.parse(await p.locator('#graph-data').textContent());
    const nodes = await p.locator('.nPoint').evaluateAll(ns=>ns.map(n=>{
      const r=n.querySelector('.circleMark').getBoundingClientRect();
      return [n.dataset.key,r.left+r.width/2,r.top+r.height/2];
    }));
    assert.equal(nodes.length,data.nodes.length);
    const edges=await p.locator('.hotPath').evaluateAll(es=>es.map(e=>{
      const r=e.ownerSVGElement.getBoundingClientRect();
      for(let j=0;j<99;j++){
        let t=(50+(j%2?1:-1)*Math.ceil(j/2))/100;
        const q=e.getPointAtLength(e.getTotalLength()*t),x=q.x+r.x,y=q.y+r.y;
        if(document.elementFromPoint(x,y)===e)return [+e.dataset.edge,x,y];
      }
      return [+e.dataset.edge,null,null];
    }));
    assert.equal(edges.length,data.edges.length);
    for(const [id,x,y] of nodes){
      await p.mouse.click(x,y);
      const paper=data.nodes.find(n=>n.id===id);
      assert.equal(await p.locator('.readtitle').textContent(),paper.title);
      assert.equal(await p.locator('.reading .noteP').textContent(),paper.note);
      assert.equal(await p.locator('.reading .abstractText').textContent(),paper.summary);
      if(id==='czischek2022')await shot('paper');
      await p.keyboard.press('Escape');
    }
    for(const [i,x,y] of edges){
      const edge=data.edges[i];
      assert.notEqual(x,null,'No visible segment for '+i);
      await p.mouse.click(x,y);
      assert.equal(await p.locator('.readtitle').textContent(),edge.short);
      assert.equal(await p.locator('.reading .noteP').textContent(),edge.txt);
      assert.ok((await p.locator('.reading').textContent()).includes(edge.ref));
      if(edge.a==='hibat2020'&&edge.b==='czischek2022')await shot('edge');
      await p.keyboard.press('Escape');
    }
    for(const kind of ['cite','related','all']){
      await p.locator('[data-kind="'+kind+'"]').click();
      await p.waitForTimeout(90);
      assert.equal(await p.locator('.hotPath:visible').count(),data.edges.filter(e=>kind==='all'||e.t===kind).length);
    }
    const [id,x,y]=nodes[0];
    await p.mouse.move(x,y);
    await p.mouse.down();await p.mouse.move(x+40,y-20,{steps:6});await p.mouse.up();
    await p.reload();await p.locator('.returnlayout').waitFor();
    await p.locator('.returnlayout').click();
    await p.mouse.move(450,250);await p.mouse.wheel(0,-110);await p.waitForTimeout(90);
    assert.notEqual(await p.locator('.scale').textContent(),'100%');
    await p.locator('.fit').click();
    await p.locator('.viewmode').click();
    await shot('list');
    assert.equal(await p.locator('.digestItem').count(),nodes.length);
    await p.locator('.search input').fill(id);
    await p.keyboard.press('Enter');
    await p.locator('[data-paper="'+id+'"] .openInMap').click();
    assert.equal(await p.locator('.readtitle').textContent(),data.nodes.find(n=>n.id===id).title);
    await p.locator('.shut').click();
    await p.mouse.move(0,0);
    for(const w of [1024,768,390,320]){
      await p.setViewportSize({width:w,height:820});
      await shot('map'+w);
      assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),w);
      await p.locator('.viewmode').click();
      assert.ok(await p.locator('.digest').evaluate(e=>e.scrollWidth<=e.clientWidth+1));
      await p.locator('.viewmode').click();
    }
    await p.emulateMedia({colorScheme:'dark'});
    await p.setViewportSize({width:1280,height:800});
    await shot('dark');
    assert.deepEqual(errors,[]);
    console.log('PASS',nodes.length,'papers',edges.length,'links, filters, search, drag, zoom, digest and mobile');
  }finally{await b.close()}
}
main().catch(err=>{console.error(err);process.exitCode=1});
