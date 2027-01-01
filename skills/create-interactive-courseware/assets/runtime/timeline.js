// Deterministic model-time samples. No state is inferred from a previous frame.
(function (root) {
  function timeline({ frames, draw, ms = 650, env = globalThis }) {
    if (
      !Array.isArray(frames) ||
      frames.length < 2 ||
      !Number.isFinite(ms) ||
      ms <= 0 ||
      typeof draw !== "function"
    )
      throw TypeError("timeline configuration");
    const keys = Object.keys(frames[0]),
      end = frames.length - 1;
    if (!keys.length) throw TypeError("empty frame");
    const data = Array.from(frames, (f) => {
      if (
        !f ||
        Object.keys(f).length !== keys.length ||
        keys.some((k) => !Number.isFinite(f[k]))
      )
        throw TypeError("frame mismatch");
      return { ...f };
    });
    const reduce = env.matchMedia("(prefers-reduced-motion: reduce)");
    let pos = 0,
      goal = 0,
      raf = null,
      dead = false,
      epoch = 0;
    function pause() {
      if (raf !== null) env.cancelAnimationFrame(raf);
      raf = null;
      epoch++;
    }
    function show(t) {
      pos = t;
      const lo = Math.min(end - 1, Math.floor(t)),
        u = t - lo;
      const sample = Object.fromEntries(
        keys.map((k) => [k, (1 - u) * data[lo][k] + u * data[lo + 1][k]]),
      );
      draw(Object.freeze(sample), {
        time: t,
        goal,
        end,
        running: raf !== null,
      });
    }
    let stepping = false;
    function go(to, instant = false, singleStep = false) {
      if (dead) return;
      if (!Number.isFinite(to)) throw TypeError("invalid time");
      pause();
      stepping = singleStep;
      goal = Math.max(0, Math.min(end, to));
      if (instant || goal === pos || reduce.matches) {
        show(goal);
        return;
      }
      const id = epoch,
        from = pos,
        start = env.performance.now(),
        duration = ms * Math.abs(goal - from);
      function tick(now) {
        if (epoch !== id) return;
        const u = Math.max(0, Math.min(1, (now - start) / duration));
        raf = u < 1 ? env.requestAnimationFrame(tick) : null;
        show(u === 1 ? goal : from + (goal - from) * u * u * (3 - 2 * u));
      }
      raf = env.requestAnimationFrame(tick);
      show(pos);
    }
    function step(n) {
      if (n !== 1 && n !== -1) throw TypeError("direction");
      const base = raf !== null && stepping ? goal : pos;
      go(n === 1 ? Math.floor(base) + 1 : Math.ceil(base) - 1, false, true);
    }
    function stop() {
      if (!dead) {
        pause();
        show(pos);
      }
    }
    function resume() {
      go(goal);
    }
    function change() {
      if (reduce.matches && raf !== null) go(goal, true);
    }
    function leave() {
      if (env.document.hidden && raf !== null) stop();
    }
    reduce.addEventListener("change", change);
    env.document.addEventListener("visibilitychange", leave);
    env.document.addEventListener("coursechange", stop);
    function dispose() {
      pause();
      dead = true;
      reduce.removeEventListener("change", change);
      env.document.removeEventListener("visibilitychange", leave);
      env.document.removeEventListener("coursechange", stop);
    }
    show(0);
    return {
      go,
      step,
      pause: stop,
      resume,
      seek: (t) => go(t, true),
      dispose,
      get time() {
        return pos;
      },
      get running() {
        return raf !== null;
      },
    };
  }
  root.CourseTimeline = timeline;
})(globalThis);
