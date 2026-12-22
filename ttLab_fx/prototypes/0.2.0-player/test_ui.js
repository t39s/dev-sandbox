// Runtime wiring smoke test using a sandboxed DOM / Canvas test double, not a real browser.
const assert=require('node:assert/strict'), vm=require('node:vm'), fs=require('node:fs'), path=require('node:path');
const M=require('./contract.js'), html=fs.readFileSync(path.join(__dirname,'index.html'),'utf8');
let frame,draws=0,els={};
const canvas=new Proxy({createLinearGradient:()=>({addColorStop(){}})},{get:(o,k)=>k in o?o[k]:(...a)=>{if(k==='arc'||k==='lineTo')draws++;if(a.some(v=>typeof v==='number'&&!Number.isFinite(v)))throw Error('nonfinite canvas coordinate')}});
class E{constructor(){this.handlers={};this.children=[];this.checked=true;this.value='0';this.style={};this.classList={toggle(){}};}getContext(){return canvas}getBoundingClientRect(){return {width:375,height:320,left:0,top:0}}addEventListener(k,f){this.handlers[k]=f}append(b){this.children.push(b)}replaceChildren(){this.children=[]}setAttribute(k,v){this[k]=v}setPointerCapture(){}click(){this.onclick?.()}matches(){return false}}
for(const id of html.matchAll(/id="([\w]+)"/g))els[id[1]]=new E();
const document={getElementById:id=>els[id],createElement:()=>new E(),querySelectorAll:()=>els.phases.children};
const sandbox={Motion:M,fetch:async name=>({ok:true,text:async()=>fs.readFileSync(path.join(__dirname,name),"utf8")}),document,window:{addEventListener(){}},devicePixelRatio:1,requestAnimationFrame:f=>{frame=f}};
(async()=>{vm.runInNewContext(fs.readFileSync(path.join(__dirname,'view.js'),'utf8'),sandbox);
await new Promise(r=>setImmediate(r));assert.equal(els.phases.children.length,9);assert.ok(draws>100);
for(let i=0;i<9;i++){els.phases.children[i].click();assert.ok(els.phaseName.textContent.startsWith((i+1)+'.'))}
els.phases.children[5].click();assert.equal(els.time.textContent,'1.710 с');
els.next.click();assert.equal(els.time.textContent,'1.720 с');els.back.click();assert.equal(els.time.textContent,'1.710 с');
for(const v of ['iso','front','side','top'])els.view.onchange({target:{value:v}});
for(const id of ['body','skeleton','trail','tableOn','ballOn']){els[id].checked=false;els[id].onchange();els[id].checked=true;els[id].onchange();}
els.scene.handlers.pointerdown({clientX:0,clientY:0,pointerId:1});els.scene.handlers.pointermove({clientX:40,clientY:15});els.scene.handlers.pointerup();
els.zoom.value='1.25';els.zoom.oninput({target:els.zoom});
els.reset.click();assert.equal(els.time.textContent,'0.000 с');els.rate.onchange({target:{value:1}});els.play.click();frame(0);frame(40);assert.notEqual(els.time.textContent,'0.000 с');els.play.click();let hold=els.time.textContent;frame(80);assert.equal(els.time.textContent,hold);
els.chart.handlers.pointerdown({clientX:200});assert.notEqual(els.time.textContent,hold);
els.scrub.handlers.input({target:{value:2.5}});assert.equal(els.time.textContent,'2.500 с');
await els.dataset.onchange({target:{value:'control.json'}});await new Promise(r=>setImmediate(r));assert.match(els.datasetTitle.textContent,/Контрольный/);els.phases.children[5].click();assert.equal(els.time.textContent,'2.565 с');
await els.file.onchange({target:{files:[{size:5,text:async()=>'{bad'}]}});assert.match(els.loadStatus.textContent,/Не загружено/);assert.match(els.datasetTitle.textContent,/Контрольный/);
await els.file.onchange({target:{files:[{size:100,text:async()=>fs.readFileSync(path.join(__dirname,'legacy.json'),'utf8')}]}});assert.match(els.datasetTitle.textContent,/исходная/);
console.log(JSON.stringify({status:'PASS',type:'DOM/Canvas test double, no actual browser',canvasOperations:draws,phaseButtons:9,controls:'play, pause, rate, frame, scrub, chart, phase, layer toggles, camera presets, drag, zoom, reset, dataset switch, local import, invalid import retention'},null,2));
})().catch(err=>{console.error(err);process.exitCode=1});
