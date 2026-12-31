// A scene owns its model. All controls render one snapshot.
function lab({
  controls,
  render,
  mount,
  frame = 0,
  continuous = false,
  target = "[data-lab]",
}) {
  const box = $(target),
    fields = box.querySelector(".fields"),
    svg = box.querySelector("svg");
  let timer = null,
    baseline = null,
    baselineState = null;
  const state = controls.map((c) => c[4]);
  const inputs = controls.map(([name, min, max, step, value], i) => {
    const label = document.createElement("label"),
      input = document.createElement("input"),
      text = document.createElement("span");
    const valueLabel = document.createElement("b");
    text.textContent = name;
    label.append(text, valueLabel, input);
    fields.append(label);
    Object.assign(input, { type: "range", min, max, step, value });
    input.onpointerdown = stop;
    input.onkeydown = stop;
    input.oninput = () => {
      const val = input.valueAsNumber;
      stop();
      state[i] = val;
      draw();
    };
    return { input, valueLabel, name };
  });
  function draw() {
    inputs.forEach(({ input, valueLabel }, i) => {
      if (continuous && i === frame)
        input.step = timer !== null ? "any" : controls[i][3];
      input.value = state[i];
      valueLabel.textContent = Number(state[i].toFixed(3));
    });
    const result = render(...state, baselineState);
    svg.innerHTML = result.scene;
    box.querySelector("output").textContent = result.readout;
    box.querySelector(".saved").textContent = baseline
      ? "对照组 · " + baseline
      : "";
    box.dataset.values = JSON.stringify(result.values);
    box.dataset.hasBaseline = baselineState ? "1" : "";
  }
  const play = box.querySelector(".play");
  function stop() {
    cancelAnimationFrame(timer);
    const active = timer !== null;
    timer = null;
    if (active && continuous) {
      const [, lo, hi, step] = controls[frame];
      state[frame] = +Math.min(
        hi,
        lo + Math.round((state[frame] - lo) / step) * step,
      ).toFixed(8);
      draw();
    }
    play.textContent = "播放";
  }
  function move(d) {
    const [, min, max, step] = controls[frame];
    state[frame] = +Math.min(
      max,
      Math.max(min, state[frame] + d * step),
    ).toFixed(8);
    draw();
    if (state[frame] >= max) stop();
  }
  play.onclick = () => {
    if (timer) {
      stop();
      return;
    }
    if (state[frame] >= controls[frame][2]) state[frame] = controls[frame][1];
    let last = performance.now(),
      carry = 0;
    const tick = (now) => {
      if (timer === null) return;
      const delta = Math.min(250, now - last);
      last = now;
      const speed = Number(box.querySelector("select").value);
      const [, , max, step] = controls[frame];
      // Continuous rendering is opt-in. Discrete domains still advance by whole ticks.
      if (continuous) {
        state[frame] = Math.min(
          max,
          state[frame] + (step * speed * delta) / 180,
        );
        draw();
      } else {
        carry += (speed * delta) / 180;
        if (carry >= 1) {
          move(Math.floor(carry));
          carry %= 1;
        }
      }
      if (state[frame] >= max) stop();
      else timer = requestAnimationFrame(tick);
    };
    timer = requestAnimationFrame(tick);
    play.textContent = "暂停";
  };
  box.querySelector(".back").onclick = () => {
    stop();
    move(-1);
  };
  box.querySelector(".step").onclick = () => {
    stop();
    move(1);
  };
  box.querySelector(".save").onclick = () => {
    baselineState = [...state];
    baseline =
      inputs.map((o) => o.name + " " + o.valueLabel.textContent).join("，") +
      " → " +
      box.querySelector("output").textContent;
    draw();
  };
  box.querySelector(".reset").onclick = () => {
    stop();
    controls.forEach((c, i) => (state[i] = c[4]));
    baseline = null;
    baselineState = null;
    draw();
  };
  // Controls and SVG gestures share the same clamping and redraw path.
  if (mount)
    mount({
      svg,
      box,
      set(i, value) {
        if (!Number.isFinite(value)) return;
        stop();
        const [, min, max, delta] = controls[i];
        state[i] = +Math.min(
          max,
          Math.max(min, min + Math.round((value - min) / delta) * delta),
        ).toFixed(8);
        draw();
      },
      read: (i) => state[i],
      drag(callback) {
        svg.style.touchAction = "none";
        svg.style.cursor = "crosshair";
        const update = (e) => {
          const pt = new DOMPoint(e.clientX, e.clientY).matrixTransform(
            svg.getScreenCTM().inverse(),
          );
          callback(pt.x, pt.y);
        };
        svg.onpointerdown = (e) => {
          if (e.isPrimary && e.button === 0) {
            svg.setPointerCapture(e.pointerId);
            update(e);
          }
        };
        svg.onpointermove = (e) => {
          if (svg.hasPointerCapture(e.pointerId)) update(e);
        };
      },
    });
  document.addEventListener("coursechange", stop);
  document.addEventListener("visibilitychange", stop);
  draw();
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
