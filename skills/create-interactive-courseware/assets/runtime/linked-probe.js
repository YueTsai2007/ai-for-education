// Optional; include once as a trusted inline script before scene code.
// Keeps model, sampling position and presentation separate. No DOM or render engine.
(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.CourseProbe = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";
  // Snapshots carry small, flat records. Large datasets stay in the author's sampler.
  function record(obj, name) {
    if (!obj || Object.prototype.toString.call(obj) !== "[object Object]")
      throw new TypeError(name + " must be a record");
    const entries = Object.entries(obj);
    for (const [, v] of entries) {
      if (!(v === null || typeof v === "string" || typeof v === "boolean" || Number.isFinite(v)))
        throw new TypeError(name + ": use finite scalars or null for missing data");
    }
    return Object.freeze(Object.fromEntries(entries));
  }
  function create({objects, initial, sample}) {
    if (typeof sample !== "function") throw new TypeError("Missing sample function");
    const registry = new Map(Object.entries(objects).map(([id, raw]) => {
      const evidence = record(raw, "evidence");
      for (const key of ["source", "kind", "frame", "unit"])
        if (typeof evidence[key] !== "string" || !evidence[key].trim())
          throw new TypeError("Missing " + key + " in " + id);
      return [id, evidence];
    }));
    function make(id, model, probe, view) {
      if (!registry.has(id)) throw new RangeError("Unknown object: " + id);
      const s = {object:id, evidence:registry.get(id), model:record(model, "model"),
        probe:record(probe, "probe"), view:record(view, "view")};
      // Neither camera state nor display pixels can enter a scientific result here.
      const reading = sample(s.object, s.model, s.probe, s.evidence);
      return Object.freeze({...s, reading:record(reading, "reading")});
    }
    const listeners = new Set();
    let busy = false;
    function isolated(action) {
      // Reject feedback before sampling or changing state. A renderer observing S
      // must never see get() return a newer snapshot before another renderer sees S.
      if (busy) throw new Error("CourseProbe: re-entrant state update or subscription");
      busy = true;
      try { return action(); }
      finally { busy = false; }
    }
    let snapshot = isolated(() => make(initial.object, initial.model, initial.probe, initial.view));
    function publish(next) {
      snapshot = next;
      const failures = [];
      for (const entry of listeners) {
        try { entry.fn(next); }
        catch (error) { failures.push(error); }
      }
      // State IS committed, so don't roll it back after some views have drawn it.
      if (failures.length)
        throw new AggregateError(failures, "CourseProbe: state committed; subscriber failed");
      return next;
    }
    return Object.freeze({
      get:() => snapshot,
      setModel(patch) { return isolated(() => { const s = snapshot;
        return publish(make(s.object, {...s.model,...record(patch,"model")}, s.probe, s.view)); }); },
      setProbe(patch) { return isolated(() => { const s = snapshot;
        return publish(make(s.object, s.model, {...s.probe,...record(patch,"probe")}, s.view)); }); },
      setView(patch) { return isolated(() => { const s = snapshot;
        return publish(Object.freeze({...s, view:record({...s.view,...record(patch,"view")}, "view")})); }); },
      // Never carry probe coordinates across unrelated objects or coordinate frames.
      select({object, model, probe, view}) { return isolated(() => publish(make(object, model, probe, view))); },
      subscribe(fn) {
        if (typeof fn !== "function") throw new TypeError("Listener must be a function");
        return isolated(() => {
          fn(snapshot);
          const entry = {fn};
          listeners.add(entry);
          return () => listeners.delete(entry);
        });
      },
    });
  }
  return Object.freeze({create});
});
