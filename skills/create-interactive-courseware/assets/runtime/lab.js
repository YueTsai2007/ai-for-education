// A scene owns its model. All controls render one snapshot.
function lab({
  controls,
  render, // legacy: return a trusted SVG string, readout and values
  mount, // legacy: wire controls/gestures once
  scene, // optional: mount(context) -> { update(snapshot), dispose? }
  frame = 0,
  continuous = false,
  target = "[data-lab]",
}) {
  const box = $(target), fields = box.querySelector(".fields"),
    svg = box.querySelector("svg"), play = box.querySelector(".play"),
    output = box.querySelector("output"), saved = box.querySelector(".saved"),
    state = controls.map((c) => c[4]), cleanups = [],
    reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
  if (scene ? (typeof scene.mount !== "function" || render || mount) : typeof render !== "function")
    throw new TypeError("Use either scene.mount or legacy render / mount");
  let timer = null, queued = null, baseline = null, baselineState = null,
    painter = null, disposed = false;
  function listen(node, type, fn, opts) {
    node.addEventListener(type, fn, opts);
    cleanups.push(() => node.removeEventListener(type, fn, opts));
  }
  function getSnapshot() {
    return Object.freeze({
      params: Object.freeze([...state]),
      baseline: baselineState ? Object.freeze([...baselineState]) : null,
      baselineLabel: baseline,
      playing: timer !== null, reducedMotion: reduced.matches,
    });
  }
  const inputs = controls.map(([name, min, max, step, value], i) => {
    const label = document.createElement("label"), input = document.createElement("input"),
      text = document.createElement("span"), valueLabel = document.createElement("b");
    text.textContent = name;
    label.append(text, valueLabel, input);
    fields.append(label);
    Object.assign(input, { type: "range", min, max, step, value });
    input.setAttribute("aria-label", name);
    listen(input, "pointerdown", pause);
    listen(input, "keydown", pause);
    listen(input, "input", () => set(i, input.valueAsNumber));
    return { input, valueLabel, label, name };
  });
  function draw() {
    if (queued !== null) cancelAnimationFrame(queued);
    queued = null;
    if (disposed || (scene && !painter)) return;
    inputs.forEach(({ input, valueLabel }, i) => {
      if (continuous && i === frame) {
        const [, lo, , step] = controls[i];
        const tick = (state[i] - lo) / step;
        // A stable paused/rehydrated frame may fall between ticks. Keep its readout and
        // thumb in agreement; native manual input still quantizes through set().
        const between = scene && Math.abs(tick - Math.round(tick)) > 1e-8;
        input.step = timer !== null || between ? "any" : step;
      }
      input.value = state[i];
      valueLabel.textContent = Number(state[i].toFixed(3));
    });
    // Only the stateless API replaces SVG. A stable scene owns its nodes from mount to dispose.
    const result = painter ? painter.update(getSnapshot()) : render(...state, baselineState);
    if (!painter) svg.innerHTML = result.scene;
    output.textContent = result.readout;
    saved.textContent = baseline ? "对照组 · " + baseline : "";
    box.dataset.values = JSON.stringify(result.values);
    box.dataset.hasBaseline = baselineState ? "1" : "";
  }
  function requestDraw() {
    if (disposed) return;
    if (!scene) draw(); // legacy render remains synchronous
    else if (queued === null) queued = requestAnimationFrame(draw);
  }
  function cancelPlay() {
    if (timer === null) return false;
    cancelAnimationFrame(timer);
    timer = null;
    if (continuous && !scene) {
      const [, lo, hi, step] = controls[frame];
      state[frame] = +Math.min(hi, lo + Math.round((state[frame]-lo)/step)*step).toFixed(8);
    }
    return true;
  }
  function updateButton() {
    const name = scene && reduced.matches ? "单步" : timer !== null ? "暂停" : "播放";
    play.textContent = name;
    play.setAttribute("aria-label", name);
  }
  function pause() {
    if (disposed) return;
    const active = cancelPlay();
    updateButton();
    if (active || queued !== null) draw();
  }
  function set(i, value) {
    if (disposed || !Number.isInteger(i) || !controls[i] || !Number.isFinite(value)) return;
    if (cancelPlay()) updateButton();
    const [, min, max, step] = controls[i];
    state[i] = +Math.min(max, Math.max(min, min+Math.round((value-min)/step)*step)).toFixed(8);
    requestDraw();
  }
  function move(d) {
    const [, min, max, step] = controls[frame];
    state[frame] = +Math.min(max, Math.max(min, state[frame]+d*step)).toFixed(8);
    if (state[frame] >= max) { cancelPlay(); updateButton(); }
    draw();
  }
  listen(play, "click", () => {
    if (timer !== null) { pause(); return; }
    if (scene && reduced.matches) { move(1); return; }
    if (state[frame] >= controls[frame][2]) state[frame] = controls[frame][1];
    let last = performance.now(), carry = 0;
    const tick = (now) => {
      if (timer === null || disposed) return;
      const delta = Math.min(250, now-last);
      last = now;
      const speed = Number(box.querySelector("select").value);
      const [, , max, step] = controls[frame];
      if (continuous) {
        state[frame] = Math.min(max, state[frame]+(step*speed*delta)/180);
        if (state[frame] >= max) { cancelPlay(); updateButton(); }
        draw();
      } else {
        carry += (speed*delta)/180;
        if (carry >= 1) { move(Math.floor(carry)); carry %= 1; }
      }
      if (timer !== null) timer = requestAnimationFrame(tick);
    };
    timer = requestAnimationFrame(tick);
    updateButton();
    if (scene) draw(); // publish playing=true even before the first tick
  });
  listen(box.querySelector(".back"), "click", () => { pause(); move(-1); });
  listen(box.querySelector(".step"), "click", () => { pause(); move(1); });
  listen(box.querySelector(".save"), "click", () => {
    if (queued !== null) draw(); // same model instant for values and baseline text
    baselineState = [...state];
    baseline = inputs.map(o => o.name+" "+o.valueLabel.textContent).join("，")+" → "+output.textContent;
    draw();
  });
  listen(box.querySelector(".reset"), "click", () => {
    cancelPlay(); updateButton();
    controls.forEach((c,i) => state[i] = c[4]);
    baseline = baselineState = null;
    draw();
  });
  const ctx = {
    // Canvas/HTML scenes need no dummy SVG. Only drag() uses SVG-local coordinates.
    surface: box.querySelector("[data-scene-surface]") || svg, svg, box, set, read: (i) => state[i], listen,
    drag(callback) {
      // A tap chooses a coordinate too. Native labelled ranges remain the keyboard equivalent.
      if (!svg) throw new TypeError("ctx.drag needs an SVG; use ctx.listen for other surfaces");
      const oldTouch = svg.style.touchAction, oldCursor = svg.style.cursor;
      svg.style.touchAction = "none"; svg.style.cursor = "crosshair";
      cleanups.push(() => { svg.style.touchAction = oldTouch; svg.style.cursor = oldCursor; });
      function update(e) {
        const m = svg.getScreenCTM();
        if (!m) return;
        const p = new DOMPoint(e.clientX,e.clientY).matrixTransform(m.inverse());
        callback(p.x,p.y);
      }
      listen(svg, "pointerdown", (e) => {
        if (e.isPrimary && e.button === 0) { svg.setPointerCapture(e.pointerId); update(e); }
      });
      listen(svg, "pointermove", (e) => {
        if (svg.hasPointerCapture(e.pointerId)) update(e);
      });
    },
  };
  if (scene) {
    try { painter = scene.mount(ctx); }
    catch (error) { dispose(); throw error; }
    if (!painter || typeof painter.update !== "function") {
      dispose();
      throw new TypeError("scene.mount must return {update(snapshot), dispose?}");
    }
  } else if (mount) {
    const cleanup = mount(ctx);
    if (typeof cleanup === "function") cleanups.push(cleanup);
  }
  function restore(mark) {
    // Saved snapshots from this instance contain only numbers and explanatory text.
    const valid = a => Array.isArray(a) && a.length === state.length &&
      a.every((n,i) => Number.isFinite(n) && n>=controls[i][1] && n<=controls[i][2]);
    if (disposed || !mark || !valid(mark.params) || !(mark.baseline === null || valid(mark.baseline))) return false;
    cancelPlay(); updateButton();
    state.splice(0,state.length,...mark.params);
    baselineState = mark.baseline ? [...mark.baseline] : null;
    baseline = baselineState ? String(mark.baselineLabel || "") : null;
    draw();
    return true;
  }
  function dispose() {
    if (disposed) return;
    disposed = true;
    cancelPlay();
    if (queued !== null) cancelAnimationFrame(queued);
    queued = null;
    // Let the owner release workers/observers/WebGL resources before clearing its drawing surface.
    try { painter?.dispose?.(); }
    finally {
      cleanups.reverse().forEach(f => f());
      inputs.forEach(({label}) => label.remove());
      if (scene) svg?.replaceChildren();
    }
  }
  listen(document, "coursechange", pause);
  listen(document, "visibilitychange", pause);
  listen(window, "beforeprint", pause);
  if (scene) listen(reduced, "change", () => {
    cancelPlay(); updateButton(); draw();
  });
  updateButton(); draw();
  return Object.freeze({getSnapshot, set, restore, pause, flush: draw, dispose});
}
function plot(fn, xmax, ymin, ymax, label, marker, second, opts = {}) {
  const X = (x) => 54 + (420 * x) / xmax,
    Y = (y) => 218 - (184 * (y - ymin)) / (ymax - ymin),
    fmtTick = (v) => String(Number(v.toFixed(2)));
  function curve(f, color, width = 3, dash = "") {
    const pts = Array.from({ length: 401 }, (_, i) =>
      [X((xmax * i) / 400), Y(f((xmax * i) / 400))].join(","),
    );
    return (
      '<polyline fill="none" stroke="' +
      color +
      '" stroke-width="' +
      width +
      '"' +
      (dash ? ' stroke-dasharray="' + dash + '"' : "") +
      ' points="' +
      pts.join(" ") +
      '"/>'
    );
  }
  const parts = label.split("·").map((s) => s.trim());
  const yLabel = parts[0] || "";
  const xLabel = parts.slice(1).join(" · ");
  let grid = "";
  let ticks = "";
  for (let j = 0; j <= 4; j++) {
    const yVal = ymin + ((ymax - ymin) * j) / 4;
    const py = Y(yVal);
    grid += '<path d="M54 ' + py.toFixed(1) + 'H474" stroke="#dde3ea" fill="none"/>';
    ticks +=
      '<text x="46" y="' +
      (py + 4).toFixed(1) +
      '" text-anchor="end">' +
      fmtTick(yVal) +
      "</text>";
  }
  for (let j = 0; j <= 4; j++) {
    const xVal = (xmax * j) / 4;
    const px = X(xVal);
    if (j > 0)
      grid += '<path d="M' + px.toFixed(1) + ' 34V218" stroke="#eef2f6" fill="none"/>';
    ticks +=
      '<text x="' +
      px.toFixed(1) +
      '" y="236" text-anchor="middle">' +
      fmtTick(xVal) +
      "</text>";
  }
  const zeroAxis =
    ymin <= 0 && ymax >= 0
      ? '<path d="M54 ' + Y(0).toFixed(1) + 'H474" stroke="#64748b" fill="none"/>'
      : "";
  let ref = "";
  if (opts.refY && opts.refY.y >= ymin && opts.refY.y <= ymax) {
    const ry = Y(opts.refY.y);
    const rc = opts.refY.color || "#525866";
    const textY = ry - 6 < 44 ? ry + 15 : ry - 6;
    ref =
      '<path d="M54 ' +
      ry.toFixed(1) +
      'H474" stroke="' +
      rc +
      '" stroke-width="1.3" stroke-dasharray="5 4" fill="none"/>' +
      (opts.refY.text
        ? '<text x="470" y="' +
          textY.toFixed(1) +
          '" text-anchor="end" font-size="12" fill="' +
          rc +
          '">' +
          opts.refY.text +
          "</text>"
        : "");
  }
  const ghost = opts.ghost ? curve(opts.ghost, "#64748b", 2.2, "6 4") : "";
  const ghostPin =
    opts.ghost && opts.ghostMarker != null
      ? '<circle r="5" fill="white" stroke="#64748b" stroke-width="2" cx="' +
        X(opts.ghostMarker).toFixed(1) +
        '" cy="' +
        Y(opts.ghost(opts.ghostMarker)).toFixed(1) +
        '"/>'
      : "";
  return (
    grid +
    '<path d="M54 28V218H474" stroke="#64748b" fill="none"/>' +
    zeroAxis +
    ref +
    '<g font-size="12.5" fill="#525866">' +
    ticks +
    '<text x="54" y="18" font-size="13.5" fill="#111827">' +
    yLabel +
    "</text>" +
    (xLabel
      ? '<text x="264" y="254" text-anchor="middle" font-size="13" fill="#525866">' +
        xLabel +
        "</text>"
      : "") +
    "</g>" +
    ghost +
    (second ? curve(second, "#c2410c", 2.4, "7 4") : "") +
    curve(fn, "#175cd3", 3) +
    ghostPin +
    (marker == null
      ? ""
      : '<circle r="6" fill="#c2410c" stroke="white" stroke-width="2" cx="' +
        X(marker).toFixed(1) +
        '" cy="' +
        Y(fn(marker)).toFixed(1) +
        '"/>')
  );
}
