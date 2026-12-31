lab({
  continuous: true,
  controls: [
    ["纤芯半径 a / μm", 1, 8, 0.1, 4],
    ["数值孔径 NA", 0.08, 0.16, 0.01, 0.12],
    ["真空波长 / μm", 1, 1.6, 0.01, 1.55],
  ],
  render(a, na, l, base) {
    const v = (x) => (2 * Math.PI * x * na) / l;
    const opts = {
      refY: { y: 2.405, text: "截止 2.405", color: "#c2410c" },
    };
    if (base) {
      const [ba, bna, bl] = base;
      opts.ghost = (x) => (2 * Math.PI * x * bna) / bl;
      opts.ghostMarker = ba;
    }
    return {
      scene: plot(v, 8, 0, 9, "V 数　·　半径 / μm", a, null, opts),
      readout:
        "V = " +
        v(a).toFixed(4) +
        (Math.abs(v(a) - 2.405) < 0.001
          ? "，接近截止边界"
          : v(a) < 2.405
            ? "，仅基模组"
            : "，可支持高阶模"),
      values: [v(a)],
    };
  },
});
