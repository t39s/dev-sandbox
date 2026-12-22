/* Canvas renderer: world-space geometry projected through an orbit camera. */
(function(){
'use strict';
const math=Motion, $=id=>document.getElementById(id); let M, samples=[], peak=1, contact=null, loadId=0;
const scene=$('scene'),ctx=scene.getContext('2d'), chart=$('chart'), cc=chart.getContext('2d');

let t=0,playing=false,rate=.5,az=38*Math.PI/180,el=19*Math.PI/180,zoom=1,last=0,drag=null;
const color={shirt:'#147c8a',shorts:'#26374e',skin:'#e3ae83',shoe:'#e6edf2'};
function resize(c){let r=c.getBoundingClientRect(),d=Math.min(devicePixelRatio||1,2);let w=Math.round(r.width*d),h=Math.round(r.height*d);if(c.width!==w||c.height!==h){c.width=w;c.height=h;}return [w,h];}
function render(){
 if(!M)return;
 const [w,h]=resize(scene); const target=[.06,.83,-.25], right=[Math.cos(az),0,-Math.sin(az)], out=[Math.sin(az)*Math.cos(el),Math.sin(el),Math.cos(az)*Math.cos(el)], up=math.cross(out,right), scale=Math.min(w/2.65,h/2.12)*zoom;
 const project=p=>{let v=math.sub(p,target);return [w/2+math.dot(v,right)*scale,h*.52-math.dot(v,up)*scale,math.dot(v,out)]};
 const lines=[],draw=[];function polygon(points,fill,stroke,width=1){let p=points.map(project);draw.push({depth:p.reduce((s,v)=>s+v[2],0)/p.length,f:()=>{ctx.beginPath();p.forEach((v,i)=>i?ctx.lineTo(v[0],v[1]):ctx.moveTo(v[0],v[1]));ctx.closePath();if(fill){ctx.fillStyle=fill;ctx.fill();}if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=width;ctx.stroke();}}});}
 function line(a,b,stroke,width,overlay=false){let p=project(a),q=project(b);let obj={depth:(p[2]+q[2])/2,f:()=>{ctx.beginPath();ctx.moveTo(p[0],p[1]);ctx.lineTo(q[0],q[1]);ctx.strokeStyle=stroke;ctx.lineWidth=width;ctx.lineCap='round';ctx.stroke()}};(overlay?lines:draw).push(obj);}
 function ball(p,r,fill,overlay=false){let q=project(p);let obj={depth:q[2],f:()=>{ctx.beginPath();ctx.arc(q[0],q[1],r*scale,0,Math.PI*2);ctx.fillStyle=fill;ctx.fill();ctx.strokeStyle='#182a37';ctx.lineWidth=1;ctx.stroke()}};(overlay?lines:draw).push(obj);}
 function capsule(s){let a=project(s.id==='head'?math.add(s.a,math.mul(math.sub(s.b,s.a),.40)):s.a),b=project(s.id==='head'?math.add(s.a,math.mul(math.sub(s.b,s.a),.70)):s.b),rr=(s.r1+s.r2)*.5*scale;draw.push({depth:(a[2]+b[2])/2,f:()=>{let g=ctx.createLinearGradient(a[0]-rr,a[1],a[0]+rr+1,a[1]+1);g.addColorStop(0,'#1b314388');g.addColorStop(.4,color[s.color]);g.addColorStop(1,color[s.color]);ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.strokeStyle=g;ctx.lineWidth=rr*2;ctx.lineCap='round';ctx.stroke();}});}
 ctx.clearRect(0,0,w,h);ctx.fillStyle='#101e2b';ctx.fillRect(0,0,w,h);
 // ground grid
 for(let x=-1.5;x<=1.51;x+=.25)line([x,0,-1.75],[x,0,1.75],'#314557',1);
 for(let z=-1.75;z<=1.76;z+=.25)line([-1.5,0,z],[1.5,0,z],'#314557',1);
 // table near half + net at z=1.85
 if($('tableOn').checked){let g=M.geometry.table,[x0,x1,z,Z]=g.bounds,y=g.height,n=g.netZ,h=g.netHeight;polygon([[x0,y,z],[x1,y,z],[x1,y,Z],[x0,y,Z]],'#246079','#8bb7c8',2);line([(x0+x1)/2,y+.001,z],[(x0+x1)/2,y+.001,Z],'#b4d2dc',1);polygon([[x0,y,n],[x1,y,n],[x1,y+h,n],[x0,y+h,n]],'#86aebc44','#b4d2dc',1);for(let a of [x0+.1,x1-.1])line([a,y,z+.13],[a,0,z+.13],'#526677',4);}
 const p=M.pose(t);
 if($('trail').checked){for(let i=1;i<samples.length;i++){let a=samples[i-1],b=samples[i];line(a.p,b.p,b.t<=t?'#f7be69':'#b4d6eb46',b.t<=t?2.8:1.5,true);}if(contact)ball(contact,.025,'#fff4c2',true);}
 for(const s of p.seg){if($('body').checked)capsule(s);if($('skeleton').checked){line(s.a,s.b,'#e7eefa',2.4,true);ball(s.a,.019,'#eeaa54',true);}}
 const r=p.racket,local=v=>math.add(r.center,math.apply(r.mat,v));
 line(r.grip,r.center,'#c6a575',Math.max(3,scale*.023));let rim=Array.from({length:40},(_,i)=>{let a=i*2*Math.PI/40;return local([M.geometry.racketRadii[0]*Math.cos(a),M.geometry.racketRadii[1]*Math.sin(a),0])});
 polygon(rim,math.dot(math.apply(r.mat,[0,0,1]),out)>0?'#d85b53':'#293642','#f0c099',2);
 // Marker identifies the modeled racket face normal.
 if($('skeleton').checked)line(r.center,local([0,0,.13]),'#60dfd0',3,true);
 for(const side of ['R','L']){let s=p.support[side];if(s?.planted){let a=s.ankle;polygon([[a[0]-.06,.004,a[2]-.07],[a[0]+.06,.004,a[2]-.07],[a[0]+.06,.004,a[2]+.21],[a[0]-.06,.004,a[2]+.21]],'#32aa8670','#39ca9a',1);}}
 if($('ballOn').checked&&p.ball)ball(p.ball.p,M.geometry.ballRadius,'#fff9e6');
 draw.sort((a,b)=>a.depth-b.depth).forEach(o=>o.f());lines.forEach(o=>o.f());
 // world axis indicator
 const origin=[-1.03,.03,-.9];for(const [v,col,name] of [[[.25,0,0],'#f08b85','X'],[[0,.25,0],'#97e4ad','Y'],[[0,0,.25],'#8dc6ff','Z']]){let a=project(origin),b=project(math.add(origin,v));ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.strokeStyle=col;ctx.lineWidth=2;ctx.stroke();ctx.fillStyle=col;ctx.font=12*Math.min(devicePixelRatio,2)+'px sans-serif';ctx.fillText(name,b[0]+2,b[1]-2);}
 $('time').textContent=t.toFixed(3)+' с';$('scrub').value=String(t);$('speedVal').textContent=M.speed(t).toFixed(2)+' м/с';$('phaseName').textContent=(p.phase+1)+'. '+M.phases[p.phase][2];$('phaseDesc').textContent=M.phases[p.phase][3];$('supportText').textContent='Опора: '+(p.support.R===null?'?':p.support.R.planted?'П':'—')+' / '+(p.support.L===null?'?':p.support.L.planted?'Л':'—');
 document.querySelectorAll('.phase').forEach((b,i)=>{b.classList.toggle('active',p.phase===i);b.setAttribute('aria-pressed',String(p.phase===i));});$('play').textContent=playing?'Ⅱ':'▶';$('play').setAttribute('aria-label',playing?'Пауза':'Воспроизвести');renderChart();
}
function renderChart(){let [w,h]=resize(chart),d=Math.min(devicePixelRatio,2),pad=34*d,top=12*d,bottom=h-22*d,max=Math.max(1,Math.ceil(peak)),x=v=>pad+v/M.duration*(w-pad-10*d),y=v=>bottom-v/max*(bottom-top);cc.clearRect(0,0,w,h);cc.font=11*d+'px sans-serif';for(let j=0;j<=4;j++){let v=max*j/4;cc.strokeStyle='#304452';cc.beginPath();cc.moveTo(pad,y(v));cc.lineTo(w-10*d,y(v));cc.stroke();cc.fillStyle='#9fb5c7';cc.fillText(v.toFixed(1),2*d,y(v)+3*d);}for(let a of M.phases){cc.fillStyle=a===M.phases[M.phaseIndex(t)]?'#eebe6130':'#ffffff05';cc.fillRect(x(a[0]),top,x(a[1])-x(a[0]),bottom-top);}cc.strokeStyle='#e7b668';cc.lineWidth=2*d;cc.beginPath();samples.forEach((a,i)=>i?cc.lineTo(x(a.t),y(a.s)):cc.moveTo(x(a.t),y(a.s)));cc.stroke();cc.strokeStyle='#f2e7d0';cc.lineWidth=d;cc.beginPath();cc.moveTo(x(t),top);cc.lineTo(x(t),bottom);cc.stroke();cc.fillStyle='#9fb5c7';for(let i=0;i<=4;i++){let v=M.duration*i/4;cc.fillText(v.toFixed(1),x(v)-9*d,h-5*d);}}
function setTime(v){if(!M)return;t=math.clamp(v,0,M.duration);render();}
$('scrub').addEventListener('input',e=>{playing=false;setTime(+e.target.value);});
$('play').onclick=()=>{if(!M)return;if(t>=M.duration)t=0;playing=!playing;render();};
$('back').onclick=()=>{playing=false;if(M)setTime(M.step(t,-1))};$('next').onclick=()=>{playing=false;if(M)setTime(M.step(t,1));};$('reset').onclick=()=>{playing=false;setTime(0)};
$('rate').onchange=e=>rate=+e.target.value;
$('view').onchange=e=>{let a={iso:[38,19],front:[0,5],side:[90,5],top:[0,89]}[e.target.value];az=a[0]*Math.PI/180;el=a[1]*Math.PI/180;render();};
for(const id of ['body','skeleton','trail','tableOn','ballOn'])$(id).onchange=render;
$('zoom').oninput=e=>{zoom=+e.target.value;render()};
function mount(d){
 const next=Motion.reader(d); M=next; samples=M.samples;peak=samples.reduce((n,x)=>Math.max(n,x.s),1);contact=M.contact;
 playing=false;t=0;$('scrub').max=M.duration;$('datasetTitle').textContent=M.title;$('warning').textContent=M.provenance.kind+' · '+M.provenance.note;
 $('phases').replaceChildren();M.phases.forEach((p,i)=>{let b=document.createElement('button');b.className='phase';b.textContent=(i+1)+'. '+p[2];b.onclick=()=>{playing=false;let ev=M.events.find(e=>e.kind==='contact'&&e.t>=p[0]&&e.t<p[1]);setTime(ev?ev.t:(p[0]+p[1])/2);};$('phases').append(b);});
 $('loadStatus').textContent='Загружено: '+samples.length+' отсчётов · '+M.duration.toFixed(2)+' с';render();
}
async function loadBuiltin(name){const id=++loadId;$('loadStatus').textContent='Загрузка…';try{let r=await fetch(name,{cache:'no-store'});if(!r.ok)throw Error('HTTP '+r.status);let text=await r.text();if(id!==loadId)return;mount(Motion.parse(text));}catch(e){if(id===loadId)$('loadStatus').textContent='Не загружено: '+e.message+'; предыдущая запись сохранена.'}}
$('dataset').onchange=e=>loadBuiltin(e.target.value);
$('file').onchange=async e=>{const f=e.target.files[0];if(!f)return;const id=++loadId;try{if(f.size>Motion.maxBytes)throw Error('Файл больше 5 МБ');let text=await f.text();if(id!==loadId)return;mount(Motion.parse(text));}catch(e){if(id===loadId)$('loadStatus').textContent='Не загружено: '+e.message+'; предыдущая запись сохранена.'}finally{e.target.value=''}};
scene.addEventListener('pointerdown',e=>{drag=[e.clientX,e.clientY];scene.setPointerCapture(e.pointerId)});
scene.addEventListener('pointermove',e=>{if(!drag)return;az+=(e.clientX-drag[0])*.009;el=math.clamp(el+(e.clientY-drag[1])*.009,-.15,1.555);drag=[e.clientX,e.clientY];render();});
scene.addEventListener('pointerup',()=>drag=null);scene.addEventListener('pointercancel',()=>drag=null);
chart.addEventListener('pointerdown',e=>{if(!M)return;let r=chart.getBoundingClientRect();playing=false;setTime((e.clientX-r.left-34)/(r.width-44)*M.duration)});
function loop(now){if(playing){t+=Math.min(.05,(now-last)/1000)*rate;if(t>=M.duration){if($('loop').checked)t%=M.duration;else{t=M.duration;playing=false;}}render();}last=now;requestAnimationFrame(loop)}
window.addEventListener('resize',render);window.addEventListener('keydown',e=>{if(e.target.matches('input,button,select'))return;if(e.code==='Space'){e.preventDefault();$('play').click()}if(e.key==='ArrowRight')$('next').click();if(e.key==='ArrowLeft')$('back').click();});
loadBuiltin('legacy.json');requestAnimationFrame(loop);
})();
