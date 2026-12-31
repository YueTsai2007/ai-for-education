// Optional scoped mappings. Do not insert keyboard targets inside aria-hidden
// KaTeX visual trees: a native companion button supplies the keyboard equivalent.
(() => {
  const markers = "button[data-math-term],[data-math-object],[data-course-hit],[data-math-status]";
  for (const scope of document.querySelectorAll("[data-math-links]")) {
    const sameScope = n => n.closest("[data-math-links]") === scope;
    const own = selector => [...scope.querySelectorAll(selector)].filter(sameScope);
    const has = (node, key) => (node.dataset.mathObject || "").split(/\s+/).includes(key);
    let selected = null;

    // Query the live scene, not the pre-model DOM. The model can mount new
    // objects or replace SVG children without changing the selected term.
    function sync() {
      const controls = own("button[data-math-term]");
      const primary = controls.find(b => b.dataset.mathTerm === selected);
      for (const b of controls) {
        b.setAttribute("type", "button");
        b.setAttribute("aria-pressed", String(!!selected && b.dataset.mathTerm === selected));
      }
      for (const obj of own("[data-math-object]"))
        obj.classList.toggle("course-math-active", !!selected && has(obj, selected));
      for (const part of own("[data-course-hit]")) {
        part.setAttribute("data-no-advance", "");
        part.classList.toggle("course-math-active", part.dataset.courseHit === selected);
      }
      const description = primary ?
        (primary.dataset.description || primary.textContent.trim()) : "";
      for (const msg of own("[data-math-status]"))
        if (msg.textContent !== description) msg.textContent = description;
    }
    scope.addEventListener("click", e => {
      const hit = e.target.closest?.("button[data-math-term],[data-course-hit]");
      if (!hit || !sameScope(hit)) return;
      const key = hit.dataset.mathTerm || hit.dataset.courseHit;
      if (!key || !own("button[data-math-term]").some(b => b.dataset.mathTerm === key)) return;
      e.preventDefault();
      selected = key === selected ? null : key;
      sync();
    });
    function containsMarker(n) {
      return n.nodeType === 1 && ((n.matches(markers) && sameScope(n)) ||
        [...n.querySelectorAll(markers)].some(sameScope));
    }
    // Only structural changes that add a semantic node (or remove its
    // containing subtree) need a resync. Text/geometry changes each animation
    // frame need no rescan; our own CSS/ARIA updates are not observed.
    new MutationObserver(records => {
      if (records.some(r => {
        if (!sameScope(r.target)) return false;
        if (r.type === "attributes") return true;
        return [...r.addedNodes].some(containsMarker) ||
          [...r.removedNodes].some(n => n.nodeType === 1 &&
            (n.matches(markers) || n.querySelector(markers)));
      })) sync();
    }).observe(scope, {
      childList:true, subtree:true, attributes:true,
      attributeFilter:["data-math-term","data-math-object","data-course-hit","data-math-status"],
    });
    sync();
  }
})();
