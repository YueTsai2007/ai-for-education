lab({
  continuous: true,
  controls: [
    ["时间 t / ms", 0, 10, 0.1, 1],
    ["电阻 R / kΩ", 1, 5, 1, 1],
    ["电容 C / μF", 1, 4, 1, 1],
  ],
  render(t, r, c) {
    const tau = r * c,
      u = (x) => 5 * (1 - Math.exp(-x / tau)),
      i = (5 - u(t)) / r;
    return {
      scene: plot(u, 10, 0, 5, "电压 / V　·　时间 / ms", t),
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
