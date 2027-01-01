(() => {
  const $ = (id) => document.getElementById(id),
    frame = CourseSolid($("solid"));
  const beats = [
    [
      "转动光纤，纤芯真的变粗了吗？",
      "横向拖动模型，或点“正看端面”。留意白线和 V 值。",
      "斜着看，圆变成椭圆。改变的只是投影，半径和允许传播的模式都没变。",
    ],
    [
      "哪一段长度决定模式的多少？",
      "白线从圆心到纤芯边缘，只量半径。切去一段均匀光纤，比较前后的 V。",
      "V 衡量横向尺寸相对于波长有多大。轴向长度没有出现在式子里。",
    ],
    [
      "纤芯变粗，什么时候多出高阶模？",
      "固定波长，把半径从 4 μm 增大到 6 μm。看蓝条怎样越过竖线。",
      "V 随半径等比例增长。用 2.405 × λ ÷ (2π NA) 估算，1.55 μm 时临界半径约 4.94 μm。",
    ],
    [
      "把半径调回去，换一个条件",
      "保持半径 4 μm。下一步只把波长从 1.55 μm 缩短到 1.20 μm，先猜蓝条会往哪边走。",
      "前一拍改变的是分子。这一次改变分母，保持纤芯和数值孔径不变。",
    ],
    [
      "不改变纤芯，还能越过截止线吗？",
      "同一个纤芯，换一种波长。沿时间轴往回拖，分清哪一步改变了哪个量。",
      "同样的纤芯能容纳更多个短波长。保持 NA 不变，减小 λ 也能增大 V。",
    ],
  ];
  const presets = [
    { a: 4, w: 1.55, y: 65 },
    { a: 4, w: 1.55, y: 15 },
    { a: 6, w: 1.55, y: 15 },
    { a: 4, w: 1.55, y: 15 },
    { a: 4, w: 1.2, y: 15 },
  ];
  $("time").max = 4;
  let lastManual,
    state,
    clock,
    exploring = false,
    cut = 1,
    explode = 0,
    position = 0;
  function paint() {
    const { a, w, y } = state,
      V = (2 * Math.PI * a * 0.12) / w;
    frame({
      yaw: y,
      pitch: -10 * (1 - y / 90),
      cut,
      core: a,
      outer: 9,
      explode,
    });
    $("core").setAttribute("r", (68 * a) / 9);
    $("measure").setAttribute("x2", 570 + (68 * a) / 9);
    $("radius").value = a;
    $("wave").value = w;
    $("yaw").value = y;
    $("angle").textContent = Math.round(y) + "°";
    $("a").textContent = a.toFixed(2) + " μm";
    $("w").textContent = w.toFixed(2) + " μm";
    $("number").textContent = V.toFixed(3);
    $("fill").style.width = (V / 4.81) * 100 + "%";
    $("edge").style.left = "50%";
    const verdict =
      Math.abs(V - 2.405) < 0.0005
        ? "接近截止，需更精确判据"
        : V < 2.405
          ? "低于截止 · 仅基模可导引"
          : "越过截止 · 可支持 LP₁₁";
    if ($("result").textContent !== verdict) $("result").textContent = verdict;
  }
  function draw(s, { time, goal, running }) {
    position = time;
    if (exploring && !running && time === lastManual) return;
    exploring = false;
    state = { ...s };
    const i = Math.min(4, Math.floor(time + 1e-7));
    $("chapter").textContent = "0" + (i + 1) + " / 05";
    for (const [k, id] of ["title", "guide", "why"].entries())
      $(id).textContent = beats[i][k];
    $("prev").disabled = time === 0 && !running;
    $("next").disabled = time === 4 && !running;
    $("time").value = time;
    $("play").textContent = running ? "暂停" : time === 4 ? "重播" : "播放";
    paint();
  }
  clock = CourseTimeline({ frames: presets, ms: 1150, draw });
  function manual() {
    const copy = { ...state };
    clock.pause();
    state = copy;
    exploring = true;
    lastManual = position;
    $("chapter").textContent = "自由观察 · 推进后回到讲解参数";
    $("why").textContent =
      "试着固定其中一个量。半径增大，V 增大。波长增大，V 减小。";
    $("title").textContent = "哪种操作会改变 V？";
    $("guide").textContent = "转动、剖切和分离只改变画法。试试改变半径或波长。";
  }
  function step(n) {
    clock.step(n);
  }
  $("prev").onclick = () => step(-1);
  $("next").onclick = () => step(1);
  $("time").oninput = (e) => clock.seek(+e.target.value);
  $("play").onclick = () => {
    if (clock.running) clock.pause();
    else {
      if (position === 4) clock.seek(0);
      clock.go(4);
    }
  };
  function reset() {
    exploring = false;
    cut = 1;
    explode = 0;
    for (const id of ["explode", "cut"])
      $(id).setAttribute("aria-pressed", "false");
    clock.seek(0);
  }
  $("reset").onclick = reset;
  function edit(key, value) {
    manual();
    state[key] = value;
    paint();
  }
  for (const [id, k] of [
    ["radius", "a"],
    ["wave", "w"],
    ["yaw", "y"],
  ])
    $(id).oninput = (e) => edit(k, +e.target.value);
  $("end").onclick = () => edit("y", 90);
  $("cut").onclick = () => {
    manual();
    cut = cut === 1 ? 0.15 : 1;
    $("cut").setAttribute("aria-pressed", cut !== 1);
    paint();
  };
  $("explode").onclick = () => {
    manual();
    explode = 1 - explode;
    $("explode").setAttribute("aria-pressed", !!explode);
    paint();
  };
  const model = $("solid");
  let start;
  model.onpointerdown = (e) => {
    if (e.isPrimary && e.button === 0) {
      manual();
      start = [e.clientX, state.y];
      model.setPointerCapture(e.pointerId);
    }
  };
  model.onpointermove = (e) => {
    if (model.hasPointerCapture(e.pointerId))
      edit(
        "y",
        Math.min(90, Math.max(0, start[1] + (e.clientX - start[0]) * 0.45)),
      );
  };
  Presentation.bind({ area: document.body, enabled: () => true, move: step });
  reset();
})();
