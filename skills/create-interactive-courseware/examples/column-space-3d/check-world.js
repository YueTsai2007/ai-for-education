// Independent algebra & camera oracles, no DOM or packages needed.
const assert=require('node:assert/strict'), L=require('./model');
const dot=(u,v)=>u.reduce((a,k,i)=>a+k*v[i],0);
const minus=(u,v)=>u.map((x,i)=>x-v[i]), near=(a,b)=>assert.ok(Math.abs(a-b)<1e-9,`${a} != ${b}`);
const v=[-1,-2,1], O=[0,0,0];
assert.deepEqual(L.apply(v),O);
for (const t of [-7,-1.5,0,1,4.5]){
  const u=L.input(t);
  assert.deepEqual(L.apply(u),[2,1,1]);
  assert.deepEqual(minus(L.input(t+1),u),v);
}
for(let x=-4;x<=4;x++)for(let y=-3;y<=3;y++){
  const q=[x,y,x-y];
  assert.deepEqual(L.plane(x,y),q);
  assert.deepEqual(L.apply([x,y,0]),q);
  for(const d of [-2,0,2]){
    const b=[x,y,x-y+d], foot=minus(b,[-d/3,d/3,d/3]);
    assert.equal(L.residual(b),d); near(L.residual(foot),0);
    near(Math.hypot(...minus(b,foot)),Math.abs(d)/Math.sqrt(3));
    assert.deepEqual(L.project(b,'top'),L.project(q,'top'));
    assert.deepEqual(L.project(b,'side'),L.project(b,'section'));
  }
}
const steps=[[1,0,0],[0,1,0],[0,0,1]];
for(const [v,k] of Object.entries({top:52,oblique:35,side:44,section:44,source:21})){
  // Recover affine camera rows from its images of the basis vectors.
  const origin=L.project(O,v), ex=steps.map(p=>minus(L.project(p,v),origin));
  const [a,b]=[0,1].map(i=>ex.map(p=>p[i]/k));
  near(dot(a,a),1); near(dot(b,b),1); near(dot(a,b),0);
  const p=[-1.2,3,2.4],s=L.project(p,v);
  near(s[0],origin[0]+k*dot(a,p));near(s[1],origin[1]+k*dot(b,p));
}
console.log('PASS: kernel, fibers, plane, signed residual vs nearest point, five orthonormal camera frames.');
