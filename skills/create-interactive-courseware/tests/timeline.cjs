const assert = require("node:assert/strict");
require("../assets/runtime/timeline.js");
const reduce = new EventTarget(),
  document = new EventTarget(),
  timers = new Map();
let n = 0,
  now = 0,
  v;
const env = {
  matchMedia: () => reduce,
  document,
  performance: { now: () => now },
  requestAnimationFrame: (f) => {
    timers.set(++n, f);
    return n;
  },
  cancelAnimationFrame: (id) => timers.delete(id),
};
function frame(dt) {
  now += dt;
  const calls = [...timers.values()];
  timers.clear();
  calls.forEach((f) => f(now));
}
const frames = [{ x: 1 }, { x: 5 }, { x: 3 }],
  t = CourseTimeline({ env, frames, ms: 100, draw: (a) => (v = a.x) });
frames[1].x = 300;
t.go(2);
frame(50);
t.step(-1);
frame(200);
assert.equal(t.time, 0, "step back from the visible frame during autoplay");
t.step(1);
t.step(1);
frame(200);
assert.equal(t.time, 2, "rapid steps retain both requests");
t.seek(0);
t.step(1);
frame(50);
assert.equal(v, 3);
t.step(-1);
frame(50);
assert.equal(v, 1);
t.go(2);
frame(100);
assert.equal(v, 5);
t.pause();
frame(100);
assert.equal(v, 5);
t.resume();
frame(100);
assert.equal(v, 3);
t.seek(0.25);
assert.equal(v, 2);
t.step(1);
reduce.matches = true;
reduce.dispatchEvent(new Event("change"));
assert.equal(v, 5);
t.go(2);
assert.equal(timers.size, 0);
reduce.matches = false;
t.go(0);
document.hidden = true;
document.dispatchEvent(new Event("visibilitychange"));
assert.equal(t.running, false);
assert.throws(() => t.seek(NaN));
t.resume();
t.dispose();
frame(500);
assert.equal(v, 3);
assert.throws(() =>
  CourseTimeline({ frames: [{ x: 1 }, { x: NaN }], draw: () => {} }),
);
console.log("timeline ok");
