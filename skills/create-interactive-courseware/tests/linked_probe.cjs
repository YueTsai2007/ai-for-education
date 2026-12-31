// Offline: node tests/linked_probe.cjs
const assert = require("node:assert/strict");
const {create} = require("../assets/runtime/linked-probe.js");
const f = require("./fixtures/slice-model.js");
let calls = 0;
const p = create({...f, sample(...args) { calls++; return f.sample(...args); }});
const states = [], stop = p.subscribe(s => states.push(s));
assert.equal(p.get().reading.radius, 2);
const close = (a,b) => assert.ok(Math.abs(a-b) < 1e-11, a+" ≠ "+b);
for (const R of [1,2,3]) {
  p.setModel({R});
  // Independent points from angle parameterisation of a circle in the meridional plane.
  for (let deg = -89; deg <= 89; deg++) {
    const a = Math.PI*deg/180;
    const s = p.setProbe({z:R*Math.sin(a)});
    assert.equal(s.reading.state, "circle"); close(s.reading.radius, R*Math.cos(a));
  }
  for (const sign of [-1,1]) {
    close(p.setProbe({z:sign*R/2}).reading.radius, R*Math.sqrt(3)/2);
    assert.deepEqual(p.setProbe({z:sign*R}).reading,{state:"tangent",radius:0});
    assert.deepEqual(p.setProbe({z:sign*(R+0.001)}).reading,{state:"absent",radius:null});
  }
}
const old = p.get(), n = calls;
const angled = p.setView({elevation:67,showOverlay:true});
assert.strictEqual(old.reading, angled.reading); assert.equal(calls, n);
assert.equal(old.view.elevation,30); assert.ok(Object.isFrozen(angled.probe));
assert.ok(Object.isFrozen(angled.evidence)); assert.ok(Object.isFrozen(angled.reading));
for (const action of [() => p.setProbe({z:NaN}), () => p.setModel({R:-1}),
  () => p.select({...f.initial,object:"other"}), () => p.select({object:"sphereA"}),
  () => p.setView({elevation:Infinity})]) {
  assert.throws(action); assert.strictEqual(p.get(), angled);
}
const count=states.length; stop();
p.select(f.initial);
assert.equal(states.length,count); assert.equal(p.get().reading.radius,2);
console.log("Linked probe: 537 independent trigonometric checks; tangent/absent, identity, camera invariance, invalid edits, disposal, OK");

// Negative control: a renderer tries to change state during another renderer's
// publication. Reject before sampling; still deliver the committed snapshot to B.
const re = create(f), traceA=[], traceB=[];
const stopA = re.subscribe(s => {
  traceA.push(s.probe.z); assert.strictEqual(re.get(),s);
  if (s.probe.z===1) re.setProbe({z:2});
});
const stopB = re.subscribe(s => {
  traceB.push(s.probe.z); assert.strictEqual(re.get(),s);
});
assert.throws(() => re.setProbe({z:1}), e =>
  e instanceof AggregateError && /state committed/.test(e.message) &&
  e.errors.length===1 && /re-entrant/.test(e.errors[0].message));
assert.equal(re.get().probe.z,1); assert.deepEqual(traceA,[0,1]); assert.deepEqual(traceB,[0,1]);
stopA(); re.setProbe({z:2}); assert.deepEqual(traceB,[0,1,2]); stopB();

// Guard applies to all mutation methods and subscription, including the initial
// notification and user-supplied samplers. A failed initial call doesn't subscribe.
let attempts=0;
assert.throws(() => re.subscribe(() => {
  attempts++; re.setView({elevation:15});
}), /re-entrant/);
const rejected=()=>[
  () => re.setModel({R:1}), () => re.setProbe({z:-1}), () => re.setView({elevation:75}),
  () => re.select(f.initial), () => re.subscribe(()=>{attempts++}),
];
const stopCheck = re.subscribe(s => {
  for (const action of rejected()) assert.throws(action,/re-entrant/);
  assert.strictEqual(re.get(),s);
});
re.setView({elevation:42});
assert.equal(attempts,1); stopCheck();
let sampling;
sampling = create({...f, sample(...args){
  if (sampling && args[2].z===1) sampling.setView({elevation:67});
  return f.sample(...args);
}});
const start=sampling.get();
assert.throws(()=>sampling.setProbe({z:1}),/re-entrant/);
assert.strictEqual(start,sampling.get());
sampling.setProbe({z:0.5}); assert.equal(sampling.get().probe.z,0.5);

// Subscription cancellation in callback is immediate; same callback can be registered
// independently without one cancellation tearing down another subscriber.
const log=[], duplicate=s=>log.push(s.probe.z);
const unsub1=re.subscribe(duplicate), unsub2=re.subscribe(duplicate);
unsub1(); re.setProbe({z:0}); unsub2();
assert.deepEqual(log,[2,2,0]);
let cancelled, called=0;
const stopCancel=re.subscribe(s=>{if (s.probe.z===1) cancelled();});
cancelled=re.subscribe(()=>{called++;});
re.setProbe({z:1}); assert.equal(called,1); stopCancel();
console.log("Linked probe: re-entry rejected before state changes; later subscribers see committed snapshot; callback/sampler failures and unsubscription recover, OK");
