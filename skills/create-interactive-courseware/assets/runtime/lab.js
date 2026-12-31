// A scene owns its model. All controls render one snapshot.
function lab({ controls, render, frame = 0, target = "[data-lab]" }) {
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
    label.append(text, input);
    fields.append(label);
    Object.assign(input, { type: "range", min, max, step, value });
    input.oninput = () => {
      state[i] = input.valueAsNumber;
      draw();
    };
    return { input, text, name };
  });
  function draw() {
    inputs.forEach(({ name, input, text }, i) => {
      input.value = state[i];
      text.textContent = name + "　" + state[i];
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
    clearInterval(timer);
    timer = null;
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
    timer = setInterval(
      () => move(1),
      180 / Number(box.querySelector("select").value),
    );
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
      inputs.map((o) => o.text.textContent).join("，") +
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
