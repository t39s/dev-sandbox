/* ttLab • synthetic spatial kinematics, metres, seconds, degrees.
   No DOM, rendering or external dependencies. */
(function(root,factory){const m=factory();if(typeof module!=='undefined')module.exports=m;else root.Kinematics=m;})(globalThis,function(){
'use strict';
const add=(a,b)=>a.map((v,i)=>v+b[i]), sub=(a,b)=>a.map((v,i)=>v-b[i]), mul=(a,s)=>a.map(v=>v*s), dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0), cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]], norm=a=>Math.hypot(...a), unit=a=>mul(a,1/(norm(a)||1)), clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const I=[[1,0,0],[0,1,0],[0,0,1]], apply=(m,v)=>m.map(r=>dot(r,v)), mm=(a,b)=>a.map(r=>b[0].map((_,j)=>r.reduce((n,x,k)=>n+x*b[k][j],0)));
const rad=d=>d*Math.PI/180;
function rot(x,y,z){x=rad(x);y=rad(y);z=rad(z);let a=Math.cos(x),b=Math.sin(x),c=Math.cos(y),d=Math.sin(y),e=Math.cos(z),f=Math.sin(z);return mm([[c,0,d],[0,1,0],[-d,0,c]],mm([[1,0,0],[0,a,-b],[0,b,a]],[[e,-f,0],[f,e,0],[0,0,1]]));}
const phases=[
[0,.32,'Исходная готовность','Обе стопы на опоре; подготовка к входящему мячу.'],
[.32,.78,'Подготовительное перемещение','Правая стопа делает шаг вправо; левая сохраняет контакт.'],
[.78,1.20,'Замах','Таз и грудная клетка поворачиваются вправо; ракетка отводится назад.'],
[1.20,1.36,'Переход к ударному движению','Разворот таза начинается до смены направления ракетки.'],
[1.36,1.70,'Разгон','Повороты и сгибание руки формируют движение ракетки.'],
[1.70,1.72,'Контакт','Окно визуализации; точка контакта в 1,71 с. Не длительность реального соударения.'],
[1.72,1.82,'Сопровождение','Ракетка продолжает движение после условного контакта.'],
[1.82,1.94,'Торможение','Скорость ракетки снижается; звенья меняют движение не синхронно.'],
[1.94,2.80,'Восстановление','Правая стопа возвращается; готовность к следующему удару.']];
const duration=2.8, impact=1.71;
const keys=[0,.32,.50,.78,1.06,1.20,1.30,1.36,1.54,1.71,1.82,1.94,2.10,2.24,2.48,2.8];
// Shape-preserving Hermite, continuous velocity, guards against channel overshoot.
function curve(v,t){t=clamp(t,0,duration);let i=keys.findIndex(x=>x>t)-1;if(i<0){if(t===duration)return v.at(-1);i=0;}const n=v.length,h=k=>keys[k+1]-keys[k],d=k=>(v[k+1]-v[k])/h(k);function m(k){if(k===0||k===n-1)return 0;let a=d(k-1),b=d(k);if(a*b<=0)return 0;let w1=2*h(k)+h(k-1),w2=h(k)+2*h(k-1);return (w1+w2)/(w1/a+w2/b);}
let u=(t-keys[i])/h(i),u2=u*u,u3=u2*u;return (2*u3-3*u2+1)*v[i]+(u3-2*u2+u)*h(i)*m(i)+(-2*u3+3*u2)*v[i+1]+(u3-u2)*h(i)*m(i+1);}
const tracks={
 x:[0,0,.045,.112,.14,.14,.13,.115,.06,-.035,-.055,-.065,-.055,-.035,-.01,0],
 y:[.80,.80,.78,.77,.74,.74,.74,.75,.77,.77,.77,.77,.78,.79,.78,.80],
 z:[-.55,-.55,-.55,-.55,-.56,-.56,-.56,-.55,-.53,-.51,-.51,-.51,-.52,-.53,-.54,-.55],
 yaw:[0,0,5,14,24,29,25,18,1,-20,-28,-30,-24,-14,-4,0],
 lumbarX:[15,15,16,19,21,21,20,19,16,12,8,7,10,13,16,15],
 lumbarY:[0,0,3,7,13,16,16,12,2,-12,-16,-16,-12,-8,-2,0],
 thoraxY:[0,0,3,6,12,14,14,14,9,-7,-13,-17,-15,-9,-3,0],
 rightAb:[30,30,31,43,56,60,61,62,55,43,35,28,30,33,32,30],
 rightFlex:[-20,-20,-12,6,30,37,38,35,12,-40,-65,-78,-57,-35,-22,-20],
 rightTwist:[-10,-10,-15,-25,-30,-34,-35,-34,-24,8,25,32,20,5,-5,-10],
 rightElbow:[76,76,71,55,34,29,28,29,43,72,93,105,96,86,80,76],
 rightWrist:[0,0,2,8,13,15,15,14,8,-8,-14,-16,-12,-6,0,0]
};
const parameters={upperArm:.31,forearm:.265,hand:.115,thigh:.43,shin:.42,hipHalf:.105,footLength:.25,ankleHeight:.085};
function state(t){let r={};for(const k in tracks)r[k]=curve(tracks[k],t);return r;}
function step(t,a,b,c,d){function sm(x){x=clamp(x,0,1);return x*x*(3-2*x)}return t<a?0:t<b?sm((t-a)/(b-a)):t<c?1:t<d?1-sm((t-c)/(d-c)):0;}
function lift(t,a,b){if(t<=a||t>=b)return 0;let u=(t-a)/(b-a);return .065*Math.sin(Math.PI*u)**2;}
const phaseIndex=t=>Math.max(0,phases.findIndex((p,i)=>t>=p[0]&&(t<p[1]||i===8)));
function pose(t){
 t=clamp(t,0,duration);let q=state(t);const seg=[],joint={},frames={};const segment=(id,a,b,r1,r2,color,mat=I)=>{seg.push({id,a,b,r1,r2,color,mat});frames[id]=mat;return b;};
 const root=[q.x,q.y,q.z], P=rot(0,q.yaw,0),L=mm(P,rot(q.lumbarX,q.lumbarY,0)),T=mm(L,rot(0,q.thoraxY,0)); 
 const lower=add(root,apply(P,[0,.09,0])), ribs=add(lower,apply(L,[0,.19,0])), neck=add(ribs,apply(T,[0,.22,0])), headTop=add(neck,apply(T,[0,.235,0]));
 segment('pelvis',root,lower,.145,.135,'shorts',P);segment('lumbar',lower,ribs,.12,.145,'shirt',L);segment('thorax',ribs,neck,.17,.13,'shirt',T);segment('head',neck,headTop,.085,.092,'skin',T);
 joint.pelvis=root;joint.lumbar=lower;joint.thorax=ribs;joint.neck=neck;
 const support={};
 for(const [side,s] of [['R',1],['L',-1]]){
  let hip=add(root,apply(P,[s*parameters.hipHalf,0,0]));
  let stepV=side==='R'?step(t,.32,.78,2.24,2.8):0;
  let footLift=side==='R'?lift(t,.32,.78)+lift(t,2.24,2.8):0;
  let ankle=[s*.215+stepV*.23,parameters.ankleHeight+footLift,-.55+(side==='R'?-.10-.06*stepV:.12)];
  const v=sub(ankle,hip), d=norm(v), A=parameters.thigh,B=parameters.shin;
  // Analytic two-link IK, knee aims towards table. Reject unreachable targets (do not stretch bones).
  if(d>A+B+1e-8||d<Math.abs(A-B)+1e-8)throw Error('Unreachable foot '+side+' '+t+' '+d);
  let u=unit(v),forward=apply(P,[0,0,1]),pole=unit(sub(forward,mul(u,dot(forward,u)))),along=(A*A-B*B+d*d)/(2*d),height=Math.sqrt(Math.max(0,A*A-along*along)),knee=add(add(hip,mul(u,along)),mul(pole,height));
  let toe=add(ankle,[s*.035,-.041,.19]);segment(side+'thigh',hip,knee,.083,.061,'shorts');segment(side+'shin',knee,ankle,.055,.036,'skin');segment(side+'foot',ankle,toe,.055,.048,'shoe');
  joint[side+'hip']=hip;joint[side+'knee']=knee;joint[side+'ankle']=ankle;support[side]={ankle,toe,planted:footLift<1e-9,flex:180-Math.acos(clamp(dot(unit(sub(hip,knee)),unit(sub(ankle,knee))),-1,1))*180/Math.PI};
  const shoulderBase=add(neck,apply(T,[0,-.045,0]));
  const clav=mm(T,rot(0,side==='R'?-.16*q.thoraxY:0,side==='R'?2:0)),shoulder=add(shoulderBase,apply(clav,[s*.19,0,0]));
  segment(side+'clavicle',shoulderBase,shoulder,.055,.066,'shirt',clav);
  const F=mm(clav,side==='R'?rot(q.rightFlex,q.rightTwist,q.rightAb):rot(-27,5,-35));
  const elbow=add(shoulder,apply(F,[0,-parameters.upperArm,0]));
  const U=mm(F,rot(side==='R'?-q.rightElbow:-90,0,0)),wrist=add(elbow,apply(U,[0,-parameters.forearm,0]));
  const W=mm(U,rot(0,side==='R'?q.rightTwist*.45:0,0)),H=mm(W,rot(side==='R'?q.rightWrist:0,0,side==='R'?8:0)),finger=add(wrist,apply(H,[0,-parameters.hand,0]));
  segment(side+'upperArm',shoulder,elbow,.052,.04,'skin',F);segment(side+'forearm',elbow,wrist,.042,.026,'skin',W);segment(side+'hand',wrist,finger,.032,.039,'skin',H);
  joint[side+'shoulder']=shoulder;joint[side+'elbow']=elbow;joint[side+'wrist']=wrist;
  if(side==='R'){const grip=add(wrist,apply(H,[0,-.065,0])),center=add(grip,apply(H,[0,-.145,0]));joint.grip=grip; joint.racket=center;frames.racket=H;}
 }
 return {t,q,seg,joint,frames,support,racket:{center:joint.racket,grip:joint.grip,mat:frames.racket},phase:phaseIndex(t)};
}
function velocity(t){const a=Math.max(0,t-.0005),b=Math.min(duration,t+.0005);return mul(sub(pose(b).racket.center,pose(a).racket.center),1/(b-a));}
function speed(t){return norm(velocity(t));}
return {pose,state,speed,velocity,phaseIndex,phases,duration,impact,parameters,keys,tracks,add,sub,mul,dot,cross,norm,unit,apply,clamp};
});
