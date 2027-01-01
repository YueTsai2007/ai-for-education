// Optional adapter. Supply a local THREE namespace and an owned model.
// Model + camera + slice remain separate. Rebuild a new instance after fallback.
globalThis.CourseSpatial = function ({
  THREE: T,
  canvas,
  model,
  fallback,
  onSlice,
  onView,
}) {
  if (typeof fallback !== "function")
    throw TypeError("a 2D fallback is required");
  let renderer,
    dead = false;
  function fail(reason) {
    canvas.hidden = true;
    fallback(reason);
    return null;
  }
  if (
    !T ||
    !model ||
    !canvas.getContext("webgl2", { alpha: true, antialias: true })
  )
    return fail("webgl2");
  try {
    renderer = new T.WebGLRenderer({ canvas, alpha: true, antialias: true });
  } catch {
    return fail("renderer");
  }
  const scene = new T.Scene(),
    camera = new T.PerspectiveCamera(38, 1, 0.01, 200),
    plane = new T.Plane(new T.Vector3(0, 0, 1), 0);
  const light = new T.DirectionalLight(0xffffff, 2);
  light.position.set(3, 4, 5);
  scene.add(light, new T.HemisphereLight(0xffffff, 0x8994aa, 1.6), model);
  renderer.localClippingEnabled = true;
  const saved = [];
  model.traverse((n) => {
    if (!n.isMesh) return;
    const original = n.material;
    const copy = (m) => {
      const c = m.clone();
      c.clippingPlanes = [plane];
      return c;
    };
    n.material = Array.isArray(original) ? original.map(copy) : copy(original);
    saved.push([n, original]);
  });
  const orbit = { azimuth: 0, elevation: 0.2, distance: 5 },
    pointer = {};
  let slice = 0;
  function render() {
    if (dead) return;
    const w = canvas.clientWidth,
      h = canvas.clientHeight;
    if (!w || !h) return;
    renderer.setPixelRatio(Math.min(devicePixelRatio, 1.75));
    renderer.setSize(w, h, false);
    const { azimuth: a, elevation: e, distance: d } = orbit;
    camera.aspect = w / h;
    camera.position.set(
      d * Math.cos(e) * Math.sin(a),
      d * Math.sin(e),
      d * Math.cos(e) * Math.cos(a),
    );
    camera.lookAt(0, 0, 0);
    camera.updateProjectionMatrix();
    renderer.render(scene, camera);
    onView?.();
  }
  function view(patch) {
    for (const k of Object.keys(patch))
      if (!Object.hasOwn(orbit, k) || !Number.isFinite(patch[k]))
        throw TypeError("invalid camera");
    Object.assign(orbit, patch);
    orbit.elevation = Math.max(-1.56, Math.min(1.56, orbit.elevation));
    orbit.distance = Math.max(0.1, Math.min(80, orbit.distance));
    render();
  }
  function setSlice(z) {
    if (dead) return;
    if (!Number.isFinite(z)) throw TypeError("slice");
    slice = z;
    // Three.Plane uses normal.dot(point) + constant = 0.
    plane.constant = -z;
    render();
    onSlice?.(z);
  }
  function project(node, local) {
    const world = node.localToWorld(local.clone());
    const retained = plane.distanceToPoint(world) >= -1e-8;
    const p = world.project(camera);
    return {
      x: ((p.x + 1) * canvas.clientWidth) / 2,
      y: ((1 - p.y) * canvas.clientHeight) / 2,
      retained,
      inside: Math.max(Math.abs(p.x), Math.abs(p.y), Math.abs(p.z)) <= 1,
    };
  }
  // Fade only explicitly named shells. Restore the authored material flags.
  const shells = new Map();
  function shell(node, opacity) {
    if (dead) return;
    if (
      !saved.some(([n]) => n === node) ||
      !Number.isFinite(opacity) ||
      opacity < 0 ||
      opacity > 1
    )
      throw TypeError("invalid shell");
    for (const m of [node.material].flat()) {
      if (!shells.has(m))
        shells.set(m, {
          opacity: m.opacity,
          transparent: m.transparent,
          depthWrite: m.depthWrite,
        });
      const base = shells.get(m);
      m.opacity = base.opacity * opacity;
      m.transparent = opacity < 1 || base.transparent;
      m.depthWrite = opacity === 1 && base.depthWrite;
      m.needsUpdate = true;
    }
    render();
  }
  const ctl = new AbortController(),
    opts = { signal: ctl.signal };
  canvas.addEventListener(
    "pointerdown",
    (e) => {
      if (e.isPrimary && e.button === 0) {
        canvas.setPointerCapture(e.pointerId);
        Object.assign(pointer, { x: e.clientX, y: e.clientY, ...orbit });
      }
    },
    opts,
  );
  canvas.addEventListener(
    "pointermove",
    (e) => {
      if (canvas.hasPointerCapture(e.pointerId))
        view({
          azimuth: pointer.azimuth + (e.clientX - pointer.x) * 0.012,
          elevation: pointer.elevation + (e.clientY - pointer.y) * 0.012,
        });
    },
    opts,
  );
  const obs = new ResizeObserver(render);
  obs.observe(canvas);
  function dispose() {
    if (dead) return;
    dead = true;
    ctl.abort();
    obs.disconnect();
    for (const [n, m] of saved) {
      for (const copy of [n.material].flat()) copy.dispose();
      n.material = m;
    }
    shells.clear();
    scene.remove(model);
    renderer.dispose();
  }
  canvas.addEventListener(
    "webglcontextlost",
    () => {
      dispose();
      fail("context lost");
    },
    opts,
  );
  setSlice(0);
  return {
    view,
    setSlice,
    shell,
    project,
    render,
    dispose,
    get slice() {
      return slice;
    },
  };
};
