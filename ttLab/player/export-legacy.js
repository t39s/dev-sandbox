const fs=require('node:fs'),m=require('./legacy-model.js'),c=require('./contract.js');
const rnd=x=>Math.round(x*1e6)/1e6,pos=p=>p.map(x=>Math.round(x*10000)),vec=p=>p.map(rnd);
function make(scale=1,shift=0,skip=1){
 const orig=m.pose(m.impact),contact=m.add(orig.racket.center,m.mul(m.apply(orig.racket.mat,[0,0,1]),.025)),move=p=>pos(m.add(p,[shift,0,0]));
 const d={schema:'ttlab.motion/1',title:scale===1?'0.1.0 — исходная гипотеза':'Контрольный набор — медленнее и на 12 см правее',provenance:{kind:scale===1?'synthetic':'derived',source:'ttLab topspin 0.1.0 / commit 13caaa9a',note:scale===1?'Исходное неверное движение и иллюстративный мяч; не измерения.':'Тест преобразования исходной записи. Не новая физическая модель.',uncertaintyM:null},coordinates:'RH_X-right_Y-up_Z-table',positionUnit:'0.1mm',timeUnit:'s',interpolation:'linear+slerp+step',geometry:{ballRadius:.02,racketRadii:[.075,.086],table:{bounds:[-.7625,.7625,.48,1.85],height:.76,netHeight:.1525,netZ:1.85}},segments:m.pose(0).seg.map(s=>({id:s.id,radii:[s.r1,s.r2],color:s.color})),phases:m.phases.map(p=>[rnd(p[0]*scale),rnd(p[1]*scale),p[2],p[3]]),events:[{id:'illustrative-contact',kind:'contact',t:rnd(m.impact*scale),position:move(contact),note:'Условный маркер, не результат модели соударения.'}],frames:[]};
 for(let i=0;i<=280;i++){if(i%skip&&i!==171&&i!==280)continue;let t=i/100,p=m.pose(t),dt=t-m.impact,ball=Math.abs(dt)<.45?(dt<=0?m.add(contact,[.22*dt,dt*(-.2),-2.5*dt]):m.add(contact,[-.35*dt,.25*dt-1.6*dt*dt,3*dt])):null;
 d.frames.push({t:rnd(t*scale),s:p.seg.map(s=>[...move(s.a),...move(s.b)]),r:{c:move(p.racket.center),g:move(p.racket.grip),q:vec(c.matrixQuaternion(p.racket.mat)),v:vec(m.mul(m.velocity(t),1/scale))},ball:ball?{p:move(ball),q:null,v:null,omega:null}:null,support:['R','L'].map(side=>({p:move(p.support[side].ankle),planted:p.support[side].planted}))});
 }return c.validate(d);
}
if(require.main===module){fs.writeFileSync(__dirname+'/legacy.json',JSON.stringify(make())+'\n');fs.writeFileSync(__dirname+'/control.json',JSON.stringify(make(1.5,.12,2))+'\n')}
module.exports=make;
