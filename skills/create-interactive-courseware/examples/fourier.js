lab({
  controls: [
    ["试探频率 f / Hz", 0, 8, 0.1, 3],
    ["信号频率 k / Hz", 1, 7, 1, 3],
  ],
  render(f, k) {
    const wave = (n, t) => Math.sin(2 * Math.PI * n * t),
      sinc = (x) =>
        Math.abs(x) < 1e-9 ? 1 : Math.sin(2 * Math.PI * x) / (2 * Math.PI * x);
    const b = sinc(k - f) - sinc(k + f);
    return {
      scene: plot(
        (t) => wave(k, t),
        1,
        -1,
        1,
        "振幅　·　时间 / s",
        null,
        (t) => wave(f, t),
      ),
      readout: "一秒窗内的正弦投影系数 " + b.toFixed(4),
      values: [b],
    };
  },
});
