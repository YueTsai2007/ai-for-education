// Optional companions to CourseTimeline. The author owns correspondence and physics.
globalThis.CourseSceneTools = (() => {
  const unit = (t) => {
    if (!Number.isFinite(t)) throw TypeError("finite progress required");
    return Math.min(1, Math.max(0, t));
  };
  function path(line, dot, t) {
    const len = line.getTotalLength();
    if (!Number.isFinite(len) || len <= 0) throw RangeError("empty path");
    const p = line.getPointAtLength(len * unit(t));
    dot.setAttribute("cx", p.x);
    dot.setAttribute("cy", p.y);
  }
  function camera(svg, from, to, t) {
    if (
      ![from, to].every(
        (a) =>
          Array.isArray(a) &&
          a.length === 4 &&
          Array.from(a).every(Number.isFinite) &&
          a[2] > 0 &&
          a[3] > 0,
      )
    )
      throw TypeError("invalid viewBox");
    const u = unit(t);
    svg.setAttribute(
      "viewBox",
      from.map((v, i) => v * (1 - u) + to[i] * u).join(" "),
    );
  }
  // One stage owns permanent nodes. Each step changes only the view or the selected
  // topology. Never crossfade two mutually exclusive circuit states.
  function switchAt(before, after, t, threshold = 0.5) {
    const right = unit(t) >= unit(threshold);
    for (const [node, shown] of [
      [before, !right],
      [after, right],
    ]) {
      node.style.display = shown ? "" : "none";
      node.setAttribute("aria-hidden", String(!shown));
    }
  }
  // Coordinates refer to the same SVG parent space. A removed term can converge
  // to another anchor; the complete semantic equation lives outside this visual layer.
  function terms(entries) {
    const used = new Set();
    for (const { node, from, to } of entries) {
      if (
        !node ||
        used.has(node) ||
        ![from, to].every(
          (a) =>
            Array.isArray(a) &&
            a.length === 3 &&
            Array.from(a).every(Number.isFinite) &&
            a[2] >= 0 &&
            a[2] <= 1,
        )
      )
        throw TypeError("one [x,y,opacity] pair per node");
      used.add(node);
    }
    return (t) => {
      const u = unit(t);
      for (const { node, from, to } of entries) {
        const [x, y, o] = from.map((v, i) => v * (1 - u) + to[i] * u);
        node.setAttribute("transform", "translate(" + x + " " + y + ")");
        node.setAttribute("opacity", o);
      }
    };
  }
  // Keep the actual node, focus and listeners when a chapter changes its narration.
  function handoff(node, slot, ms = 360) {
    if (!node || !slot || node.contains(slot))
      throw TypeError("invalid destination");
    const a = node.getBoundingClientRect(),
      focus = node.contains(document.activeElement)
        ? document.activeElement
        : null;
    handoffs.get(node)?.cancel();
    slot.append(node);
    focus?.focus({ preventScroll: true });
    const b = node.getBoundingClientRect();
    if (
      !node.animate ||
      !a.width ||
      !b.width ||
      !a.height ||
      !b.height ||
      matchMedia("(prefers-reduced-motion: reduce)").matches
    )
      return;
    const animation = node.animate(
      [
        {
          transformOrigin: "0 0",
          transform:
            "translate(" +
            (a.x - b.x) +
            "px," +
            (a.y - b.y) +
            "px) scale(" +
            a.width / b.width +
            "," +
            a.height / b.height +
            ")",
        },
        { transformOrigin: "0 0", transform: "none" },
      ],
      { duration: ms, easing: "cubic-bezier(.22,.72,.2,1)" },
    );
    handoffs.set(node, animation);
  }
  const handoffs = new WeakMap();
  return Object.freeze({ path, camera, switchAt, terms, handoff });
})();
