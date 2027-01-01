window.VIRTUAL_LAB_BENCH = {
  solve(p) {
    const vs = Number(p.v_source || 5.0);
    const f = Number(p.f_hz), r = Number(p.r_ohm), lMh = Number(p.l_mh), cUf = Number(p.c_uf);
    const L = lMh * 1e-3, C = cUf * 1e-6;
    const w = 2 * Math.PI * f;
    const xl = w * L, xc = 1 / (w * C);
    const xNet = xl - xc;
    const z = Math.hypot(r, xNet);
    const phiRad = Math.atan2(xNet, r);
    const iA = vs / z;
    return {
      f_hz: f, r_ohm: r, l_mh: lMh, c_uf: cUf, v_source: vs,
      xl_ohm: xl, xc_ohm: xc, z_ohm: z,
      phi_rad: phiRad, phi_deg: phiRad * 180 / Math.PI,
      i_ma: iA * 1000, v_r: iA * r, v_l: iA * xl, v_c: iA * xc, v_lc: iA * Math.abs(xNet),
      f0_hz: 1 / (2 * Math.PI * Math.sqrt(L * C)),
      q_factor: (1 / r) * Math.sqrt(L / C),
      bw_hz: r / (2 * Math.PI * L),
    };
  },

  formatSummary(trials, refSol) {
    const peak = trials.reduce((a, b) => (b.i_ma > a.i_ma ? b : a));
    return `控制变量保持恒定，已跨 f₀ ≈ ${refSol.f0_hz.toFixed(1)} Hz 两侧采样；记录中最大电流 ${peak.i_ma.toFixed(2)} mA（位于 f = ${peak.f_hz} Hz，理论 Q = ${refSol.q_factor.toFixed(2)}，Δf = ${refSol.bw_hz.toFixed(1)} Hz）。`;
  },

  mountApparatus(container, api) {
    let probe = "vl";
    const el = api.el;
    container.innerHTML = `
      <div class="bench-grid">
        <div class="panel">
          <div class="panel-title"><span>RLC 串联原理图与探针位置</span><span id="probe-label" style="color:var(--warm); font-size:12.5px;"></span></div>
          <svg id="svg-schem" viewBox="0 0 420 220" role="img" aria-label="RLC 串联电路原理图与表笔探针"></svg>
          <div class="probe-row" id="probe-row" role="group" aria-label="切换测量探针">
            <button type="button" data-probe="vr">测 V_R</button>
            <button type="button" data-probe="vl" class="active">测 V_L</button>
            <button type="button" data-probe="vc">测 V_C</button>
            <button type="button" data-probe="vlc">测 V_LC</button>
            <button type="button" data-probe="i">测电流 I</button>
          </div>
        </div>
        <div class="panel">
          <div class="panel-title"><span>双踪稳态示波器（CH1 蓝：电源 Vs，CH2 橙：当前探针）</span><span id="phase-tag" style="font-size:12.5px; color:var(--muted);"></span></div>
          <svg id="svg-scope" viewBox="0 0 420 220" role="img" aria-label="双踪稳态正弦波形示波器"></svg>
          <p class="sec-sub" style="margin:6px 0 0; font-size:12.5px;" id="scope-note"></p>
        </div>
      </div>
    `;

    const svgSchem = container.querySelector("#svg-schem");
    const svgScope = container.querySelector("#svg-scope");
    const probeLabel = container.querySelector("#probe-label");
    const phaseTag = container.querySelector("#phase-tag");
    const scopeNote = container.querySelector("#scope-note");
    const probeRow = container.querySelector("#probe-row");

    probeRow.addEventListener("click", (e) => {
      const b = e.target.closest("button[data-probe]");
      if (!b) return;
      probe = b.dataset.probe;
      probeRow.querySelectorAll("button").forEach((x) => x.classList.toggle("active", x === b));
      update(api.getCurrentSol(), api.getState());
    });

    function drawSchem(st, vs) {
      svgSchem.innerHTML = "";
      svgSchem.appendChild(el("path", { d: "M82,70 H122 M182,70 H218 M298,70 H332 M372,70 H384 V165 H82 V142 M82,98 V70", fill: "none", stroke: "#1e293b", "stroke-width": 2.4 }));
      svgSchem.appendChild(el("circle", { cx: 82, cy: 120, r: 22, fill: "#eff5ff", stroke: "#175cd3", "stroke-width": 2.2 }));
      svgSchem.appendChild(el("path", { d: "M70,120 Q76,108 82,120 T94,120", fill: "none", stroke: "#175cd3", "stroke-width": 2 }));
      svgSchem.appendChild(el("text", { x: 52, y: 124, "font-size": 11.5, fill: "#175cd3", "text-anchor": "end", "font-weight": 600 }, `Vs=${vs}V`));
      svgSchem.appendChild(el("rect", { x: 122, y: 58, width: 60, height: 24, rx: 3, fill: "#fff", stroke: probe === "vr" ? "#c2410c" : "#1e293b", "stroke-width": probe === "vr" ? 2.8 : 2 }));
      svgSchem.appendChild(el("text", { x: 152, y: 49, "font-size": 11.5, fill: "#1e293b", "text-anchor": "middle", "font-weight": 600 }, `R=${st.r_ohm}Ω`));
      svgSchem.appendChild(el("path", { d: "M218,70 Q228,48 238,70 Q248,48 258,70 Q268,48 278,70 Q288,48 298,70", fill: "none", stroke: probe === "vl" || probe === "vlc" ? "#c2410c" : "#1e293b", "stroke-width": probe === "vl" || probe === "vlc" ? 2.8 : 2.2 }));
      svgSchem.appendChild(el("text", { x: 258, y: 49, "font-size": 11.5, fill: "#1e293b", "text-anchor": "middle", "font-weight": 600 }, `L=${st.l_mh}mH`));
      svgSchem.appendChild(el("line", { x1: 332, x2: 332, y1: 52, y2: 88, stroke: probe === "vc" || probe === "vlc" ? "#c2410c" : "#1e293b", "stroke-width": 3 }));
      svgSchem.appendChild(el("line", { x1: 344, x2: 344, y1: 52, y2: 88, stroke: probe === "vc" || probe === "vlc" ? "#c2410c" : "#1e293b", "stroke-width": 3 }));
      svgSchem.appendChild(el("line", { x1: 344, x2: 372, y1: 70, y2: 70, stroke: "#1e293b", "stroke-width": 2.4 }));
      svgSchem.appendChild(el("text", { x: 338, y: 44, "font-size": 11.5, fill: "#1e293b", "text-anchor": "middle", "font-weight": 600 }, `C=${Number(st.c_uf).toFixed(2)}μF`));

      const spans = {
        vr: [116, 188, "跨接电阻 R"],
        vl: [212, 304, "跨接电感 L"],
        vc: [322, 356, "跨接电容 C"],
        vlc: [212, 356, "跨接 L+C 串联段"],
        i: [190, 208, "串联电流采样"],
      };
      const [x1, x2, lbl] = spans[probe];
      probeLabel.textContent = "探针：" + lbl;
      if (probe !== "i") {
        svgSchem.appendChild(el("path", { d: `M${x1},70 V118 H${(x1 + x2) / 2 - 14} M${x2},70 V118 H${(x1 + x2) / 2 + 14}`, fill: "none", stroke: "#c2410c", "stroke-width": 1.8, "stroke-dasharray": "4,3" }));
        svgSchem.appendChild(el("circle", { cx: (x1 + x2) / 2, cy: 118, r: 14, fill: "#fff7ed", stroke: "#c2410c", "stroke-width": 2 }));
        svgSchem.appendChild(el("text", { x: (x1 + x2) / 2, y: 122, "font-size": 12, fill: "#c2410c", "font-weight": 700, "text-anchor": "middle" }, "V"));
        svgSchem.appendChild(el("circle", { cx: x1, cy: 70, r: 4, fill: "#c2410c" }));
        svgSchem.appendChild(el("circle", { cx: x2, cy: 70, r: 4, fill: "#c2410c" }));
      } else {
        svgSchem.appendChild(el("circle", { cx: 190, cy: 165, r: 14, fill: "#fff7ed", stroke: "#c2410c", "stroke-width": 2 }));
        svgSchem.appendChild(el("text", { x: 190, y: 169, "font-size": 12, fill: "#c2410c", "font-weight": 700, "text-anchor": "middle" }, "A"));
        svgSchem.appendChild(el("path", { d: "M150,165 h20 l-5,-4 m5,4 l-5,4", fill: "none", stroke: "#c2410c", "stroke-width": 2 }));
      }
      svgSchem.appendChild(el("text", { x: 210, y: 204, "font-size": 11, fill: "#525866", "text-anchor": "middle" }, "理想串联 RLC（忽略电感 ESR 与寄生参数）"));
    }

    function drawScope(sol) {
      svgScope.innerHTML = "";
      const vs = sol.v_source;
      const m = { l: 38, r: 12, t: 16, b: 26 };
      const w = 420 - m.l - m.r, h = 220 - m.t - m.b;
      const midY = m.t + h / 2;
      svgScope.appendChild(el("rect", { x: m.l, y: m.t, width: w, height: h, fill: "#fafcff", stroke: "#dde3ea" }));
      for (let i = 1; i < 4; i++) {
        const x = m.l + (w * i) / 4;
        svgScope.appendChild(el("line", { x1: x, x2: x, y1: m.t, y2: m.t + h, stroke: "#e5eaf1" }));
      }
      svgScope.appendChild(el("line", { x1: m.l, x2: m.l + w, y1: midY, y2: midY, stroke: "#94a3b8", "stroke-dasharray": "3,3" }));

      let ch2Amp = sol.v_l, ch2Phase = -sol.phi_rad + Math.PI / 2, ch2Name = "VL(t)", unit = "V";
      if (probe === "vr") { ch2Amp = sol.v_r; ch2Phase = -sol.phi_rad; ch2Name = "VR(t)"; }
      else if (probe === "vc") { ch2Amp = sol.v_c; ch2Phase = -sol.phi_rad - Math.PI / 2; ch2Name = "VC(t)"; }
      else if (probe === "vlc") { ch2Amp = sol.v_lc; ch2Phase = -sol.phi_rad + (sol.xl_ohm >= sol.xc_ohm ? Math.PI / 2 : -Math.PI / 2); ch2Name = "VLC(t)"; }
      else if (probe === "i") { ch2Amp = sol.i_ma; ch2Phase = -sol.phi_rad; ch2Name = "i(t)"; unit = "mA"; }

      const scaleNorm = probe === "i" ? Math.max(120, ch2Amp * 1.1) : Math.max(8, vs * 1.2, ch2Amp * 1.12);
      const vsScale = Math.max(8, vs * 1.2, probe === "i" ? vs * 1.2 : ch2Amp * 1.12);
      const pts1 = [], pts2 = [];
      for (let s = 0; s <= 120; s++) {
        const th = (s / 120) * Math.PI * 4;
        const x = m.l + (s / 120) * w;
        const y1 = midY - (vs * Math.sin(th) / vsScale) * (h * 0.44);
        const y2 = midY - (ch2Amp * Math.sin(th + ch2Phase) / scaleNorm) * (h * 0.44);
        pts1.push(`${x.toFixed(1)},${y1.toFixed(1)}`);
        pts2.push(`${x.toFixed(1)},${y2.toFixed(1)}`);
      }
      svgScope.appendChild(el("polyline", { points: pts1.join(" "), fill: "none", stroke: "#175cd3", "stroke-width": 2 }));
      svgScope.appendChild(el("polyline", { points: pts2.join(" "), fill: "none", stroke: "#c2410c", "stroke-width": 2.1 }));
      svgScope.appendChild(el("text", { x: m.l + w / 2, y: 210, "font-size": 10.5, fill: "#525866", "text-anchor": "middle" }, "显示 2 个稳态周期（纵轴自动缩放以便读相位）"));
      svgScope.appendChild(el("text", { x: m.l - 5, y: m.t + 10, "font-size": 10, fill: "#525866", "text-anchor": "end" }, "+"));
      svgScope.appendChild(el("text", { x: m.l - 5, y: m.t + h, "font-size": 10, fill: "#525866", "text-anchor": "end" }, "−"));
      phaseTag.textContent = `φ = ${sol.phi_deg >= 0 ? "+" : ""}${sol.phi_deg.toFixed(1)}°`;
      scopeNote.textContent = `CH2（${ch2Name}）有效值 = ${ch2Amp.toFixed(2)} ${unit}；${sol.phi_deg > 1 ? "感性（电流滞后）" : sol.phi_deg < -1 ? "容性（电流超前）" : "接近谐振（同相）"}`;
    }

    function update(sol, st) {
      drawSchem(st, sol.v_source);
      drawScope(sol);
    }

    return { update };
  },
};
