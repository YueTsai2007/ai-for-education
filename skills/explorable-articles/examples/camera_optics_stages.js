window.EXPLORABLE_STAGES = window.EXPLORABLE_STAGES || {};

(function () {
  const AXIS_Y = 140, BARRIER_X = 430, PX_PER_MM_X = 1.55, PX_PER_MM_Y = 2.6;

  function drawCommonAxis(svg, kit) {
    svg.appendChild(kit.el("line", { x1: 20, x2: kit.W - 20, y1: AXIS_Y, y2: AXIS_Y, stroke: "#cbd5e1", "stroke-dasharray": "5,5", "stroke-width": 1 }));
    svg.appendChild(kit.el("text", { x: kit.W - 24, y: AXIS_Y - 8, "font-size": 10.5, fill: "#64748b", "text-anchor": "end" }, "光轴"));
  }

  function drawSensor(svg, kit, sx, label, blurRanges = []) {
    svg.appendChild(kit.el("rect", { x: sx - 3, y: AXIS_Y - 96, width: 6, height: 192, rx: 2, fill: "#1e293b" }));
    blurRanges.forEach(([y1, y2, col]) => {
      const ya = Math.max(AXIS_Y - 95, Math.min(y1, y2));
      const yb = Math.min(AXIS_Y + 95, Math.max(y1, y2));
      svg.appendChild(kit.el("line", { x1: sx - 6, x2: sx - 6, y1: ya, y2: Math.max(ya + 2, yb), stroke: col, "stroke-width": 5, "stroke-linecap": "round", opacity: 0.78 }));
    });
    svg.appendChild(kit.el("text", { x: sx, y: AXIS_Y + 114, "font-size": 11.5, fill: "#1e293b", "font-weight": 600, "text-anchor": "middle" }, label));
    const handle = kit.el("circle", { cx: sx, cy: AXIS_Y - 102, r: 7, fill: "#eff5ff", stroke: "#175cd3", "stroke-width": 2, class: "drag-handle" });
    handle.setAttribute("data-handle", "sensor");
    svg.appendChild(handle);
  }

  window.EXPLORABLE_STAGES["bare-sensor"] = function (ctx) {
    const { fid, state, svg, ctrls, kit, markActivePreset } = ctx;
    const sSi = kit.makeSlider(ctrls, "传感器距离 s_i", 30, 120, 1, state.si_mm, (v) => `${v.toFixed(0)} mm`, (v) => {
      state.si_mm = v; markActivePreset(fid, ""); render();
    });
    const toggleRow = document.createElement("div");
    toggleRow.className = "ctrl"; toggleRow.style.display = "flex"; toggleRow.style.gap = "8px"; toggleRow.style.alignItems = "flex-end";
    const bTop = document.createElement("button"); bTop.type = "button"; bTop.className = "preset-btn";
    const bBot = document.createElement("button"); bBot.type = "button"; bBot.className = "preset-btn";
    bTop.addEventListener("click", () => { state.top_on = state.top_on ? 0 : 1; markActivePreset(fid, ""); render(); });
    bBot.addEventListener("click", () => { state.bottom_on = state.bottom_on ? 0 : 1; markActivePreset(fid, ""); render(); });
    toggleRow.appendChild(bTop); toggleRow.appendChild(bBot); ctrls.appendChild(toggleRow);

    function render() {
      const st = ctx.getState();
      sSi.sync(st.si_mm);
      bTop.classList.toggle("active", !!st.top_on); bTop.textContent = st.top_on ? "顶部物点：开" : "顶部物点：关";
      bBot.classList.toggle("active", !!st.bottom_on); bBot.textContent = st.bottom_on ? "底部物点：开" : "底部物点：关";
      svg.innerHTML = ""; drawCommonAxis(svg, kit);
      const ox = BARRIER_X - st.so_mm * PX_PER_MM_X, sx = BARRIER_X + st.si_mm * PX_PER_MM_X;
      const yTop = AXIS_Y - 16 * PX_PER_MM_Y, yBot = AXIS_Y + 16 * PX_PER_MM_Y;
      [-78, -39, 0, 39, 78].forEach((dy) => {
        if (st.top_on) svg.appendChild(kit.el("line", { x1: ox, y1: yTop, x2: sx - 3, y2: AXIS_Y + dy, stroke: "#175cd3", "stroke-width": 1.3, opacity: 0.45 }));
        if (st.bottom_on) svg.appendChild(kit.el("line", { x1: ox, y1: yBot, x2: sx - 3, y2: AXIS_Y + dy, stroke: "#c2410c", "stroke-width": 1.3, opacity: 0.45 }));
      });
      if (st.top_on) svg.appendChild(kit.el("circle", { cx: ox, cy: yTop, r: 6, fill: "#175cd3" }));
      if (st.bottom_on) svg.appendChild(kit.el("circle", { cx: ox, cy: yBot, r: 6, fill: "#c2410c" }));
      svg.appendChild(kit.el("text", { x: ox, y: AXIS_Y + 112, "font-size": 11.5, fill: "#334155", "text-anchor": "middle" }, "物体 (无挡板)"));
      const bands = [];
      if (st.top_on) bands.push([AXIS_Y - 82, AXIS_Y + 82, "#175cd3"]);
      if (st.bottom_on) bands.push([AXIS_Y - 80, AXIS_Y + 80, "#c2410c"]);
      drawSensor(svg, kit, sx, `传感器 (s_i=${st.si_mm.toFixed(0)}mm)`, bands);
      kit.setReadout(fid, [["空间分辨", st.top_on && st.bottom_on ? "完全混叠（0%）" : "单点铺满全屏"], ["相对进光量", "100%（无遮挡）"], ["提示", "点击蓝色/橙色开关或拖动传感器圆柄"]]);
    }
    kit.attachDrag(svg, (h, vx) => {
      if (h === "sensor") { ctx.getState().si_mm = Math.round(Math.max(30, Math.min(120, (vx - BARRIER_X) / PX_PER_MM_X))); markActivePreset(fid, ""); render(); }
    });
    return render;
  };

  window.EXPLORABLE_STAGES["pinhole"] = function (ctx) {
    const { fid, state, svg, ctrls, kit, markActivePreset } = ctx;
    const sD = kit.makeSlider(ctrls, "针孔直径 d", 2, 24, 0.5, state.d_mm, (v) => `${v.toFixed(1)} mm`, (v) => { ctx.getState().d_mm = v; markActivePreset(fid, ""); render(); });
    const sSi = kit.makeSlider(ctrls, "像距 s_i", 30, 120, 1, state.si_mm, (v) => `${v.toFixed(0)} mm`, (v) => { ctx.getState().si_mm = v; markActivePreset(fid, ""); render(); });
    function render() {
      const st = ctx.getState(); sD.sync(st.d_mm); sSi.sync(st.si_mm);
      svg.innerHTML = ""; drawCommonAxis(svg, kit);
      const ox = BARRIER_X - st.so_mm * PX_PER_MM_X, sx = BARRIER_X + st.si_mm * PX_PER_MM_X;
      const yTop = AXIS_Y - 16 * PX_PER_MM_Y, yBot = AXIS_Y + 16 * PX_PER_MM_Y, halfHolePx = (st.d_mm / 2) * PX_PER_MM_Y;
      const rayEndY = (y0, yh) => y0 + ((yh - y0) * (sx - ox)) / (BARRIER_X - ox);
      const ty1 = rayEndY(yTop, AXIS_Y - halfHolePx), ty2 = rayEndY(yTop, AXIS_Y + halfHolePx);
      const by1 = rayEndY(yBot, AXIS_Y - halfHolePx), by2 = rayEndY(yBot, AXIS_Y + halfHolePx);
      svg.appendChild(kit.el("polygon", { points: `${ox},${yTop} ${BARRIER_X},${AXIS_Y - halfHolePx} ${sx - 3},${ty1} ${sx - 3},${ty2} ${BARRIER_X},${AXIS_Y + halfHolePx}`, fill: "#175cd3", opacity: 0.22 }));
      svg.appendChild(kit.el("polygon", { points: `${ox},${yBot} ${BARRIER_X},${AXIS_Y - halfHolePx} ${sx - 3},${by1} ${sx - 3},${by2} ${BARRIER_X},${AXIS_Y + halfHolePx}`, fill: "#c2410c", opacity: 0.2 }));
      svg.appendChild(kit.el("rect", { x: BARRIER_X - 4, y: 26, width: 8, height: Math.max(4, AXIS_Y - halfHolePx - 26), fill: "#334155" }));
      svg.appendChild(kit.el("rect", { x: BARRIER_X - 4, y: AXIS_Y + halfHolePx, width: 8, height: Math.max(4, kit.H - 26 - (AXIS_Y + halfHolePx)), fill: "#334155" }));
      const dh = kit.el("circle", { cx: BARRIER_X, cy: AXIS_Y - halfHolePx, r: 6.5, fill: "#fff7ed", stroke: "#c2410c", "stroke-width": 2, class: "drag-handle-y" });
      dh.setAttribute("data-handle", "hole"); svg.appendChild(dh);
      svg.appendChild(kit.el("text", { x: BARRIER_X, y: 18, "font-size": 11, fill: "#334155", "text-anchor": "middle" }, `挡板 d=${st.d_mm.toFixed(1)}mm`));
      svg.appendChild(kit.el("circle", { cx: ox, cy: yTop, r: 5.5, fill: "#175cd3" }));
      svg.appendChild(kit.el("circle", { cx: ox, cy: yBot, r: 5.5, fill: "#c2410c" }));
      svg.appendChild(kit.el("text", { x: ox, y: AXIS_Y + 112, "font-size": 11, fill: "#334155", "text-anchor": "middle" }, `物距 s_o=${st.so_mm}mm`));
      drawSensor(svg, kit, sx, `传感器 (s_i=${st.si_mm.toFixed(0)}mm)`, [[ty1, ty2, "#175cd3"], [by1, by2, "#c2410c"]]);
      const blur = st.d_mm * (st.so_mm + st.si_mm) / st.so_mm, flux = Math.pow(st.d_mm / 24.0, 2) * 100;
      kit.setReadout(fid, [["孔径 d", `${st.d_mm.toFixed(1)} mm`], ["单点模糊斑 b", `${blur.toFixed(2)} mm`], ["相对集光通量", `${flux.toFixed(1)}%`], ["交互", "可上下拖橙色孔缘圆点"]]);
    }
    kit.attachDrag(svg, (h, vx, vy) => {
      const st = ctx.getState();
      if (h === "hole") { st.d_mm = Math.round(Math.max(2, Math.min(24, (Math.abs(AXIS_Y - vy) / PX_PER_MM_Y) * 2)) * 2) / 2; markActivePreset(fid, ""); render(); }
      else if (h === "sensor") { st.si_mm = Math.round(Math.max(30, Math.min(120, (vx - BARRIER_X) / PX_PER_MM_X))); markActivePreset(fid, ""); render(); }
    });
    return render;
  };

  window.EXPLORABLE_STAGES["thin-lens"] = function (ctx) {
    const { fid, state, svg, ctrls, kit, markActivePreset } = ctx;
    const sSo = kit.makeSlider(ctrls, "物距 s_o", 75, 250, 1, state.so_mm, (v) => `${v.toFixed(0)} mm`, (v) => { ctx.getState().so_mm = v; markActivePreset(fid, ""); render(); });
    const sSen = kit.makeSlider(ctrls, "传感器位置 s_sensor", 55, 160, 0.5, state.sensor_mm, (v) => `${v.toFixed(1)} mm`, (v) => { ctx.getState().sensor_mm = v; markActivePreset(fid, ""); render(); });
    function render() {
      const st = ctx.getState(); sSo.sync(st.so_mm); sSen.sync(st.sensor_mm);
      const f = st.f_mm, D = f / st.f_number, si = (f * st.so_mm) / (st.so_mm - f), mag = -si / st.so_mm, coc = D * Math.abs(st.sensor_mm - si) / si;
      svg.innerHTML = ""; drawCommonAxis(svg, kit);
      const lx = BARRIER_X, ox = lx - st.so_mm * PX_PER_MM_X, ix = Math.min(kit.W - 22, lx + si * PX_PER_MM_X), sx = Math.min(kit.W - 22, lx + st.sensor_mm * PX_PER_MM_X);
      const objH = 18 * PX_PER_MM_Y, oy = AXIS_Y - objH, iy = AXIS_Y - objH * mag, halfLens = (D / 2) * 2.1;
      [lx - f * PX_PER_MM_X, lx + f * PX_PER_MM_X].forEach((fx, idx) => {
        svg.appendChild(kit.el("circle", { cx: fx, cy: AXIS_Y, r: 3.5, fill: "#087f5b" }));
        svg.appendChild(kit.el("text", { x: fx, y: AXIS_Y + 18, "font-size": 10.5, fill: "#087f5b", "text-anchor": "middle" }, idx === 0 ? "F" : "F'"));
      });
      const yAtSen = (yl) => yl + ((iy - yl) * (sx - lx)) / Math.max(1, ix - lx);
      const syTop = yAtSen(AXIS_Y - halfLens), syBot = yAtSen(AXIS_Y + halfLens);
      svg.appendChild(kit.el("polygon", { points: `${ox},${oy} ${lx},${AXIS_Y - halfLens} ${sx},${syTop} ${sx},${syBot} ${lx},${AXIS_Y + halfLens}`, fill: "#175cd3", opacity: 0.16 }));
      [AXIS_Y - halfLens, AXIS_Y, AXIS_Y + halfLens].forEach((yl) => {
        svg.appendChild(kit.el("line", { x1: ox, y1: oy, x2: lx, y2: yl, stroke: "#175cd3", "stroke-width": 1.35 }));
        svg.appendChild(kit.el("line", { x1: lx, y1: yl, x2: Math.max(ix, sx), y2: yl + ((iy - yl) * (Math.max(ix, sx) - lx)) / Math.max(1, ix - lx), stroke: coc < 0.25 ? "#087f5b" : "#c2410c", "stroke-width": 1.35 }));
      });
      svg.appendChild(kit.el("path", { d: `M${lx},${AXIS_Y - halfLens - 8} Q${lx + 16},${AXIS_Y} ${lx},${AXIS_Y + halfLens + 8} Q${lx - 16},${AXIS_Y} ${lx},${AXIS_Y - halfLens - 8}Z`, fill: "#e0f2fe", stroke: "#0284c7", "stroke-width": 2 }));
      svg.appendChild(kit.el("text", { x: lx, y: AXIS_Y - halfLens - 16, "font-size": 11, fill: "#0369a1", "text-anchor": "middle" }, `薄透镜 f=${f}mm`));
      svg.appendChild(kit.el("line", { x1: ix, x2: ix, y1: 30, y2: kit.H - 30, stroke: "#087f5b", "stroke-dasharray": "4,4", "stroke-width": 1.6 }));
      svg.appendChild(kit.el("text", { x: ix, y: 22, "font-size": 10.5, fill: "#087f5b", "text-anchor": "middle" }, `像面 s_i=${si.toFixed(1)}`));
      svg.appendChild(kit.el("line", { x1: ox, x2: ox, y1: AXIS_Y, y2: oy, stroke: "#175cd3", "stroke-width": 3 }));
      const oh = kit.el("circle", { cx: ox, cy: oy, r: 7, fill: "#175cd3", stroke: "#fff", "stroke-width": 2, class: "drag-handle" });
      oh.setAttribute("data-handle", "obj"); svg.appendChild(oh);
      svg.appendChild(kit.el("text", { x: ox, y: AXIS_Y + 112, "font-size": 11, fill: "#175cd3", "text-anchor": "middle" }, `s_o=${st.so_mm.toFixed(0)}mm`));
      drawSensor(svg, kit, sx, `传感器 (${st.sensor_mm.toFixed(1)}mm)`, [[syTop, syBot, coc < 0.25 ? "#087f5b" : "#c2410c"]]);
      kit.setReadout(fid, [["理论像距 s_i", `${si.toFixed(2)} mm`], ["放大率 m", `${mag.toFixed(2)}`], ["弥散圆 c", `${coc.toFixed(2)} mm`], ["合焦状态", coc < 0.25 ? "清晰合焦" : "失焦弥散"]]);
    }
    kit.attachDrag(svg, (h, vx) => {
      const st = ctx.getState();
      if (h === "obj") { st.so_mm = Math.round(Math.max(75, Math.min(250, (BARRIER_X - vx) / PX_PER_MM_X))); markActivePreset(fid, ""); render(); }
      else if (h === "sensor") { st.sensor_mm = Math.round(Math.max(55, Math.min(160, (vx - BARRIER_X) / PX_PER_MM_X)) * 2) / 2; markActivePreset(fid, ""); render(); }
    });
    return render;
  };

  window.EXPLORABLE_STAGES["aperture-dof"] = function (ctx) {
    const { fid, state, svg, ctrls, kit, markActivePreset } = ctx;
    const sN = kit.makeSlider(ctrls, "光圈值 N (f/N)", 1.4, 16, 0.2, state.f_number, (v) => `f/${v.toFixed(1)}`, (v) => { ctx.getState().f_number = v; markActivePreset(fid, ""); render(); });
    const sObj = kit.makeSlider(ctrls, "背景物点距离 s_o", 75, 260, 1, state.test_so_mm, (v) => `${v.toFixed(0)} mm`, (v) => { ctx.getState().test_so_mm = v; markActivePreset(fid, ""); render(); });
    function render() {
      const st = ctx.getState(); sN.sync(st.f_number); sObj.sync(st.test_so_mm);
      const f = st.f_mm, senMm = (f * st.focus_so_mm) / (st.focus_so_mm - f), si = (f * st.test_so_mm) / (st.test_so_mm - f), D = f / st.f_number;
      const coc = D * Math.abs(senMm - si) / si, flux = Math.pow(1.4 / st.f_number, 2) * 100;
      svg.innerHTML = ""; drawCommonAxis(svg, kit);
      const lx = BARRIER_X, maxLensPx = 76, openHalfPx = Math.max(5, Math.min(maxLensPx, (D / (f / 1.4)) * maxLensPx));
      const ox = lx - st.test_so_mm * PX_PER_MM_X, fxObj = lx - st.focus_so_mm * PX_PER_MM_X;
      const ix = Math.min(kit.W - 22, lx + si * PX_PER_MM_X), sx = Math.min(kit.W - 22, lx + senMm * PX_PER_MM_X);
      const yLT = AXIS_Y - openHalfPx, yLB = AXIS_Y + openHalfPx;
      const syT = yLT + ((AXIS_Y - yLT) * (sx - lx)) / Math.max(1, ix - lx), syB = yLB + ((AXIS_Y - yLB) * (sx - lx)) / Math.max(1, ix - lx);
      svg.appendChild(kit.el("polygon", { points: `${ox},${AXIS_Y} ${lx},${yLT} ${sx},${syT} ${sx},${syB} ${lx},${yLB}`, fill: "#c2410c", opacity: 0.2 }));
      [[ox, AXIS_Y, lx, yLT], [ox, AXIS_Y, lx, yLB], [lx, yLT, sx, syT], [lx, yLB, sx, syB]].forEach(([x1, y1, x2, y2]) => svg.appendChild(kit.el("line", { x1, y1, x2, y2, stroke: "#c2410c", "stroke-width": 1.3 })));
      svg.appendChild(kit.el("path", { d: `M${lx},${AXIS_Y - maxLensPx} Q${lx + 15},${AXIS_Y} ${lx},${AXIS_Y + maxLensPx} Q${lx - 15},${AXIS_Y} ${lx},${AXIS_Y - maxLensPx}Z`, fill: "#e0f2fe", stroke: "#0284c7", "stroke-width": 1.8 }));
      svg.appendChild(kit.el("rect", { x: lx - 10, y: AXIS_Y - maxLensPx - 6, width: 20, height: Math.max(0, maxLensPx - openHalfPx + 6), fill: "#1e293b", rx: 2 }));
      svg.appendChild(kit.el("rect", { x: lx - 10, y: AXIS_Y + openHalfPx, width: 20, height: Math.max(0, maxLensPx - openHalfPx + 6), fill: "#1e293b", rx: 2 }));
      svg.appendChild(kit.el("text", { x: lx, y: 24, "font-size": 11, fill: "#1e293b", "text-anchor": "middle" }, `光圈 f/${st.f_number.toFixed(1)} (D=${D.toFixed(1)}mm)`));
      svg.appendChild(kit.el("circle", { cx: fxObj, cy: AXIS_Y, r: 4.5, fill: "#087f5b" }));
      svg.appendChild(kit.el("text", { x: fxObj, y: AXIS_Y + 20, "font-size": 10.5, fill: "#087f5b", "text-anchor": "middle" }, "对焦点(120mm)"));
      svg.appendChild(kit.el("line", { x1: ix, x2: ix, y1: 42, y2: kit.H - 36, stroke: "#c2410c", "stroke-dasharray": "4,4", "stroke-width": 1.4 }));
      svg.appendChild(kit.el("text", { x: ix, y: 36, "font-size": 10, fill: "#c2410c", "text-anchor": "middle" }, `s_i=${si.toFixed(1)}`));
      const oh = kit.el("circle", { cx: ox, cy: AXIS_Y, r: 7, fill: "#c2410c", stroke: "#fff", "stroke-width": 2, class: "drag-handle" });
      oh.setAttribute("data-handle", "testobj"); svg.appendChild(oh);
      svg.appendChild(kit.el("text", { x: ox, y: AXIS_Y - 14, "font-size": 11, fill: "#c2410c", "text-anchor": "middle" }, `背景点 ${st.test_so_mm}mm`));
      svg.appendChild(kit.el("rect", { x: sx - 3, y: AXIS_Y - 90, width: 6, height: 180, rx: 2, fill: "#1e293b" }));
      svg.appendChild(kit.el("line", { x1: sx - 6, x2: sx - 6, y1: Math.min(syT, syB), y2: Math.max(Math.min(syT, syB) + 2, Math.max(syT, syB)), stroke: "#c2410c", "stroke-width": 5, "stroke-linecap": "round" }));
      svg.appendChild(kit.el("text", { x: sx, y: AXIS_Y + 110, "font-size": 11, fill: "#1e293b", "font-weight": 600, "text-anchor": "middle" }, `锁定传感器 (${senMm.toFixed(1)}mm)`));
      kit.setReadout(fid, [["光圈 f/N", `f/${st.f_number.toFixed(1)}`], ["通光直径 D", `${D.toFixed(2)} mm`], ["背景弥散圆 c", `${coc.toFixed(2)} mm`], ["相对进光量", `${flux.toFixed(1)}%`]]);
    }
    kit.attachDrag(svg, (h, vx) => {
      if (h === "testobj") { ctx.getState().test_so_mm = Math.round(Math.max(75, Math.min(260, (BARRIER_X - vx) / PX_PER_MM_X))); markActivePreset(fid, ""); render(); }
    });
    return render;
  };
})();
