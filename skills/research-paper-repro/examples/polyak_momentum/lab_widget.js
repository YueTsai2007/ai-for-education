window.PAPER_LAB_MOUNT = function (root, _DATA) {
  const MU = 1.0, L = 25.0, STEPS = 25;
  const NS = "http://www.w3.org/2000/svg";
  function el(tag, attrs = {}, text = "") {
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
    if (text) n.textContent = text;
    return n;
  }

  root.innerHTML = `
    <div class="preset-row">
      <button type="button" id="preset-gd">最优 GD (α=1/13, β=0)</button>
      <button type="button" id="preset-hb" class="active">最优重球 (α=1/9, β=4/9)</button>
      <button type="button" id="preset-div">超界发散反例 (α=0.14, β=4/9)</button>
      <button type="button" id="preset-reset">重置为最优重球</button>
    </div>
    <div class="slider-grid">
      <div class="ctrl">
        <label for="alpha-slider"><span>步长 α</span><span id="alpha-val">0.1111</span></label>
        <input id="alpha-slider" type="range" min="0.02" max="0.16" step="0.001" value="0.111" />
      </div>
      <div class="ctrl">
        <label for="beta-slider"><span>动量 β</span><span id="beta-val">0.4444</span></label>
        <input id="beta-slider" type="range" min="0" max="0.85" step="0.01" value="0.444" />
      </div>
    </div>
    <div id="stability-banner" class="stability-banner" role="status" aria-live="polite"></div>
    <div class="plot-grid">
      <div class="plot-box">
        <p class="plot-title">相对误差对数衰减 log₁₀(‖xₖ‖ / ‖x₀‖)，k = 0…25</p>
        <svg id="svg-err" viewBox="0 0 420 260" role="img" aria-label="相对误差对数曲线"></svg>
        <div class="legend">
          <span class="leg-item"><i class="leg-swatch gd"></i>最优 GD</span>
          <span class="leg-item"><i class="leg-swatch hb"></i>最优重球</span>
          <span class="leg-item"><i class="leg-swatch" id="leg-cur"></i>当前参数</span>
        </div>
      </div>
      <div class="plot-box">
        <p class="plot-title">二维等高线与前 25 步轨迹（x₀=1, y₀=1 → 最优点 0,0）</p>
        <svg id="svg-traj" viewBox="0 0 420 260" role="img" aria-label="二维等高线优化轨迹"></svg>
        <div class="legend">
          <span class="leg-item">细灰椭圆：目标等高线 f(x,y)</span>
          <span class="leg-item">● 起点 (1,1) · × 最优点 (0,0)</span>
        </div>
      </div>
    </div>
    <div class="readout-bar" id="readout-bar"></div>
  `;

  function simHB(alpha, beta, steps = STEPS) {
    let x = 1.0, y = 1.0, px = 1.0, py = 1.0;
    const norm0 = Math.hypot(x, y);
    const out = [{ step: 0, x, y, norm: norm0, rel: 1.0 }];
    for (let k = 1; k <= steps; k++) {
      const gx = MU * x, gy = L * y;
      const nx = x - alpha * gx + beta * (x - px);
      const ny = y - alpha * gy + beta * (y - py);
      px = x; py = y; x = nx; y = ny;
      const n = Math.hypot(x, y);
      out.push({ step: k, x, y, norm: n, rel: n / norm0 });
    }
    return out;
  }

  const alphaGDOpt = 2 / (L + MU);
  const alphaHBOpt = 4 / Math.pow(Math.sqrt(L) + Math.sqrt(MU), 2);
  const betaHBOpt = Math.pow((Math.sqrt(L) - Math.sqrt(MU)) / (Math.sqrt(L) + Math.sqrt(MU)), 2);
  const baseGD = simHB(alphaGDOpt, 0);
  const baseHB = simHB(alphaHBOpt, betaHBOpt);

  const alphaSlider = root.querySelector("#alpha-slider");
  const betaSlider = root.querySelector("#beta-slider");
  const alphaVal = root.querySelector("#alpha-val");
  const betaVal = root.querySelector("#beta-val");
  const banner = root.querySelector("#stability-banner");
  const readout = root.querySelector("#readout-bar");
  const svgErr = root.querySelector("#svg-err");
  const svgTraj = root.querySelector("#svg-traj");
  const legCur = root.querySelector("#leg-cur");

  let curAlpha = alphaHBOpt, curBeta = betaHBOpt;

  function renderErrorPlot(cur, unstable) {
    svgErr.innerHTML = "";
    const m = { l: 48, r: 16, t: 14, b: 34 };
    const w = 420 - m.l - m.r, h = 260 - m.t - m.b;
    const minLog = -3.2, maxLog = unstable ? 4.5 : 1.0;
    const sx = (k) => m.l + (k / STEPS) * w;
    const sy = (lv) => m.t + ((maxLog - Math.max(minLog, Math.min(maxLog, lv))) / (maxLog - minLog)) * h;
    svgErr.appendChild(el("rect", { x: m.l, y: m.t, width: w, height: h, fill: "#fafcff", stroke: "#dde3ea" }));
    const yTicks = unstable ? [-3, -1, 0, 1, 3, 4] : [-3, -2, -1, 0, 1];
    for (const t of yTicks) {
      const y = sy(t);
      svgErr.appendChild(el("line", { x1: m.l, x2: m.l + w, y1: y, y2: y, stroke: t === 0 ? "#94a3b8" : "#e5eaf1", "stroke-dasharray": t === 0 ? "3,3" : "" }));
      svgErr.appendChild(el("text", { x: m.l - 7, y: y + 4, "font-size": 11, fill: "#525866", "text-anchor": "end" }, String(t)));
    }
    for (const k of [0, 5, 10, 15, 20, 25]) {
      const x = sx(k);
      svgErr.appendChild(el("line", { x1: x, x2: x, y1: m.t + h, y2: m.t + h + 4, stroke: "#64748b" }));
      svgErr.appendChild(el("text", { x, y: m.t + h + 18, "font-size": 11, fill: "#525866", "text-anchor": "middle" }, String(k)));
    }
    svgErr.appendChild(el("text", { x: m.l + w / 2, y: 254, "font-size": 11.5, fill: "#334155", "text-anchor": "middle" }, "迭代步数 k"));
    svgErr.appendChild(el("text", { x: 13, y: m.t + h / 2, "font-size": 11.5, fill: "#334155", "text-anchor": "middle", transform: `rotate(-90 13 ${m.t + h / 2})` }, "log₁₀(相对误差)"));
    const linePts = (arr) => arr.map((p) => `${sx(p.step).toFixed(1)},${sy(Math.log10(Math.max(1e-12, p.rel))).toFixed(1)}`).join(" ");
    svgErr.appendChild(el("polyline", { points: linePts(baseGD), fill: "none", stroke: "#175cd3", "stroke-width": 1.8, "stroke-dasharray": "5,4" }));
    svgErr.appendChild(el("polyline", { points: linePts(baseHB), fill: "none", stroke: "#c2410c", "stroke-width": 1.8, "stroke-dasharray": "5,4" }));
    svgErr.appendChild(el("polyline", { points: linePts(cur), fill: "none", stroke: unstable ? "#b42318" : "#111827", "stroke-width": 2.4 }));
    if (unstable && cur.some((p) => Math.log10(Math.max(1e-12, p.rel)) > maxLog)) {
      svgErr.appendChild(el("text", { x: m.l + w - 6, y: m.t + 16, "font-size": 11, fill: "#b42318", "font-weight": 700, "text-anchor": "end" }, "↑ 超出纵轴上限（指数发散）"));
    }
  }

  function renderTrajPlot(cur, unstable) {
    svgTraj.innerHTML = "";
    const m = { l: 38, r: 16, t: 14, b: 34 };
    const w = 420 - m.l - m.r, h = 260 - m.t - m.b;
    const xMin = -0.35, xMax = 1.25, yMin = -2.25, yMax = 2.25;
    const sx = (x) => m.l + ((x - xMin) / (xMax - xMin)) * w;
    const sy = (y) => m.t + ((yMax - y) / (yMax - yMin)) * h;
    const defs = el("defs");
    const cp = el("clipPath", { id: "traj-clip" });
    cp.appendChild(el("rect", { x: m.l, y: m.t, width: w, height: h }));
    defs.appendChild(cp);
    svgTraj.appendChild(defs);
    svgTraj.appendChild(el("rect", { x: m.l, y: m.t, width: w, height: h, fill: "#fafcff", stroke: "#dde3ea" }));
    const gClip = el("g", { "clip-path": "url(#traj-clip)" });
    [0.2, 0.8, 3.0, 12.0, 32.0].forEach((c) => {
      gClip.appendChild(el("ellipse", { cx: sx(0), cy: sy(0), rx: (Math.sqrt(2 * c) * (w / (xMax - xMin))).toFixed(1), ry: (Math.sqrt((2 * c) / 25) * (h / (yMax - yMin))).toFixed(1), fill: "none", stroke: "#cbd5e1", "stroke-width": 1 }));
    });
    gClip.appendChild(el("line", { x1: m.l, x2: m.l + w, y1: sy(0), y2: sy(0), stroke: "#e2e8f0" }));
    gClip.appendChild(el("line", { x1: sx(0), x2: sx(0), y1: m.t, y2: m.t + h, stroke: "#e2e8f0" }));
    gClip.appendChild(el("polyline", { points: cur.map((p) => `${sx(p.x).toFixed(1)},${sy(p.y).toFixed(1)}`).join(" "), fill: "none", stroke: unstable ? "#b42318" : "#111827", "stroke-width": 2 }));
    for (const p of cur) {
      if (p.x >= xMin - 0.5 && p.x <= xMax + 0.5 && p.y >= yMin - 1 && p.y <= yMax + 1) {
        gClip.appendChild(el("circle", { cx: sx(p.x).toFixed(1), cy: sy(p.y).toFixed(1), r: p.step === 0 ? 4.2 : 2.3, fill: p.step === 0 ? "#175cd3" : (unstable ? "#b42318" : "#111827") }));
      }
    }
    const ox = sx(0), oy = sy(0);
    gClip.appendChild(el("line", { x1: ox - 4.5, x2: ox + 4.5, y1: oy - 4.5, y2: oy + 4.5, stroke: "#087f5b", "stroke-width": 2 }));
    gClip.appendChild(el("line", { x1: ox - 4.5, x2: ox + 4.5, y1: oy + 4.5, y2: oy - 4.5, stroke: "#087f5b", "stroke-width": 2 }));
    svgTraj.appendChild(gClip);
    svgTraj.appendChild(el("text", { x: m.l + w / 2, y: 254, "font-size": 11.5, fill: "#334155", "text-anchor": "middle" }, "x（低曲率 μ=1）"));
    svgTraj.appendChild(el("text", { x: 13, y: m.t + h / 2, "font-size": 11.5, fill: "#334155", "text-anchor": "middle", transform: `rotate(-90 13 ${m.t + h / 2})` }, "y（高曲率 L=25）"));
    [0, 0.5, 1.0].forEach((xv) => svgTraj.appendChild(el("text", { x: sx(xv), y: m.t + h + 16, "font-size": 10.5, fill: "#525866", "text-anchor": "middle" }, String(xv))));
    [-2, 0, 2].forEach((yv) => svgTraj.appendChild(el("text", { x: m.l - 6, y: sy(yv) + 4, "font-size": 10.5, fill: "#525866", "text-anchor": "end" }, String(yv))));
    if (cur.some((p) => p.y > yMax || p.y < yMin || p.x > xMax || p.x < xMin)) {
      svgTraj.appendChild(el("text", { x: m.l + w - 6, y: m.t + 16, "font-size": 11, fill: "#b42318", "font-weight": 700, "text-anchor": "end" }, "轨迹已冲出视窗（被裁切）"));
    }
  }

  function setPresetActive(id) {
    ["preset-gd", "preset-hb", "preset-div"].forEach((k) => root.querySelector("#" + k).classList.toggle("active", k === id));
  }

  function updateLab() {
    const alphaMax = (2 * (1 + curBeta)) / L;
    const unstable = curAlpha >= alphaMax;
    const cur = simHB(curAlpha, curBeta);
    alphaVal.textContent = curAlpha.toFixed(4);
    betaVal.textContent = curBeta.toFixed(4);
    banner.classList.toggle("divergent", unstable);
    banner.textContent = unstable
      ? `发散警告：当前 α = ${curAlpha.toFixed(4)} ≥ 稳定上界 α_max(β) = ${alphaMax.toFixed(4)}，高曲率方向违反稳定性假设！`
      : `稳定收敛：当前 α = ${curAlpha.toFixed(4)} < 稳定上界 α_max(β) = ${alphaMax.toFixed(4)}（余量 ${((alphaMax - curAlpha) * 1000).toFixed(2)}×10⁻³）。`;
    legCur.classList.toggle("cur-bad", unstable);
    renderErrorPlot(cur, unstable);
    renderTrajPlot(cur, unstable);
    const p20 = cur[20], p25 = cur[25];
    const fmt = (v) => (!Number.isFinite(v) ? "∞" : (v >= 1e4 || (v > 0 && v < 1e-3) ? v.toExponential(2) : v.toFixed(4)));
    readout.innerHTML = "";
    [`第 20 步相对误差：${fmt(p20.rel)}`, `第 25 步范数 ‖x₂₅‖：${fmt(p25.norm)}`, `当前 α_max(β)：${alphaMax.toFixed(4)}`, `状态：${unstable ? "指数发散" : "收敛"}`].forEach((t) => {
      const span = document.createElement("span"); span.textContent = t; readout.appendChild(span);
    });
  }

  alphaSlider.addEventListener("input", () => { curAlpha = parseFloat(alphaSlider.value); setPresetActive(""); updateLab(); });
  betaSlider.addEventListener("input", () => { curBeta = parseFloat(betaSlider.value); setPresetActive(""); updateLab(); });
  root.querySelector("#preset-gd").addEventListener("click", () => { curAlpha = alphaGDOpt; curBeta = 0; alphaSlider.value = String(curAlpha); betaSlider.value = "0"; setPresetActive("preset-gd"); updateLab(); });
  root.querySelector("#preset-hb").addEventListener("click", () => { curAlpha = alphaHBOpt; curBeta = betaHBOpt; alphaSlider.value = String(curAlpha); betaSlider.value = String(curBeta); setPresetActive("preset-hb"); updateLab(); });
  root.querySelector("#preset-reset").addEventListener("click", () => { curAlpha = alphaHBOpt; curBeta = betaHBOpt; alphaSlider.value = String(curAlpha); betaSlider.value = String(curBeta); setPresetActive("preset-hb"); updateLab(); });
  root.querySelector("#preset-div").addEventListener("click", () => { curAlpha = 0.14; curBeta = betaHBOpt; alphaSlider.value = "0.14"; betaSlider.value = String(curBeta); setPresetActive("preset-div"); updateLab(); });
  updateLab();
};
