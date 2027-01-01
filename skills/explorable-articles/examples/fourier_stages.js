window.EXPLORABLE_STAGES = window.EXPLORABLE_STAGES || {};

(function () {
  function partialSum(x, maxOddN) {
    let s = 0;
    for (let k = 1; k <= maxOddN; k += 2) s += Math.sin(k * x) / k;
    return (4 / Math.PI) * s;
  }

  function targetSquare(x) {
    const m = Math.sin(x);
    return m >= 0 ? 1 : -1;
  }

  function drawAxes(svg, kit, m, w, h, yMin, yMax) {
    const sx = (x) => m.l + (x / (Math.PI * 2)) * w;
    const sy = (y) => m.t + ((yMax - y) / (yMax - yMin)) * h;
    svg.appendChild(kit.el("rect", { x: m.l, y: m.t, width: w, height: h, fill: "#fafcff", stroke: "#dde3ea" }));
    [-1, 0, 1].forEach((yv) => {
      svg.appendChild(kit.el("line", { x1: m.l, x2: m.l + w, y1: sy(yv), y2: sy(yv), stroke: yv === 0 ? "#94a3b8" : "#e5eaf1", "stroke-dasharray": yv === 0 ? "4,4" : "" }));
      svg.appendChild(kit.el("text", { x: m.l - 7, y: sy(yv) + 4, "font-size": 10.5, fill: "#525866", "text-anchor": "end" }, String(yv)));
    });
    [[0, "0"], [Math.PI / 2, "π/2"], [Math.PI, "π"], [Math.PI * 1.5, "3π/2"], [Math.PI * 2, "2π"]].forEach(([xv, lbl]) => {
      svg.appendChild(kit.el("text", { x: sx(xv), y: m.t + h + 17, "font-size": 10.5, fill: "#525866", "text-anchor": "middle" }, lbl));
    });
    return { sx, sy };
  }

  function drawSquareWave(svg, kit, sx, sy) {
    const d = `M${sx(0)},${sy(1)} L${sx(Math.PI)},${sy(1)} L${sx(Math.PI)},${sy(-1)} L${sx(Math.PI * 2)},${sy(-1)}`;
    svg.appendChild(kit.el("path", { d, fill: "none", stroke: "#94a3b8", "stroke-width": 1.6, "stroke-dasharray": "5,4" }));
  }

  window.EXPLORABLE_STAGES["single-sine"] = function (ctx) {
    const { fid, state, svg, ctrls, kit, markActivePreset } = ctx;
    const sK = kit.makeSlider(ctrls, "单次奇谐波阶数 k", 1, 9, 2, state.k, (v) => `k = ${v}`, (v) => {
      ctx.getState().k = v; markActivePreset(fid, ""); render();
    });
    function render() {
      const st = ctx.getState();
      sK.sync(st.k);
      svg.innerHTML = "";
      const m = { l: 46, r: 22, t: 18, b: 36 }, w = kit.W - m.l - m.r, h = kit.H - m.t - m.b;
      const { sx, sy } = drawAxes(svg, kit, m, w, h, -1.5, 1.5);
      drawSquareWave(svg, kit, sx, sy);
      const amp = 4 / (Math.PI * st.k);
      const pts = [];
      for (let i = 0; i <= 240; i++) {
        const x = (i / 240) * Math.PI * 2;
        pts.push(`${sx(x).toFixed(1)},${sy(amp * Math.sin(st.k * x)).toFixed(1)}`);
      }
      svg.appendChild(kit.el("polyline", { points: pts.join(" "), fill: "none", stroke: "#175cd3", "stroke-width": 2.3 }));
      kit.setReadout(fid, [["当前谐波", `k = ${st.k}`], ["傅里叶幅值 4/(πk)", amp.toFixed(4)], ["频率关系", `${st.k} 倍基频`]]);
    }
    return render;
  };

  window.EXPLORABLE_STAGES["odd-harmonics"] = function (ctx) {
    const { fid, state, svg, ctrls, kit, markActivePreset } = ctx;
    const sN = kit.makeSlider(ctrls, "最高奇谐波 N", 1, 19, 2, state.max_odd_n, (v) => `N = ${v}`, (v) => {
      ctx.getState().max_odd_n = v; markActivePreset(fid, ""); render();
    });
    function render() {
      const st = ctx.getState();
      const n = st.max_odd_n;
      sN.sync(n);
      svg.innerHTML = "";
      const m = { l: 46, r: 22, t: 18, b: 36 }, w = kit.W - m.l - m.r, h = kit.H - m.t - m.b;
      const { sx, sy } = drawAxes(svg, kit, m, w, h, -1.45, 1.45);
      drawSquareWave(svg, kit, sx, sy);
      // Faint last added component
      if (n >= 3) {
        const cPts = [];
        for (let i = 0; i <= 280; i++) {
          const x = (i / 280) * Math.PI * 2;
          cPts.push(`${sx(x).toFixed(1)},${sy((4 / (Math.PI * n)) * Math.sin(n * x)).toFixed(1)}`);
        }
        svg.appendChild(kit.el("polyline", { points: cPts.join(" "), fill: "none", stroke: "#c2410c", "stroke-width": 1.3, opacity: 0.65 }));
      }
      const pts = [];
      let peak = 0;
      for (let i = 0; i <= 320; i++) {
        const x = (i / 320) * Math.PI * 2;
        const v = partialSum(x, n);
        if (x < Math.PI && v > peak) peak = v;
        pts.push(`${sx(x).toFixed(1)},${sy(v).toFixed(1)}`);
      }
      svg.appendChild(kit.el("polyline", { points: pts.join(" "), fill: "none", stroke: "#175cd3", "stroke-width": 2.4 }));
      const termCnt = Math.floor((n + 1) / 2);
      kit.setReadout(fid, [["叠加项数", `${termCnt} 项 (1…${n})`], ["正向峰值", peak.toFixed(4)], ["新增高频幅值", (4 / (Math.PI * n)).toFixed(4)]]);
    }
    return render;
  };

  window.EXPLORABLE_STAGES["gibbs-overshoot"] = function (ctx) {
    const { fid, state, svg, ctrls, kit, markActivePreset } = ctx;
    const sN = kit.makeSlider(ctrls, "最高奇谐波 N（拉高观察边缘尖峰）", 3, 39, 2, state.max_odd_n, (v) => `N = ${v}`, (v) => {
      ctx.getState().max_odd_n = v; markActivePreset(fid, ""); render();
    });
    function render() {
      const st = ctx.getState();
      const n = st.max_odd_n;
      sN.sync(n);
      svg.innerHTML = "";
      const m = { l: 48, r: 22, t: 22, b: 36 }, w = kit.W - m.l - m.r, h = kit.H - m.t - m.b;
      // Zoomed near discontinuity x in [0, 1.2]
      const xMax = 1.2, yMin = -0.1, yMax = 1.38;
      const sx = (x) => m.l + (x / xMax) * w;
      const sy = (y) => m.t + ((yMax - y) / (yMax - yMin)) * h;
      svg.appendChild(kit.el("rect", { x: m.l, y: m.t, width: w, height: h, fill: "#fafcff", stroke: "#dde3ea" }));
      [0, 0.5, 1.0, 1.18].forEach((yv) => {
        svg.appendChild(kit.el("line", { x1: m.l, x2: m.l + w, y1: sy(yv), y2: sy(yv), stroke: yv === 1.18 ? "#c2410c" : "#e5eaf1", "stroke-dasharray": yv === 1.18 ? "4,3" : "" }));
        svg.appendChild(kit.el("text", { x: m.l - 7, y: sy(yv) + 4, "font-size": 10.2, fill: yv === 1.18 ? "#c2410c" : "#525866", "text-anchor": "end" }, yv === 1.18 ? "1.18" : String(yv)));
      });
      [0, 0.3, 0.6, 0.9, 1.2].forEach((xv) => svg.appendChild(kit.el("text", { x: sx(xv), y: m.t + h + 17, "font-size": 10.5, fill: "#525866", "text-anchor": "middle" }, xv.toFixed(1))));
      svg.appendChild(kit.el("line", { x1: sx(0), x2: sx(xMax), y1: sy(1), y2: sy(1), stroke: "#64748b", "stroke-dasharray": "5,4" }));

      const exactPeakX = Math.PI / (n + 1);
      const peakX = exactPeakX <= xMax ? exactPeakX : 0;
      const peak = peakX > 0 ? partialSum(peakX, n) : partialSum(0, n);
      const pts = [];
      for (let i = 0; i <= 360; i++) {
        const x = (i / 360) * xMax;
        const v = partialSum(x, n);
        pts.push(`${sx(x).toFixed(1)},${sy(Math.max(yMin, Math.min(yMax, v))).toFixed(1)}`);
      }
      svg.appendChild(kit.el("polyline", { points: pts.join(" "), fill: "none", stroke: "#175cd3", "stroke-width": 2.4 }));
      svg.appendChild(kit.el("circle", { cx: sx(peakX), cy: sy(Math.min(yMax, peak)), r: 5.5, fill: "#c2410c", stroke: "#fff", "stroke-width": 1.6 }));
      svg.appendChild(kit.el("text", {
        x: sx(peakX) + 9,
        y: Math.max(m.t + 12, sy(peak) - 10),
        "font-size": 11,
        fill: "#c2410c",
        "font-weight": 700,
        "paint-order": "stroke",
        stroke: "#fafcff",
        "stroke-width": 3.5,
      }, `峰值 ${peak.toFixed(3)}`));
      const jumpPct = ((peak - 1) / 2) * 100;
      kit.setReadout(fid, [["最高奇谐波 N", String(n)], ["过冲峰值", peak.toFixed(4)], ["相对跳变高度(2)过冲", `${jumpPct.toFixed(2)}%`], ["峰位置 x", `${peakX.toFixed(3)} rad`]]);
    }
    return render;
  };
})();
