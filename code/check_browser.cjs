// Run only on locally generated reports, with a browser and Playwright available.
const {chromium}=require('playwright'), fs=require('fs'),path=require('path'),{pathToFileURL}=require('url'),assert=require('assert/strict');
const url=f=>pathToFileURL(path.resolve(f)).href, read=f=>JSON.parse(fs.readFileSync('results/'+f+'.json','utf8'));
const gold=read('design').filter(d=>d.split==='dev').sort((a,b)=>a.id-b.id),a=read('predictions'),rank=read('rankings'),off=read('official');
(async()=>{
const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking']})
try{
for(const width of [1366,390]){
const context=await b.newContext({viewport:{width,height:900},offline:true})
const p=await context.newPage(),errors=[]
p.on('pageerror',e=>errors.push(e.message));p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())})
p.setDefaultTimeout(6500)
if(process.argv.includes('--report')){
 await p.goto(url('report/Study.html'))
 const state=await p.evaluate(()=>[document.querySelectorAll('section').length,[...document.querySelectorAll('nav a')].every(a=>document.getElementById(a.hash.slice(1))),[...document.images].filter(i=>i.complete&&i.naturalWidth>0).length,document.documentElement.scrollWidth<=window.innerWidth])
 assert.deepEqual(state,[20,true,8,true])
 await p.locator('nav a').filter({hasText:'Calibration'}).click()
 assert(p.url().endsWith('#p13'))
 await p.screenshot({path:'private/report'+width+'.png'})
 console.log('Report',width,state)
 await p.goto(url('exploratory/Recalibration.html'))
 const sup=await p.evaluate(()=>[document.querySelectorAll('section').length,[...document.querySelectorAll('nav a')].every(a=>document.getElementById(a.hash.slice(1))),[...document.images].filter(i=>i.complete&&i.naturalWidth>0).length,document.documentElement.scrollWidth<=innerWidth])
 assert.deepEqual(sup,[4,true,1,true])
 await p.locator('nav a').filter({hasText:'Selective prediction'}).click()
 assert(p.url().endsWith('#p4'))
 await p.screenshot({path:'private/supp'+width+'.png'})
 console.log('Supplement',width,sup)
}
await p.goto(url('explorer/index.html'))
const sel=(id,v)=>p.selectOption('#'+id,String(v)),get=id=>p.locator('#'+id).innerText(),screen=k=>p.screenshot({path:'private/'+k+width+'.png'})
const overflow=async()=>assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
await overflow();await screen('home')
const packed=await p.evaluate(()=>JSON.parse(document.getElementById('payload').textContent))
assert.equal(packed.items.length,300)
for(const [j,v] of packed.items.entries()){
 const x=a[v.id],s=gold[j]
 assert.equal(x.raw.indexOf(Math.max(...x.raw)),v.rawDecision);assert.equal(s.id,v.id);assert.equal(x.decision,v.pred);assert.deepEqual(x.p,v.p);assert.deepEqual(v.gold,s.gold)
 for(const k in rank)assert.deepEqual(v.rank[k],rank[k][v.id])
 for(const b of v.docs)assert.deepEqual(b.ranks,x.docs.find(r=>r.doc===b.doc).ranks)
}
assert.deepEqual(packed.off,off)
const names=['Support','Contradict','NEI']
const displayed=await p.evaluate(()=>{
  const e=document.querySelector('#choose'),obs=[]
  for(let j=0;j<e.options.length;j++){
    e.selectedIndex=j;e.dispatchEvent(new Event('change'))
    obs.push([e.value,...Array.from(document.querySelectorAll('#truth b'),b=>b.textContent)])
  }
  e.selectedIndex=0;e.dispatchEvent(new Event('change'))
  return obs
})
assert.deepEqual(displayed,packed.items.map(v=>[String(v.id),names[v.y],names[v.rawDecision],names[v.pred]]))
for(const [key,n] of Object.entries({changed:78,cs:31,nei:47,same:222,all:300})){
 await sel('change',key);assert.equal(await p.locator('#choose option').count(),n)
 const keys=await p.locator('#choose option').evaluateAll(es=>es.map(e=>Number(e.value)))
 assert.deepEqual(keys,packed.items.filter(x=>({all:true,changed:x.rawDecision!==x.pred,cs:x.rawDecision===1&&x.pred===0,nei:x.rawDecision<2&&x.pred===2,same:x.rawDecision===x.pred})[key]).map(x=>x.id))
 await overflow()
}
await sel('label',1);await sel('change','cs')
assert.equal(await p.locator('#choose option').count(),13)
assert.deepEqual(await p.locator('#truth b').allTextContents(),['Contradict','Contradict','Support'])
await p.locator('#cid').scrollIntoViewIfNeeded();await screen('transition')
await sel('filter','success');assert(await p.isHidden('#detail'))
await sel('filter','all');await sel('change','all');await sel('label','all')
await sel('choose',gold[0].id)
console.log('Paired display',width,'300/300 labels, all changes, 31 reversals, 13 on true contradictions, 47 to NEI, 222 fixed, combined and empty filters OK')
await p.click('#next');assert((await get('cid')).includes('#'+gold[1].id));await p.click('#prev')
await p.fill('#search','no such claim 0987654');assert(await p.isHidden('#detail'));await p.fill('#search','')
for(const stage of new Set(packed.items.map(x=>x.stage))){
 await sel('filter',stage)
 const items=packed.items.filter(x=>x.stage===stage)
 assert.equal(await p.locator('#choose option').count(),items.length)
 const v=items.at(-1);await sel('choose',v.id);assert.equal((await p.locator('#claim').textContent()),v.text)
 for(const key of [50,75,90,100]){
  await sel('policy',key)
  const threshold=Number(packed.select.find(a=>a.target===String(key)).threshold)
  assert.equal((await get('accept')).toLowerCase(),v.confidence>=threshold?'accept':'withhold')
 }
 await overflow()
}
await sel('filter','all');await sel('label',2);assert.equal(await p.locator('#choose option').count(),112);await sel('label','all')
await p.fill('#search','248');await sel('choose',248);await p.fill('#search','')
for(const k of Object.keys(rank)){
 await sel('left',k)
 const ids=await p.locator('#ranked table').first().locator('tbody tr td:nth-child(2)').allTextContents()
 assert.deepEqual(ids.map(t=>Number(t.replace('✓','').trim())),rank[k][248].d)
}
await sel('left','R2');await sel('right','R5')
await p.locator('nav a[href="#papers"]').click();await screen('ranking')
await p.locator('#ranked .doc').first().click()
await sel('paper',1568684)
assert((await get('reference')).includes('4'))
const z=a[248].docs.find(v=>v.doc===1568684)
const ix=await p.locator('#sent tbody tr').last().locator('.index').allTextContents()
assert.deepEqual(ix.map(Number),z.ix)
await p.locator('nav a[href="#evidence"]').click();await screen('indices')
for(const d of [1,3,5,10,20]){
 await sel('depth',d)
 const values=await p.locator('#bars b').allTextContents()
 assert.deepEqual(values,packed.ret.filter(x=>x.k===String(d)).map(r=>(100*Number(r.recall)).toFixed(1)+'%'))
}
await sel('depth',5);await p.locator('nav a[href="#aggregate"]').click();await screen('aggregate')
await overflow();assert.deepEqual(errors,[])
console.log('Atlas OK',width,'300 claims, 8 methods, available stages, 4 policies, 5 depths, multi-set display, navigation, no overflow or network requests')
await context.close()
}
}finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
