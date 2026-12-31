lab({
  controls: [
    ["方向 θ / °", 0, 360, 5, 45],
    ["横向系数 a", -2, 2, 0.5, 2],
  ],
  render(angle, a) {
    const x = Math.cos((angle * Math.PI) / 180),
      y = Math.sin((angle * Math.PI) / 180),
      d = (1 - a) * x * y;
    function arrow(x, y, c) {
      const n = Math.hypot(x, y);
      if (n < 1e-8) return '<circle r="5" fill="' + c + '"/>';
      return (
        '<g transform="rotate(' +
        (-Math.atan2(y, x) * 180) / Math.PI +
        ')"><path d="M0 0H' +
        n * 55 +
        '" stroke="' +
        c +
        '" stroke-width="4"/><path d="M' +
        n * 55 +
        ' 0l-10 -6v12z" fill="' +
        c +
        '"/></g>'
      );
    }
    return {
      scene:
        '<g transform="translate(250 130)"><path d="M-140 0H140M0 -120V120" stroke="#8894a4"/>' +
        arrow(a * x, y, "#b3420b") +
        arrow(x, y, "#1551bd") +
        "</g>",
      readout:
        "Ax = (" +
        (a * x).toFixed(2) +
        ", " +
        y.toFixed(2) +
        ")，行列式 " +
        d.toFixed(3) +
        (Math.abs(d) < 1e-8 ? "，特征方向" : "，方向改变"),
      values: [a * x, y, d],
    };
  },
});
