lab({
  continuous: true,
  controls: [
    ["方向 θ / °", 0, 360, 5, 45],
    ["横向系数 a", -2, 2, 0.5, 2],
  ],
  mount({ box, set, drag }) {
    drag((x, y) => {
      if (Math.hypot(x - 250, y - 130) > 10)
        set(0, ((Math.atan2(130 - y, x - 250) * 180) / Math.PI + 360) % 360);
    });
    const group = document.createElement("div");
    for (const [text, deg, a] of [
      ["反向", 0, -2],
      ["压到原点", 0, 0],
      ["任意方向？", 55, 1],
    ]) {
      const btn = document.createElement("button");
      btn.textContent = text;
      btn.onclick = () => {
        set(0, deg);
        set(1, a);
        Presentation.ease(box.querySelector("output"));
      };
      group.append(btn);
    }
    box.querySelector(".fields").after(group);
  },
  render(angle, a, base) {
    const x = Math.cos((angle * Math.PI) / 180),
      y = Math.sin((angle * Math.PI) / 180),
      d = (1 - a) * x * y;
    function arrow(x, y, c, dash = "") {
      const n = Math.hypot(x, y);
      if (n < 1e-8) return '<circle r="5" fill="' + c + '"/>';
      return (
        '<g transform="rotate(' +
        (-Math.atan2(y, x) * 180) / Math.PI +
        ')"><path d="M0 0H' +
        n * 55 +
        '" stroke="' +
        c +
        '" stroke-width="' +
        (dash ? 2 : 4) +
        '"' +
        (dash ? ' stroke-dasharray="' + dash + '"' : "") +
        '/><path d="M' +
        n * 55 +
        ' 0l-10 -6v12z" fill="' +
        c +
        '"/></g>'
      );
    }
    let ghost = "";
    if (base) {
      const [bdeg, ba] = base,
        bx = Math.cos((bdeg * Math.PI) / 180),
        by = Math.sin((bdeg * Math.PI) / 180);
      ghost =
        '<g opacity=".55">' +
        arrow(ba * bx, by, "#64748b", "5 4") +
        arrow(bx, by, "#94a3b8", "5 4") +
        "</g>";
    }
    const vx = a * x,
      vy = y,
      same = Math.abs(d) < 1e-8;
    const note = !same
      ? "不共线，阴影有面积。"
      : Math.hypot(vx, vy) < 1e-8
        ? "Ax 为零，原向量非零，λ = 0。"
        : (vx * x + vy * y < 0 ? "反向仍共线" : "同向共线") +
          "，λ = " +
          (vx * x + vy * y).toFixed(2) +
          "。";
    return {
      scene:
        '<g transform="translate(250 130)"><path d="M-140 0H140M0 -120V120" stroke="#8894a4"/>' +
        '<path d="M' +
        -116 * x +
        " " +
        116 * y +
        "L" +
        116 * x +
        " " +
        -116 * y +
        '" stroke="#525866" stroke-dasharray="4 5"/>' +
        '<polygon fill="#c2410c" fill-opacity=".18" stroke="#c2410c" stroke-dasharray="4 4" points="0,0 ' +
        55 * x +
        "," +
        -55 * y +
        " " +
        55 * (x + vx) +
        "," +
        -110 * y +
        " " +
        55 * vx +
        "," +
        -55 * y +
        '"/>' +
        ghost +
        arrow(vx, vy, "#c2410c") +
        arrow(x, y, "#175cd3") +
        '<circle cx="' +
        x * 55 +
        '" cy="' +
        -y * 55 +
        '" r="6" fill="white" stroke="#175cd3" stroke-width="3"/></g>',
      readout:
        "Ax = (" +
        (a * x).toFixed(2) +
        ", " +
        y.toFixed(2) +
        ")，行列式 " +
        d.toFixed(3) +
        "。" +
        note,
      values: [a * x, y, d],
    };
  },
});

(() => {
  const fig = document.querySelector("#eigen-start figure");
  if (!fig) return;
  const arrows = fig.querySelector("[data-vectors]"),
    caption = fig.querySelector("figcaption");
  const original = arrows.innerHTML,
    initial = caption.textContent;
  const buttons = Array.from(fig.querySelectorAll(".directions button"));
  buttons.forEach(
    (button, i) =>
      (button.onclick = () => {
        buttons.forEach((b) =>
          b.setAttribute("aria-pressed", String(b === button)),
        );
        arrows.innerHTML =
          i === 0
            ? original
            : '<path d="M30 200H470" stroke="#65738a" stroke-dasharray="6 6" stroke-width="2"/>' +
              '<path d="M130 200H298l-13 -7m13 7-13 7" stroke="#175cd3" fill="none" stroke-width="4"/><text x="290" y="177" fill="#175cd3">x</text>' +
              (i === 1
                ? '<path d="M130 200H46l13 -7m-13 7 13 7" stroke="#c2410c" fill="none" stroke-width="4"/><text x="36" y="177" fill="#c2410c">Ax</text>'
                : '<circle cx="130" cy="200" r="7" fill="#c2410c"/><text x="90" y="166" fill="#c2410c">Ax = 0</text>');
        caption.textContent = [
          initial,
          "a = −½。长度减半、方向反转，仍在同一条直线上。",
          "a = 0。横轴上的向量变到原点，原向量仍然非零。",
        ][i];
        fig
          .querySelector("svg")
          .setAttribute("aria-label", caption.textContent);
        Presentation.ease(arrows, 1, 6, 210);
      }),
  );
})();
