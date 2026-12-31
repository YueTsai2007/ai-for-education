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
    baseline = null;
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
    const result = render(...state);
    svg.innerHTML = result.scene;
    box.querySelector("output").textContent = result.readout;
    box.querySelector(".saved").textContent = baseline
      ? "对照组 · " + baseline
      : "";
    box.dataset.values = JSON.stringify(result.values);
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
function plot(fn, xmax, ymin, ymax, label, marker, second) {
  const X = (x) => 54 + (420 * x) / xmax,
    Y = (y) => 226 - (194 * (y - ymin)) / (ymax - ymin);
  function curve(f, color) {
    const pts = Array.from({ length: 401 }, (_, i) =>
      [X((xmax * i) / 400), Y(f((xmax * i) / 400))].join(","),
    );
    return (
      '<polyline fill="none" stroke="' +
      color +
      '" stroke-width="3" points="' +
      pts.join(" ") +
      '"/>'
    );
  }
  return (
    '<path d="M54 32H474M54 80.5H474M54 129H474M54 177.5H474" stroke="#e2e8ef" fill="none"/>' +
    '<g font-size="16" fill="#344357"><path d="M54 25V226H474 M54 ' +
    Y(0) +
    'H474" stroke="#758092" fill="none"/>' +
    '<text x="8" y="40">' +
    ymax +
    '</text><text x="6" y="229">' +
    ymin +
    '</text><text x="50" y="250">0</text><text x="440" y="250">' +
    xmax +
    '</text><text x="64" y="19">' +
    label +
    "</text></g>" +
    (second ? curve(second, "#b3420b") : "") +
    curve(fn, "#1551bd") +
    (marker == null
      ? ""
      : '<circle r="6" fill="#b3420b" cx="' +
        X(marker) +
        '" cy="' +
        Y(fn(marker)) +
        '"/>')
  );
}
