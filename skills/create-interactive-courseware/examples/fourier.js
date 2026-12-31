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
