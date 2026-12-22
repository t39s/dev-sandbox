const assert=require('node:assert/strict'), fs=require('node:fs'), M=require('./contract'), legacy=require('./legacy-model');
const a=M.parse(fs.readFileSync(__dirname+'/legacy.json','utf8')), b=M.parse(fs.readFileSync(__dirname+'/control.json','utf8')), A=M.reader(a), B=M.reader(b);
let maxEndpoint=0,maxRacket=0,maxOrientation=0,maxSpeed=0,maxLength=0;
for(let i=0;i<=2800;i++){
 let t=i/1000,p=A.pose(t),q=legacy.pose(t);
 p.seg.forEach((s,j)=>{for(const k of ['a','b'])maxEndpoint=Math.max(maxEndpoint,M.norm(M.sub(s[k],q.seg[j][k])));maxLength=Math.max(maxLength,Math.abs(M.norm(M.sub(s.a,s.b))-M.norm(M.sub(q.seg[j].a,q.seg[j].b))))});
 maxRacket=Math.max(maxRacket,M.norm(M.sub(p.racket.center,q.racket.center)));maxSpeed=Math.max(maxSpeed,Math.abs(A.speed(t)-legacy.speed(t)));
 p.racket.mat.forEach((r,j)=>r.forEach((v,k)=>maxOrientation=Math.max(maxOrientation,Math.abs(v-q.racket.mat[j][k]))));
 assert.equal(p.phase,q.phase);
}
assert.ok(maxEndpoint<.002&&maxRacket<.002&&maxOrientation<.005&&maxSpeed<.2&&maxLength<.002);
assert.equal(A.duration,2.8);assert.equal(B.duration,4.2);assert.equal(A.impact,1.71);assert.equal(B.impact,2.565);
assert.ok(M.norm(M.sub(B.pose(B.impact).racket.center,M.add(A.pose(A.impact).racket.center,[.12,0,0])))<.0002);
assert.ok(Math.abs(B.speed(B.impact)-A.speed(A.impact)/1.5)<.00001);
assert.equal(A.step(1.71,1),1.72);assert.equal(A.step(1.71,-1),1.7);
for(const f of a.frames){let p=A.pose(f.t);assert.equal(!!p.ball,!!f.ball);if(f.ball)assert.ok(M.norm(M.sub(p.ball.p,f.ball.p.map(v=>v*.0001)))<1e-10)}
const cases=[d=>d.schema='other',d=>d.frames[1].t=0,d=>d.frames[0].s.pop(),d=>d.frames[1].r.q=[0,0,0,0],d=>d.frames[0].r.c=[Infinity,0,0],d=>d.phases[1][0]=.8,d=>d.events[0].t=5,d=>d.coordinates='wrong',d=>d.provenance.kind='unknown',d=>d.segments[0].color='url(x)',d=>d.geometry.table.netZ=-3,d=>d.frames[0].ball={p:[0,0,0]},d=>d.provenance.uncertaintyM=-1];
for(const f of cases){const copy=structuredClone(a);f(copy);assert.throws(()=>M.validate(copy))}
assert.throws(()=>M.parse('not JSON'));assert.throws(()=>M.parse(' '.repeat(M.maxBytes+1)));
console.log(JSON.stringify({status:'PASS',samplesCompared:2801,baselineFrames:a.frames.length,controlFrames:b.frames.length,maxEndpointErrorM:maxEndpoint,maxLengthErrorM:maxLength,maxRacketErrorM:maxRacket,maxOrientationMatrixError:maxOrientation,maxSpeedErrorMps:maxSpeed,invalidCases:cases.length+2},null,2));
