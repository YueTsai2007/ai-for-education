window.PBL_SANDBOX_MOUNT = function (root, DATA) {
  const RAW = DATA.signal.raw;
  const CLEAN = DATA.signal.clean;
  const SPIKES = DATA.signal.spike_indices;
  const STEP_IDX = DATA.signal.step_index;
  const ST_TRACE = DATA.starter.trace;
  const NS = "http://www.w3.org/2000/svg";

  function el(tag, attrs = {}, text = "") {
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
    if (text) n.textContent = text;
    return n;
  }

  root.innerHTML = `
    <div class="ctrl-grid">
      <div class="ctrl">
        <label for="sl-alpha"><span>EMA 系数 α（越大响应越快）</span><span id="val-alpha">0.62</span></label>
        <input id="sl-alpha" type="range" min="0.15" max="0.95" step="0.01" value="0.62" />
      </div>
      <div class="ctrl">
        <label for="sl-k"><span>MAD 尖峰门控阈值 kσ</span><span id="val-k">3.5</span></label>
        <input id="sl-k" type="range" min="1.5" max="12.0" step="0.1" value="3.5" />
      </div>
    </div>
    <svg id="svg-sig" viewBox="0 0 760 292" role="img" aria-label="原始传感信号、Starter 与当前参数滤波输出对比"></svg>
    <div class="legend">
      <span><i class="sw" style="border-top-color:#94a3b8"></i>原始含噪信号（含 ±12 尖峰）</span>
      <span><i class="sw" style="border-top-color:#c2410c; border-top-style:dashed"></i>Starter 移动平均（W=7）</span>
      <span><i class="sw" style="border-top-color:#175cd3"></i>当前 Median+EMA 参数</span>
      <span><i class="sw" style="border-top-color:#087f5b; border-top-style:dotted"></i>真实无噪信号</span>
    </div>
    <div class="readout" id="sig-readout" aria-live="polite"></div>
  `;

  function med(arr) {
    const s = [...arr].sort((a, b) => a - b);
    const mid = Math.floor(s.length / 2);
    return s.length % 2 ? s[mid] : (s[mid - 1] + s[mid]) / 2;
  }

  function runRobust(alpha, kSigma) {
    const hist = [];
    const out = [];
    let ema = null;
    let flagged = 0;
    for (const x of RAW) {
      hist.push(x);
      if (hist.length > 5) hist.shift();
      let cleaned = x;
      if (hist.length >= 3) {
        const m = med(hist);
        const mad = med(hist.map((v) => Math.abs(v - m)));
        const sigma = Math.max(1.4826 * mad, 0.35);
        if (Math.abs(x - m) > kSigma * sigma) {
          cleaned = m;
          flagged++;
        }
      }
      ema = ema === null ? cleaned : alpha * cleaned + (1 - alpha) * ema;
      out.push(ema);
    }
    return { out, flagged };
  }

  function renderSignal() {
    const alpha = parseFloat(root.querySelector("#sl-alpha").value);
    const kSigma = parseFloat(root.querySelector("#sl-k").value);
    root.querySelector("#val-alpha").textContent = alpha.toFixed(2);
    root.querySelector("#val-k").textContent = kSigma.toFixed(1);

    const { out, flagged } = runRobust(alpha, kSigma);
    const svg = root.querySelector("#svg-sig");
    svg.innerHTML = "";
    const m = { l: 42, r: 16, t: 16, b: 48 };
    const w = 760 - m.l - m.r, h = 292 - m.t - m.b;
    const allValues = [...RAW, ...CLEAN, ...ST_TRACE, ...out];
    const yMin = 5 * Math.floor((Math.min(...allValues)-1)/5), yMax = 5 * Math.ceil((Math.max(...allValues)+1)/5);
    const sx = (i) => m.l + (i / (RAW.length - 1)) * w;
    const sy = (v) => m.t + ((yMax - v) / (yMax - yMin)) * h;

    svg.appendChild(el("rect", { x: m.l, y: m.t, width: w, height: h, fill: "#fafcff", stroke: "#dde3ea" }));
    Array.from({length: 1 + (yMax-yMin)/5}, (_,i) => yMin + 5*i).forEach((yv) => {
      svg.appendChild(el("line", { x1: m.l, x2: m.l + w, y1: sy(yv), y2: sy(yv), stroke: "#e5eaf1" }));
      svg.appendChild(el("text", { x: m.l - 6, y: sy(yv) + 4, "font-size": 10.5, fill: "#525866", "text-anchor": "end" }, String(yv)));
    });
    [0, 20, 40, 60, 80, 99].forEach((iv) => {
      svg.appendChild(el("text", { x: sx(iv), y: m.t + h + 17, "font-size": 10.5, fill: "#525866", "text-anchor": "middle" }, String(iv)));
    });
    const pts = (arr) => arr.map((v, i) => `${sx(i).toFixed(1)},${sy(v).toFixed(1)}`).join(" ");
    svg.appendChild(el("polyline", { points: pts(CLEAN), fill: "none", stroke: "#087f5b", "stroke-width": 1.6, "stroke-dasharray": "2,3" }));
    svg.appendChild(el("polyline", { points: pts(RAW), fill: "none", stroke: "#94a3b8", "stroke-width": 1.2 }));
    svg.appendChild(el("polyline", { points: pts(ST_TRACE), fill: "none", stroke: "#c2410c", "stroke-width": 1.7, "stroke-dasharray": "5,3" }));
    svg.appendChild(el("polyline", { points: pts(out), fill: "none", stroke: "#175cd3", "stroke-width": 2.3 }));
    svg.appendChild(el("text", { x: m.l + w / 2, y: 282, "font-size": 11, fill: "#334155", "text-anchor": "middle" }, "采样点 t（尖峰位于 t = 20, 42, 82；真实阶跃位于 t = 60）"));

    const spikeSet = new Set(SPIKES);
    let sq = 0, cnt = 0;
    for (let i = 10; i <= 55; i++) {
      if (spikeSet.has(i)) continue;
      sq += Math.pow(out[i] - CLEAN[i], 2);
      cnt++;
    }
    const rmse = Math.sqrt(sq / cnt);
    const spRes = Math.max(...SPIKES.map((i) => Math.abs(out[i] - CLEAN[i])));
    let rise = 99;
    for (let k = STEP_IDX; k < CLEAN.length; k++) {
      if (out[k] >= 9.0) { rise = k - STEP_IDX + 1; break; }
    }
    const ro = root.querySelector("#sig-readout");
    ro.innerHTML = "";
    [
      `当前平稳 RMSE：${rmse.toFixed(3)}（阈值 < 0.35）`,
      `尖峰最大残差：${spRes.toFixed(3)}（阈值 < 0.90）`,
      `阶跃 90% 延迟：${rise} 点（阈值 ≤ 5）`,
      `拦截异常点数：${flagged}`,
    ].forEach((txt) => {
      const sp = document.createElement("span");
      sp.textContent = txt;
      ro.appendChild(sp);
    });
  }

  root.querySelector("#sl-alpha").addEventListener("input", renderSignal);
  root.querySelector("#sl-k").addEventListener("input", renderSignal);
  renderSignal();
};
