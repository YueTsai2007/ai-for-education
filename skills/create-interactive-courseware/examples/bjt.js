lab({
  continuous: true,
  controls: [
    ["输入相位 / °", 0, 360, 5, 90],
    ["基极交流峰值 / mV", 1, 5, 0.5, 2],
    ["负载 / kΩ", 1, 10, 0.5, 2],
  ],
  render(angle, a, rl) {
    const gain = (-40 * 2 * rl) / (2 + rl),
      u = (x) => a * gain * Math.sin((x * Math.PI) / 180);
    return {
      scene: plot(u, 360, -350, 350, "输出 / mV　·　相位 / °", angle),
      readout:
        "增益 " + gain.toFixed(2) + "，瞬时输出 " + u(angle).toFixed(1) + " mV",
      values: [gain, u(angle)],
    };
  },
});
