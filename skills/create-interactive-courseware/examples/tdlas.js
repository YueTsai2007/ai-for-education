lab({
  continuous: true,
  controls: [
    ["中心失谐 / 半高半宽", -4, 4, 0.1, 0],
    ["调制深度 / 半高半宽", 0, 3, 0.1, 1],
    ["峰值吸光度", 0, 0.2, 0.01, 0.05],
  ],
  render(d, m, a, base) {
    const I = (t) => Math.exp(-a / (1 + (d + m * Math.cos(t)) ** 2));
    let x = 0;
    for (let j = 0; j < 512; j++) {
      const t = (2 * Math.PI * j) / 512;
      x += (I(t) * Math.cos(2 * t)) / 256;
    }
    const opts = {};
    if (base) {
      const [bd, bm, ba] = base;
      opts.ghost = (t) =>
        Math.exp(-ba / (1 + (bd + bm * Math.cos((t * Math.PI) / 180)) ** 2));
    }
    return {
      scene: plot(
        (t) => I((t * Math.PI) / 180),
        360,
        0.8,
        1,
        "归一化透射光强　·　调制相位 / °",
        null,
        null,
        opts,
      ),
      readout: "同相二次谐波系数 " + x.toFixed(6),
      values: [x],
    };
  },
});
