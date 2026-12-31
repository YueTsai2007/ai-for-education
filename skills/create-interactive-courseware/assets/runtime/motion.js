// Shared by standalone and generated decks. The lesson owns the steps and state.
const Presentation = (() => {
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const excluded = [
    "a",
    "button",
    "input",
    "label",
    "select",
    "textarea",
    "summary",
    "form",
    "video",
    "audio",
    "canvas",
    "iframe",
    "svg",
    "nav",
    "dialog",
    "[contenteditable]",
    "[role=button]",
    "[role=slider]",
    "[role=link]",
    "[data-no-advance]",
    "[draggable=true]",
  ].join(",");
  const motions = new WeakMap();
  function ease(el, direction = 1, distance = 16, ms = 315) {
    if (!el) return;
    motions.get(el)?.cancel();
    if (reduced.matches || !el.animate || !el.getClientRects().length) return;
    const animation = el.animate(
      [
        {
          opacity: 0.32,
          transform:
            "translate3d(" +
            direction * Math.min(distance, innerWidth * 0.026) +
            "px,0,0)",
        },
        { opacity: 1, transform: "translate3d(0,0,0)" },
      ],
      { duration: ms, easing: "cubic-bezier(.2,.72,.19,1)" },
    );
    motions.set(el, animation);
  }
  function bind({ area, enabled, move }) {
    let down = null;
    const editingSelector =
      "input:not([type=button]):not([type=submit]):not([type=reset]):not([type=checkbox]):not([type=radio]):not([type=range]),select,textarea,[contenteditable]";
    const selected = () => !window.getSelection()?.isCollapsed;
    const blocked = (e) =>
      e.defaultPrevented ||
      e.altKey ||
      e.ctrlKey ||
      e.metaKey ||
      e.shiftKey ||
      e.target.closest(excluded);
    document.addEventListener(
      "pointerdown",
      (e) => {
        const active = document.activeElement;
        const blurringField =
          active &&
          active.closest(editingSelector) &&
          !active.contains(e.target);
        down =
          e.isPrimary &&
          e.button === 0 &&
          !blurringField &&
          !blocked(e) &&
          !selected() &&
          area.contains(e.target)
            ? {
                x: e.clientX,
                y: e.clientY,
                at: performance.now(),
                id: e.pointerId,
              }
            : null;
      },
      true,
    );
    document.addEventListener(
      "pointermove",
      (e) => {
        if (
          down &&
          (down.id !== e.pointerId ||
            Math.hypot(e.clientX - down.x, e.clientY - down.y) > 7)
        )
          down = null;
      },
      true,
    );
    for (const type of [
      "pointercancel",
      "dragstart",
      "scroll",
      "contextmenu",
    ]) {
      document.addEventListener(
        type,
        () => {
          down = null;
        },
        true,
      );
    }
    document.addEventListener("click", (e) => {
      const start = down;
      down = null;
      if (
        !start ||
        !enabled() ||
        e.detail !== 1 ||
        e.button !== 0 ||
        blocked(e) ||
        selected() ||
        !area.contains(e.target) ||
        performance.now() - start.at > 650 ||
        Math.hypot(e.clientX - start.x, e.clientY - start.y) > 7
      )
        return;
      move(1);
    });
    document.addEventListener("keydown", (e) => {
      if (
        !enabled() ||
        e.repeat ||
        e.altKey ||
        e.metaKey ||
        e.ctrlKey ||
        e.shiftKey ||
        e.defaultPrevented ||
        e.isComposing ||
        selected() ||
        e.target.closest(
          "input,select,textarea,[contenteditable],video,audio,[role=slider]",
        )
      )
        return;
      if (e.key === " " && e.target.closest(excluded)) return;
      const dir = ["ArrowRight", "PageDown", " "].includes(e.key)
        ? 1
        : ["ArrowLeft", "PageUp"].includes(e.key)
          ? -1
          : 0;
      if (dir) {
        e.preventDefault();
        move(dir);
      }
    });
  }
  return { bind, ease, reduced };
})();
