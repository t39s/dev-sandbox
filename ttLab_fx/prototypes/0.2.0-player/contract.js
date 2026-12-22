/* ttLab motion/1: validated recording reader, no stroke generation. */
(function(root,factory){const v=factory();if(typeof module!=='undefined')module.exports=v;else root.Motion=v;})(globalThis,function(){
'use strict';
const add=(a,b)=>a.map((v,i)=>v+b[i]), sub=(a,b)=>a.map((v,i)=>v-b[i]), mul=(a,s)=>a.map(v=>v*s), dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0), cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]], norm=a=>Math.hypot(...a), unit=a=>mul(a,1/(norm(a)||1)), clamp=(v,a,b)=>Math.max(a,Math.min(v,b)), apply=(m,v)=>m.map(r=>dot(r,v)), lerp=(a,b,u)=>a.map((v,i)=>v+(b[i]-v)*u);
const quant=0.0001, maxBytes=5_000_000;
function fail(msg){throw Error(msg)}
const req=(ok,msg)=>{if(!ok)fail(msg)}, finite=(v,min,max)=>typeof v==='number'&&Number.isFinite(v)&&v>=min&&v<=max, str=(v,n=240)=>typeof v==='string'&&v.length>0&&v.length<=n, list=(a,n)=>Array.isArray(a)&&a.length===n, vec=(a,n,min,max)=>list(a,n)&&a.every(v=>finite(v,min,max)), pos=a=>list(a,3)&&a.every(v=>Number.isSafeInteger(v)&&Math.abs(v)<=1000000), quat=a=>vec(a,4,-1.001,1.001)&&Math.abs(norm(a)-1)<=.001;
function matrixQuaternion(m){let tr=m[0][0]+m[1][1]+m[2][2],x,y,z,w;if(tr>0){let s=Math.sqrt(tr+1)*2;w=s/4;x=(m[2][1]-m[1][2])/s;y=(m[0][2]-m[2][0])/s;z=(m[1][0]-m[0][1])/s;}else{let i=m[0][0]>m[1][1]?(m[0][0]>m[2][2]?0:2):(m[1][1]>m[2][2]?1:2),j=(i+1)%3,k=(i+2)%3,s=Math.sqrt(1+m[i][i]-m[j][j]-m[k][k])*2,q=[];q[i]=s/4;q[j]=(m[j][i]+m[i][j])/s;q[k]=(m[k][i]+m[i][k])/s;w=(m[k][j]-m[j][k])/s;[x,y,z]=q;}return unit([x,y,z,w]);}
function qmatrix(q){const [x,y,z,w]=unit(q);return [[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]}
function slerp(a,b,u){a=unit(a);b=unit(b);let c=dot(a,b);if(c<0){b=mul(b,-1);c=-c}if(c>.9995)return unit(lerp(a,b,u));let theta=Math.acos(clamp(c,-1,1)),s=Math.sin(theta);return add(mul(a,Math.sin((1-u)*theta)/s),mul(b,Math.sin(u*theta)/s));}
function validate(d){
 req(d&&typeof d==='object'&&d.schema==='ttlab.motion/1','Неподдерживаемая версия контракта');
 req(str(d.title)&&d.provenance&&['synthetic','measured','derived'].includes(d.provenance.kind)&&str(d.provenance.source,400)&&str(d.provenance.note,1000),'Не указано происхождение');
 req(d.provenance.uncertaintyM===null||finite(d.provenance.uncertaintyM,0,100),'Некорректная неопределённость');
 req(d.coordinates==='RH_X-right_Y-up_Z-table'&&d.positionUnit==='0.1mm'&&d.timeUnit==='s','Несовместимые координаты или единицы');
 req(d.interpolation==='linear+slerp+step','Неизвестный метод интерполяции');
 const g=d.geometry;req(g&& finite(g.ballRadius,.001,.1)&&vec(g.racketRadii,2,.005,.4)&&g.table&&vec(g.table.bounds,4,-100,100)&&g.table.bounds[0]<g.table.bounds[1]&&g.table.bounds[2]<g.table.bounds[3]&&finite(g.table.height,0,5)&&finite(g.table.netHeight,0,1)&&finite(g.table.netZ,g.table.bounds[2],g.table.bounds[3]),'Некорректная геометрия');
 req(Array.isArray(d.segments)&&d.segments.length>0&&d.segments.length<=64,'Некорректный состав звеньев');
 let ids=new Set();for(const s of d.segments){req(s&&str(s.id,50)&&!ids.has(s.id)&&vec(s.radii,2,.001,1)&&['shirt','shorts','skin','shoe'].includes(s.color),'Некорректное звено');ids.add(s.id)}
 req(Array.isArray(d.frames)&&d.frames.length>=2&&d.frames.length<=10000,'Некорректное число отсчётов');
 let prev=-1;for(const f of d.frames){req(f&&finite(f.t,0,3600)&&f.t>prev&&(prev>=0||f.t===0),'Время должно возрастать от 0');prev=f.t;
 req(list(f.s,d.segments.length)&&f.s.every(v=>list(v,6)&&pos(v.slice(0,3))&&pos(v.slice(3))),'Некорректные координаты звеньев');
 req(f.r&&pos(f.r.c)&&pos(f.r.g)&&quat(f.r.q)&&vec(f.r.v,3,-1000,1000),'Некорректное состояние ракетки');
 req(f.ball===null||(f.ball&&pos(f.ball.p)&&(f.ball.q===null||quat(f.ball.q))&&(f.ball.v===null||vec(f.ball.v,3,-1000,1000))&&(f.ball.omega===null||vec(f.ball.omega,3,-100000,100000))),'Некорректное состояние мяча');
 req(list(f.support,2)&&f.support.every(v=>v===null||(v&&pos(v.p)&&typeof v.planted==='boolean')),'Некорректная опора');}
 req(Array.isArray(d.phases)&&d.phases.length>0&&d.phases.length<=40,'Нет фаз');let end=0;
 for(const p of d.phases){req(list(p,4)&&p[0]===end&&finite(p[1],p[0],prev)&&p[1]>p[0]&&str(p[2])&&str(p[3],500),'Фазы должны непрерывно покрывать время');end=p[1]}req(end===prev,'Фазы не покрывают запись');
 req(Array.isArray(d.events)&&d.events.length<=100,'Некорректные события');let eventIds=new Set();for(const e of d.events){req(e&&str(e.id,50)&&!eventIds.has(e.id)&&str(e.kind,50)&&finite(e.t,0,prev)&&(e.position===null||pos(e.position))&&str(e.note,500),'Некорректное событие');eventIds.add(e.id)}
 return d;
}
function parse(text){req(typeof text==='string'&&text.length<=maxBytes,'Слишком большой файл');return validate(JSON.parse(text))}
function reader(d){validate(d);const frames=d.frames,duration=frames.at(-1).t,phases=d.phases,events=d.events,impact=events.find(e=>e.kind==='contact')?.t??null,point=p=>mul(p,quant);
 function pair(t){t=clamp(t,0,duration);let l=0,h=frames.length-1;while(h-l>1){let m=(l+h)>>1;if(frames[m].t<=t)l=m;else h=m}if(t===frames[l].t)return [frames[l],frames[l],0];if(t===frames[h].t)return [frames[h],frames[h],0];return [frames[l],frames[h],(t-frames[l].t)/(frames[h].t-frames[l].t)]}
 function phaseIndex(t){return Math.max(0,phases.findIndex((p,i)=>t>=p[0]&&(t<p[1]||i===phases.length-1)))}
 function pose(t){const [a,b,u]=pair(t),lerpP=(x,y)=>point(lerp(x,y,u));let seg=d.segments.map((v,i)=>({id:v.id,r1:v.radii[0],r2:v.radii[1],color:v.color,a:lerpP(a.s[i].slice(0,3),b.s[i].slice(0,3)),b:lerpP(a.s[i].slice(3),b.s[i].slice(3))}));
 let racket={center:lerpP(a.r.c,b.r.c),grip:lerpP(a.r.g,b.r.g),mat:qmatrix(slerp(a.r.q,b.r.q,u)),velocity:lerp(a.r.v,b.r.v,u)};
 let ball=a.ball&&b.ball?{p:lerpP(a.ball.p,b.ball.p)}:a===b&&a.ball?{p:point(a.ball.p)}:null;
 let support={};['R','L'].forEach((side,i)=>{let x=a.support[i],y=b.support[i];support[side]=x?{planted:x.planted,ankle:y?lerpP(x.p,y.p):point(x.p)}:null});
 return {seg,racket,ball,support,phase:phaseIndex(t)};
 }
 return {duration,phases,events,impact,geometry:d.geometry,provenance:d.provenance,title:d.title,pose,phaseIndex,speed:t=>norm(pose(t).racket.velocity),samples:frames.map(f=>({t:f.t,p:point(f.r.c),s:norm(f.r.v)})),contact:events.find(e=>e.kind==='contact'&&e.position)?.position?.map(v=>v*quant)??null,
 step:(t,dir)=>dir>0?(frames.find(f=>f.t>t+1e-8)?.t??duration):([...frames].reverse().find(f=>f.t<t-1e-8)?.t??0)};
}
return {parse,validate,reader,matrixQuaternion,qmatrix,slerp,add,sub,mul,dot,cross,norm,unit,clamp,apply,maxBytes};
});
