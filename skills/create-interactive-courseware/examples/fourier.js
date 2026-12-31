lab({
  continuous: true,
  controls: [
    ["试探频率 f / Hz", 0, 8, 0.1, 3],
    ["信号频率 k / Hz", 1, 7, 1, 3],
    ["取样时刻 / s", 0, 1, 0.005, 0.125],
  ],
  mount({ set, drag }) {
    drag((x) => set(2, (x - 42) / 440));
  },
  render(f, k, s) {
    const wave = (n, t) => Math.sin(2 * Math.PI * n * t),
      sinc = (x) =>
        Math.abs(x) < 1e-9 ? 1 : Math.sin(2 * Math.PI * x) / (2 * Math.PI * x),
      signal = (t) => wave(k, t),
      test = (t) => wave(f, t),
      product = (t) => signal(t) * test(t);
    const b = sinc(k - f) - sinc(k + f),
      X = (t) => 42 + t * 440,
      blue = "#175cd3",
      red = "#c2410c";
    function path(y, fn) {
      return Array.from({ length: 441 }, (_, j) =>
        [42 + j, y - 40 * fn(j / 440)].join(","),
      ).join(" ");
    }
    function trace(fn, color, dash = "") {
      return (
        '<polyline fill="none" stroke="' +
        color +
        '" stroke-width="2.6" stroke-dasharray="' +
        dash +
        '" points="' +
        path(66, fn) +
        '"/>'
      );
    }
    function pin(y, fn, color, r) {
      return (
        '<circle cx="' +
        X(s) +
        '" cy="' +
        (y - 40 * fn(s)) +
        '" r="' +
        r +
        '" fill="' +
        color +
        '" stroke="white" stroke-width="1.5"/>'
      );
    }
    const area = ["positive", "negative"]
      .map((id, index) => {
        const fn = (t) =>
          index ? Math.min(0, product(t)) : Math.max(0, product(t));
        return (
          '<polygon fill="' +
          (index ? red : blue) +
          '" opacity=".38" points="42,192 ' +
          path(192, fn) +
          ' 482,192"/>'
        );
      })
      .join("");
    return {
      scene:
        '<g font-size="16" fill="#344357"><text x="42" y="21">信号与试探波</text><text x="42" y="141">逐点相乘　·　上正下负</text><text x="40" y="250">0</text><text x="456" y="250">1 s</text></g>' +
        '<path d="M42 66H482M42 192H482" stroke="#697b8a"/>' +
        area +
        trace(signal, blue) +
        trace(test, red, "6 4") +
        '<polyline points="' +
        path(192, product) +
        '" fill="none" stroke="#273f52" stroke-width="1.8"/>' +
        '<path d="M' +
        X(s) +
        " 24V109 M" +
        X(s) +
        ' 150V235" stroke="#384963" stroke-dasharray="4 3"/>' +
        pin(66, signal, blue, 7) +
        pin(66, test, red, 4) +
        pin(192, product, "#182735", 5),
      readout:
        signal(s).toFixed(2) +
        " × " +
        test(s).toFixed(2) +
        " ≈ " +
        product(s).toFixed(2) +
        "　·　整秒投影 b = " +
        b.toFixed(4),
      values: [b],
    };
  },
});

// The same time cursor samples all three rows. Keep it local to this opener.
(() => {
  const fig = document.querySelector("#fourier-start .wave-plate");
  if (!fig) return;
  const traces = fig.querySelector(".traces"),
    range = fig.querySelector("input");
  const wave = (n, t) => Math.sin(2 * Math.PI * n * t);
  const values = (t) => [wave(3, t), wave(4, t), wave(3, t) * wave(4, t)];
  const rows = Array.from(fig.querySelectorAll(".trace-row"));
  rows.forEach((row, index) => {
    const path = (transform) =>
      Array.from(
        { length: 801 },
        (_, i) =>
          (i ? "L" : "M") +
          i +
          " " +
          (50 - 42 * transform(values(i / 800)[index])).toFixed(2),
      ).join("");
    row.querySelector(".wave").setAttribute(
      "d",
      path((x) => x),
    );
    if (index === 2)
      for (const [name, sign] of [
        ["above", 1],
        ["below", -1],
      ]) {
        row
          .querySelector("." + name)
          .setAttribute(
            "d",
            path((x) => (sign * x > 0 ? x : 0)) + "L800 50H0Z",
          );
      }
  });
  function sample() {
    const t = range.valueAsNumber / 1000,
      v = values(t);
    traces.style.setProperty("--fraction", t);
    traces.style.setProperty("--cursor", 100 * t + "%");
    rows.forEach((row, i) => {
      const nearZero = Math.abs(v[i]) < 0.0005 && Math.abs(v[i]) > 1e-10;
      row.querySelector("b").textContent = nearZero
        ? v[i] > 0
          ? "<.001"
          : ">−.001"
        : (Math.abs(v[i]) < 1e-10 ? 0 : v[i]).toFixed(3).replace("-", "−");
      row.style.setProperty("--level", 50 - 42 * v[i] + "%");
    });
    fig.querySelector("output").textContent =
      range.value +
      " ms · " +
      (Math.abs(v[2]) < 1e-10
        ? "乘积为零"
        : v[2] > 0
          ? "同号，乘积为正"
          : "异号，乘积为负");
  }
  range.addEventListener("input", sample);
  function seek(e) {
    const rect = traces.querySelector("svg").getBoundingClientRect();
    range.value = Math.round((1000 * (e.clientX - rect.left)) / rect.width);
    sample();
  }
  traces.onpointerdown = (e) => {
    if (e.button !== 0 || !e.target.closest("svg")) return;
    traces.setPointerCapture(e.pointerId);
    seek(e);
  };
  traces.onpointermove = (e) => {
    if (traces.hasPointerCapture(e.pointerId)) seek(e);
  };
  sample();
})();
