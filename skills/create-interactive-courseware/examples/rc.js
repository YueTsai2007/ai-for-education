lab({
  continuous: true,
  controls: [
    ["时间 t / ms", 0, 10, 0.1, 1],
    ["电阻 R / kΩ", 1, 5, 1, 1],
    ["电容 C / μF", 1, 4, 1, 1],
  ],
  render(t, r, c, base) {
    const tau = r * c,
      u = (x) => 5 * (1 - Math.exp(-x / tau)),
      i = (5 - u(t)) / r;
    const opts = {
      refY: { y: 5 * (1 - Math.exp(-1)), text: "63.2% (3.16 V)" },
    };
    if (base) {
      const [bt, br, bc] = base,
        btau = br * bc;
      opts.ghost = (x) => 5 * (1 - Math.exp(-x / btau));
      opts.ghostMarker = bt;
    }
    return {
      scene: plot(u, 10, 0, 5, "电压 / V　·　时间 / ms", t, null, opts),
      readout:
        "τ = " +
        tau +
        " ms，电压 " +
        u(t).toFixed(3) +
        " V，电流 " +
        i.toFixed(3) +
        " mA",
      values: [tau, u(t), i],
    };
  },
});
