window.VIRTUAL_LAB_BENCH = {
  agm(a, b) {
    let x = a, y = b;
    for (let i = 0; i < 30 && Math.abs(x - y) > 1e-14 * Math.max(x, y); i++) {
      const nx = 0.5 * (x + y);
      const ny = Math.sqrt(x * y);
      x = nx; y = ny;
    }
    return 0.5 * (x + y);
  },

  solve(p) {
    const l = Number(p.l_m), thetaDeg = Number(p.theta_deg), g = Number(p.g_mps2 || 9.81);
    const th = thetaDeg * Math.PI / 180;
    const tLin = 2 * Math.PI * Math.sqrt(l / g);
    const factor = 1 / this.agm(1, Math.cos(0.5 * th));
    const tExact = tLin * factor;
    const omegaMax = Math.sqrt(2 * g * (1 - Math.cos(th)) / l);
    return {
      l_m: l,
      theta_deg: thetaDeg,
      g_mps2: g,
      t_lin_s: tLin,
      t_exact_s: tExact,
      t_sq_s2: tExact * tExact,
      t_lin_sq_s2: tLin * tLin,
      factor,
      err_pct: (factor - 1) * 100,
      omega_max_rads: omegaMax,
      slope_theory_s2pm: (4 * Math.PI * Math.PI / g) * factor * factor,
    };
  },

  formatSummary(trials, refSol) {
    const ls = trials.map((t) => Number(t.l_m));
    const span = Math.max(...ls) - Math.min(...ls);
    return `控制变量（释放角 θ₀=${trials[0].theta_deg}°、g=${trials[0].g_mps2} m/s²）保持恒定，摆长跨度 ΔL = ${span.toFixed(2)} m；当前大角精确修正系数为 ${refSol.factor.toFixed(4)}（相对小角近似 +${refSol.err_pct.toFixed(2)}%）。`;
  },

  mountApparatus(container, api) {
    const el = api.el;
    let rafId = null;
    let playing = false;
    let simTime = 0;
    let lastTs = null;
    const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    container.innerHTML = `
      <div class="bench-grid">
        <div class="panel">
          <div class="panel-title"><span>单摆实验装置（支点、轻杆与质点摆球）</span><span id="pend-phase-lbl" style="color:var(--warm); font-size:12.5px;">静止于释放角</span></div>
          <svg id="svg-pend" viewBox="0 0 420 232" role="img" aria-label="单摆装置与释放角示意图"></svg>
          <div class="probe-row">
            <button type="button" id="btn-pend-play">启动自由摆动（1× 实时）</button>
            <button type="button" id="btn-pend-reset">回到释放点</button>
          </div>
        </div>
        <div class="panel">
          <div class="panel-title"><span>小角近似误差：AGM 精确解 vs 2π√(L/g)</span><span id="pend-err-tag" style="font-size:12.5px; color:var(--muted);"></span></div>
          <svg id="svg-pend-err" viewBox="0 0 420 232" role="img" aria-label="周期相对误差随释放角变化曲线"></svg>
          <p class="sec-sub" style="margin:6px 0 0; font-size:12.5px;" id="pend-err-note"></p>
        </div>
      </div>
    `;

    const svgPend = container.querySelector("#svg-pend");
    const svgErr = container.querySelector("#svg-pend-err");
    const playBtn = container.querySelector("#btn-pend-play");
    const resetBtn = container.querySelector("#btn-pend-reset");
    const phaseLbl = container.querySelector("#pend-phase-lbl");
    const errTag = container.querySelector("#pend-err-tag");
    const errNote = container.querySelector("#pend-err-note");

    function angleAtTime(sol, t) {
      // Smooth Jacobian-like cosine proxy synchronized to exact period sol.t_exact_s
      const th0 = sol.theta_deg * Math.PI / 180;
      const w = (2 * Math.PI) / sol.t_exact_s;
      return th0 * Math.cos(w * t);
    }

    function drawPendulum(sol, curThetaRad) {
      svgPend.innerHTML = "";
      const ox = 210, oy = 28;
      // Scale rod length: 0.2m -> 58px, 1.8m -> 170px
      const rodPx = 44 + (sol.l_m / 1.8) * 126;
      const th0 = sol.theta_deg * Math.PI / 180;

      // Ceiling bar & hatch
      svgPend.appendChild(el("line", { x1: 120, x2: 300, y1: oy, y2: oy, stroke: "#1e293b", "stroke-width": 3.5 }));
      for (let hx = 128; hx <= 292; hx += 18) {
        svgPend.appendChild(el("line", { x1: hx, x2: hx + 8, y1: oy - 10, y2: oy, stroke: "#94a3b8", "stroke-width": 1.3 }));
      }
      // Vertical equilibrium line
      svgPend.appendChild(el("line", { x1: ox, x2: ox, y1: oy, y2: oy + rodPx + 22, stroke: "#94a3b8", "stroke-dasharray": "4,4", "stroke-width": 1.3 }));

      // Ghost arc from -th0 to +th0
      const arcR = Math.min(rodPx, 175);
      const ax1 = ox - arcR * Math.sin(th0), ay1 = oy + arcR * Math.cos(th0);
      const ax2 = ox + arcR * Math.sin(th0), ay2 = oy + arcR * Math.cos(th0);
      svgPend.appendChild(el("path", { d: `M${ax1.toFixed(1)},${ay1.toFixed(1)} A${arcR},${arcR} 0 0 0 ${ax2.toFixed(1)},${ay2.toFixed(1)}`, fill: "none", stroke: "#cbd5e1", "stroke-dasharray": "4,3", "stroke-width": 1.4 }));

      // Small angle sector at pivot
      const sr = 36;
      const sx2 = ox + sr * Math.sin(th0), sy2 = oy + sr * Math.cos(th0);
      svgPend.appendChild(el("path", { d: `M${ox},${oy + sr} A${sr},${sr} 0 0 0 ${sx2.toFixed(1)},${sy2.toFixed(1)}`, fill: "none", stroke: "#c2410c", "stroke-width": 1.8 }));
      const lblX = sol.theta_deg >= 30 ? ox + (sr + 18) * Math.sin(th0 * 0.5) : ox + sr * Math.sin(th0) + 12;
      const lblY = sol.theta_deg >= 30 ? oy + (sr + 18) * Math.cos(th0 * 0.5) + 4 : oy + sr + 6;
      svgPend.appendChild(el("text", {
        x: lblX.toFixed(1),
        y: lblY.toFixed(1),
        "font-size": 11.5,
        fill: "#c2410c",
        "font-weight": 700,
        "text-anchor": sol.theta_deg >= 30 ? "middle" : "start",
        "paint-order": "stroke",
        stroke: "#ffffff",
        "stroke-width": 3.5,
      }, `θ₀=${sol.theta_deg}°`));

      // Rod & Bob
      const bx = ox + rodPx * Math.sin(curThetaRad);
      const by = oy + rodPx * Math.cos(curThetaRad);
      svgPend.appendChild(el("line", { x1: ox, x2: bx.toFixed(1), y1: oy, y2: by.toFixed(1), stroke: "#1e293b", "stroke-width": 2.4 }));
      svgPend.appendChild(el("circle", { cx: ox, cy: oy, r: 4.5, fill: "#1e293b" }));
      svgPend.appendChild(el("circle", { cx: bx.toFixed(1), cy: by.toFixed(1), r: 12, fill: "#eff5ff", stroke: "#175cd3", "stroke-width": 2.6 }));

      // Labels
      svgPend.appendChild(el("text", { x: 24, y: 54, "font-size": 11.5, fill: "#1e293b", "font-weight": 600 }, `L = ${sol.l_m.toFixed(2)} m`));
      svgPend.appendChild(el("text", { x: 24, y: 74, "font-size": 11.5, fill: "#525866" }, `g = ${sol.g_mps2.toFixed(2)} m/s²`));
      svgPend.appendChild(el("text", { x: 24, y: 94, "font-size": 11.5, fill: "#087f5b", "font-weight": 600 }, `t = ${simTime.toFixed(2)} s`));
      svgPend.appendChild(el("text", { x: 210, y: 222, "font-size": 10.5, fill: "#525866", "text-anchor": "middle" }, "无空气阻力与铰链摩擦；动画相位按精确周期 T 同步"));
    }

    function drawErrorCurve(sol) {
      svgErr.innerHTML = "";
      const m = { l: 46, r: 16, t: 18, b: 36 };
      const w = 420 - m.l - m.r, h = 232 - m.t - m.b;
      const thMax = 75, eMax = 12.5;
      const sx = (th) => m.l + (th / thMax) * w;
      const sy = (err) => m.t + (1 - err / eMax) * h;

      svgErr.appendChild(el("rect", { x: m.l, y: m.t, width: w, height: h, fill: "#fafcff", stroke: "#dde3ea" }));
      [0, 1, 5, 10].forEach((ev) => {
        svgErr.appendChild(el("line", { x1: m.l, x2: m.l + w, y1: sy(ev), y2: sy(ev), stroke: ev === 1 ? "#087f5b" : "#e5eaf1", "stroke-dasharray": ev === 1 ? "4,3" : "" }));
        svgErr.appendChild(el("text", { x: m.l - 6, y: sy(ev) + 4, "font-size": 10.2, fill: ev === 1 ? "#087f5b" : "#525866", "text-anchor": "end" }, `${ev}%`));
      });
      [0, 15, 30, 45, 60, 75].forEach((tv) => {
        svgErr.appendChild(el("text", { x: sx(tv), y: m.t + h + 16, "font-size": 10.2, fill: "#525866", "text-anchor": "middle" }, `${tv}°`));
      });
      svgErr.appendChild(el("text", { x: m.l + w / 2, y: 224, "font-size": 10.5, fill: "#525866", "text-anchor": "middle" }, "释放角 θ₀（度）"));

      const pts = [];
      for (let td = 0; td <= thMax; td += 1.5) {
        const f = td === 0 ? 1 : 1 / window.VIRTUAL_LAB_BENCH.agm(1, Math.cos(0.5 * td * Math.PI / 180));
        pts.push(`${sx(td).toFixed(1)},${sy((f - 1) * 100).toFixed(1)}`);
      }
      svgErr.appendChild(el("polyline", { points: pts.join(" "), fill: "none", stroke: "#175cd3", "stroke-width": 2.3 }));
      svgErr.appendChild(el("circle", { cx: sx(sol.theta_deg), cy: sy(sol.err_pct), r: 5.5, fill: "#c2410c", stroke: "#fff", "stroke-width": 1.6 }));
      svgErr.appendChild(el("text", {
        x: sol.theta_deg > 50 ? sx(sol.theta_deg) - 10 : sx(sol.theta_deg) + 10,
        y: Math.max(m.t + 14, sy(sol.err_pct) - 12),
        "font-size": 10.8,
        fill: "#c2410c",
        "font-weight": 700,
        "text-anchor": sol.theta_deg > 50 ? "end" : "start",
        "paint-order": "stroke",
        stroke: "#fafcff",
        "stroke-width": 3.5,
      }, `+${sol.err_pct.toFixed(2)}%`));
      svgErr.appendChild(el("text", { x: m.l + w - 8, y: sy(1) + 13, "font-size": 10, fill: "#087f5b", "text-anchor": "end" }, "1% 误差线（≈ 23°）"));

      errTag.textContent = `偏差 +${sol.err_pct.toFixed(2)}%`;
      errNote.textContent = `精确周期 T = ${sol.t_exact_s.toFixed(4)} s；小角近似 T₀ = ${sol.t_lin_s.toFixed(4)} s（${sol.err_pct > 1 ? "已超出 1% 近似适用范围" : "处于小角近似有效区"}）。`;
    }

    function step(ts) {
      if (!playing) return;
      if (lastTs === null) lastTs = ts;
      const dt = Math.min(0.05, (ts - lastTs) / 1000);
      lastTs = ts;
      simTime += dt;
      const sol = api.getCurrentSol();
      drawPendulum(sol, angleAtTime(sol, simTime));
      rafId = requestAnimationFrame(step);
    }

    playBtn.addEventListener("click", () => {
      if (reducedMotion) {
        phaseLbl.textContent = "已遵循减少动态效果设置";
        return;
      }
      playing = !playing;
      lastTs = null;
      playBtn.textContent = playing ? "暂停摆动" : "继续自由摆动";
      phaseLbl.textContent = playing ? "自由摆动中" : "已暂停";
      if (playing) rafId = requestAnimationFrame(step);
      else if (rafId) { cancelAnimationFrame(rafId); rafId = null; }
    });

    resetBtn.addEventListener("click", () => {
      playing = false;
      if (rafId) { cancelAnimationFrame(rafId); rafId = null; }
      simTime = 0; lastTs = null;
      playBtn.textContent = "启动自由摆动（1× 实时）";
      phaseLbl.textContent = "静止于释放角";
      drawPendulum(api.getCurrentSol(), api.getCurrentSol().theta_deg * Math.PI / 180);
    });

    function update(sol) {
      const curTh = playing ? angleAtTime(sol, simTime) : (sol.theta_deg * Math.PI / 180);
      drawPendulum(sol, curTh);
      drawErrorCurve(sol);
    }

    return { update };
  },
};
