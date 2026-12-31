// Integration fixture only: one point and its coordinate; no prescribed course design.
window.sceneStats = { mounts: 0, updates: 0, disposals: 0, pings: 0 };
const stats = window.sceneStats;
window.probe = lab({
  target: "[data-stable]", controls: [["位置 / 格", 0, 10, 1, 2]],
  scene: { mount({ svg, box, set, read, drag, listen }) {
    stats.mounts++;
    const dot = document.createElementNS(svg.namespaceURI, "circle");
    dot.id = "moving-dot";
    dot.setAttribute("tabindex", "0");
    dot.setAttribute("role", "img");
    dot.setAttribute("aria-label", "标记点");
    dot.setAttribute("cy", 20);
    dot.setAttribute("r", 5);
    svg.append(dot);
    listen(document, "scene-ping", () => stats.pings++);
    listen(box.querySelector(".nudge"), "click", () => set(0, read(0) + 1));
    drag(x => set(0, (x - 10) / 10)); // alternative: native range and .nudge
    return {
      update({params: [x], baseline, reducedMotion, playing}) {
        stats.updates++;
        dot.setAttribute("cx", 10 + 10 * x);
        box.dataset.reduced = String(reducedMotion);
        box.dataset.playing = String(playing);
        return {readout: "位置 " + x + " 格", values: [x, x - (baseline?.[0] ?? x)]};
      },
      dispose() { stats.disposals++; },
    };
  }},
});
window.legacyProbe = lab({
  target: "[data-legacy]", controls: [["数量", 0, 5, 1, 1]],
  render(n) {
    return {scene: '<text x="8" y="20">' + n + '</text>', readout: String(n), values: [n]};
  },
});

const textProbe = lab({
  target: "[data-text-surface]", controls: [["数量", 0, 3, 1, 1]],
  scene: { mount({surface, svg}) {
    if (svg) throw new Error("HTML fixture needs no SVG");
    return { update({params: [x]}) {
      surface.textContent = "◆".repeat(x);
      return {readout: String(x), values: [x]};
    }, dispose() { surface.textContent = ""; } };
  }},
});
// Both the actual browser and the optional DOM-level test run these assertions.
window.checkScene = async () => {
  const check = (value, name) => { if (!value) throw new Error(name); };
  const tick = () => new Promise(resolve => requestAnimationFrame(resolve));
  const holder = document.querySelector("[data-stable]");
  const dot = holder.querySelector("circle"), values = () => JSON.parse(holder.dataset.values);
  const control = window.probe;
  dot.focus();
  check(document.activeElement === dot, "focus before update");
  const before = stats.updates;
  for (const n of [4, 5, 7]) control.set(0, n);
  check(stats.updates === before && control.getSnapshot().params[0] === 7, "synchronous state, deferred visual");
  await tick();
  check(stats.updates === before+1 && values()[0] === 7 && dot.getAttribute("cx") === "80", "one coalesced draw");
  check(stats.mounts === 1 && dot === holder.querySelector("circle") && document.activeElement === dot,
    "semantic node identity and focus survive update");
  control.set(0, 8); holder.querySelector(".save").click();
  const checkpoint = control.getSnapshot();
  check(Object.isFrozen(checkpoint) && Object.isFrozen(checkpoint.params) && Object.isFrozen(checkpoint.baseline),
    "immutable comparison snapshot");
  holder.querySelector(".back").click();
  check(values()[0] === 7 && values()[1] === -1, "comparison after backward step");
  holder.querySelector(".step").click();
  check(values()[1] === 0, "reversible forward step");
  holder.querySelector(".reset").click();
  check(values()[0] === 2 && !holder.dataset.hasBaseline, "reset");
  check(control.restore(checkpoint) && values()[0] === 8 && values()[1] === 0 &&
    holder.querySelector(".saved").textContent.includes("8 格") && holder.dataset.playing === "false",
    "restore original display and comparison paused");
  check(!control.restore({params:[Infinity],baseline:null}), "invalid checkpoint is rejected");
  holder.querySelector(".nudge").click();
  await tick();
  check(values()[0] === 9, "click alternative without dragging");
  holder.querySelector(".reset").click();
  const media = matchMedia("(prefers-reduced-motion: reduce)");
  holder.querySelector(".play").click();
  check(media.matches ? values()[0] === 3 && !control.getSnapshot().playing : control.getSnapshot().playing,
    "reduced motion is manual; ordinary playback starts on request");
  document.dispatchEvent(new Event("coursechange"));
  check(!control.getSnapshot().playing && holder.dataset.playing === "false", "navigation pauses");
  const old = document.querySelector("[data-legacy]");
  const legacyInput = old.querySelector("input");
  legacyInput.value = 4; legacyInput.dispatchEvent(new Event("input"));
  check(old.querySelector("svg text").textContent === "4" && JSON.parse(old.dataset.values)[0] === 4, "legacy render synchronous");
  textProbe.set(0, 3);
  textProbe.flush();
  const textSurface = document.querySelector("[data-scene-surface]");
  check(textSurface.textContent === "◆◆◆", "stable sketch can use a non-SVG surface");
  textProbe.dispose();
  check(!textSurface.textContent, "custom surface disposed");
  return true;
};
window.checkSceneDisposal = async () => {
  const holder = document.querySelector("[data-stable]");
  const before = stats.updates;
  document.dispatchEvent(new Event("scene-ping"));
  if(stats.pings !== 1) throw new Error("expected mounted event");
  probe.set(0,4); // pending repaint must not survive disposal
  probe.dispose(); probe.dispose();
  document.dispatchEvent(new Event("scene-ping"));
  holder.querySelector(".play").click();
  await new Promise(resolve => requestAnimationFrame(resolve));
  if (stats.disposals !== 1 || stats.updates !== before || stats.pings !== 1 || holder.querySelector("circle,input"))
    throw new Error("disposed scene still owns a frame, event listener, or DOM");
  return true;
};
