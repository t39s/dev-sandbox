const assert=require('node:assert/strict'), M=require('./model.js');
const near=(x,y,tol=1e-8)=>assert.ok(Math.abs(x-y)<tol, x+' != '+y); let frames=0,maxFlex=0,minFlex=180,maxSpeed=0,maxBoneError=0;
const lengths={thigh:.43,shin:.42,upperArm:.31,forearm:.265,hand:.115,clavicle:.19};
for(let i=0;i<=2800;i++){
 const t=i/1000,p=M.pose(t); assert.equal(p.seg.length,18); assert.equal(new Set(p.seg.map(s=>s.id)).size,18);
 for(const s of p.seg){assert.ok([...s.a,...s.b].every(Number.isFinite));let len=lengths[s.id.slice(1)];if(len){const err=Math.abs(M.norm(M.sub(s.a,s.b))-len);maxBoneError=Math.max(maxBoneError,err);near(err,0);}}
 for(const side of ['R','L']){const f=p.support[side];assert.ok(f.ankle[1]>=.085-1e-10);assert.ok(f.flex>=0&&f.flex<=140);maxFlex=Math.max(maxFlex,f.flex);minFlex=Math.min(minFlex,f.flex);if(f.planted)near(f.ankle[1],.085);
 if(side==='L')f.ankle.forEach((v,j)=>near(v,[-.215,.085,-.43][j]));
 if(side==='R'&&t>=.78&&t<=2.24)f.ankle.forEach((v,j)=>near(v,[.445,.085,-.71][j]));
 }
 for(const r of Object.values(p.frames))for(let j=0;j<3;j++)for(let k=0;k<3;k++)near(M.dot(r[j],r[k]),j===k?1:0);
 near(M.norm(M.sub(p.racket.center,p.racket.grip)),.145);assert.ok(Number.isFinite(M.speed(t)));maxSpeed=Math.max(maxSpeed,M.speed(t));frames++;
}
for(const k of M.keys.slice(1,-1)){const a=M.velocity(k-.0005),b=M.velocity(k+.0005);assert.ok(M.norm(M.sub(a,b))<.35,'velocity discontinuity at '+k);}
M.phases.forEach((p,i)=>{assert.equal(M.phaseIndex((p[0]+p[1])/2),i);if(i)near(p[0],M.phases[i-1][1])});
assert.equal(M.phaseIndex(M.impact),5);assert.equal(M.phaseIndex(M.duration),8);
const a=M.pose(0),b=M.pose(M.duration);a.seg.forEach((s,i)=>s.a.forEach((v,j)=>near(v,b.seg[i].a[j])));
assert.ok(M.speed(1.93)<M.speed(1.83));assert.ok(M.speed(1.6)>M.speed(1.3));
console.log(JSON.stringify({status:'PASS',frames,segments:18,maxBoneError,minKneeFlex:minFlex,maxKneeFlex:maxFlex,maxSpeed,impactSpeed:M.speed(M.impact),phases:9},null,2));
