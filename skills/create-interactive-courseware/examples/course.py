"""Generate six standalone mini-lessons or one chaptered anthology."""

import argparse, json, sys, math
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
from build import build, read

lessons = []


def wave_plate():
    """One common time axis. HTML handles type, SVG handles only geometry."""
    rows = []
    for label, role in [("信号 3 Hz", "signal"), ("试探 4 Hz", "probe"), ("瞬时乘积", "product")]:
        # Positive/negative area is a different visual variable from signal
        # identity. Use neutral solid/hatch fills with a signed text key.
        area_defs = """<defs><pattern id="wave-negative-fill" width="18" height="12" patternUnits="userSpaceOnUse">
            <rect width="18" height="12" fill="#eef2f6"/>
            <path d="M-9 6L9 18M0 0L18 12M9 -6L27 6" stroke="#77869a" stroke-width="1" vector-effect="non-scaling-stroke"/>
          </pattern></defs>""" if role == "product" else ""
        rows.append(f"""<div class="trace-row {role}">
          <span>{label}</span>
          <svg viewBox="0 0 800 100" preserveAspectRatio="none" role="img" aria-label="{label}">{area_defs}
            <path class="guides" d="M0 50H800 M200 0V100 M400 0V100 M600 0V100"/>
            <path class="above"/><path class="below"/><path class="wave"/>
          </svg><b></b></div>""")
    return f"""<figure class="wave-plate" data-no-advance>
        <div class="trace-heading"><span>固定积分窗口</span><span class="point-heading">瞬时值</span></div>
        <div class="traces">{''.join(rows)}<i aria-hidden="true"></i></div>
        <div class="trace-axis" aria-label="三条曲线共用时间轴，从零到一秒">
          <span>时间 / s</span><div class="axis-ticks"><span>0</span><span>1</span></div><span></span>
        </div>
        <p class="area-key"><strong>整段面积：</strong>
          <span class="positive-key"><i aria-hidden="true"></i>上方 (+)</span>
          <span class="negative-key"><i aria-hidden="true"></i>下方 (−)</span>
        </p>
        <figcaption><label>取样时刻 <input type="range" min="0" max="1000" step="1" value="200" aria-label="取样时刻，毫秒"></label>
        <output></output></figcaption></figure>"""


def figure(slug):
    # Each drawing illustrates one condition used in the argument.
    captions = {
        "rc": "沿蓝色箭头绕一圈，看看 5 V 分给了谁。",
        "bjt": "中频小信号等效图。沿集电极节点找到两条并联支路。",
        "eigen": "横坐标加倍，纵坐标不变。橙色箭头还沿着虚线吗？",
        "fourier": "一秒内，蓝线振荡三次，橙线振荡四次。对齐同一时刻看正负。",
        "fiber": "浅色为包层。只把纤芯半径从 a 增大到 2a。",
        "tdlas": "两点到中心等距。比较它们在吸收曲线上的高度。",
    }
    caption = captions[slug]
    if slug in ("rc", "bjt"):
        svg = read(HERE / (slug + ".svg"))
    else:
        blue, red = "#175cd3", "#c2410c"
        if slug == "eigen":
            art = "".join(
                f'<path d="M{x} 18V242" stroke="#e4eaf1"/>' for x in range(50, 471, 40)
            )
            art += "".join(
                f'<path d="M30 {y}H470" stroke="#e4eaf1"/>' for y in range(40, 241, 40)
            )
            art += """
            <path d="M30 200H470M130 18V242" stroke="#77869a"/>
            <g data-vectors><path d="M90 240L307 23" stroke="#67798c" stroke-width="2" stroke-dasharray="5 5"/>
            <path d="M250 80H370" stroke="#77869a" stroke-dasharray="4 4"/>
            <path d="M130 200L370 80m-10 14 10-14-17 0" stroke="#c2410c" stroke-width="4" fill="none"/>
            <path d="M130 200L250 80m-4 17 4-17-17 4" stroke="#175cd3" stroke-width="4" fill="none"/>
            <text x="208" y="76" fill="#175cd3">x</text><text x="379" y="76" fill="#c2410c">Ax</text></g>"""
        elif slug == "fiber":
            art = ""
            for x, r, name in [(128, 36, "a"), (372, 72, "2a")]:
                art += f'<circle cx="{x}" cy="130" r="105" fill="#f1f5fa" stroke="#acbed1"/><circle cx="{x}" cy="130" r="{r}" fill="#c6defe" stroke="{blue}" stroke-width="2"/><circle cx="{x}" cy="130" r="4"/><path d="M{x} 130h{r}m-9 -5 9 5-9 5" stroke="#172d47" fill="none" stroke-width="2"/><text x="{x+r/2}" text-anchor="middle" y="116">{name}</text>'
        elif slug == "fourier":
            art = '<path d="M76 72H476M76 188H476M226 14V246" stroke="#96a8be" stroke-dasharray="5 4"/>'
            for n, y, c in [(3, 72, blue), (4, 188, red)]:
                pts = " ".join(
                    f"{76+i},{y-46*math.sin(n*math.tau*i/400):.2f}" for i in range(401)
                )
                art += f'<text x="10" y="{y+6}" fill="{c}">{n} Hz</text><polyline points="{pts}" stroke="{c}" stroke-width="3" fill="none"/>'
        else:
            pts = " ".join(
                f"{250+i},{218-184/(1+(i/55)**2):.2f}" for i in range(-215, 216)
            )
            art = f'<path d="M35 24V218H470" fill="none" stroke="#8392a3"/><text x="49" y="45">吸收</text><text x="392" y="246">失谐量</text><path d="M250 22V218M195 218V126H305V218" fill="none" stroke="#8a9db1" stroke-dasharray="4 4"/><polyline points="{pts}" stroke="{blue}" stroke-width="3" fill="none"/>'
            for x, lab in [(195, "−m"), (305, "+m")]:
                art += f'<circle cx="{x}" cy="126" r="7" fill="{red}"/><text x="{x}" y="246" text-anchor="middle">{lab}</text>'
        svg = f'<svg viewBox="0 0 500 260" role="img" aria-label="{caption}" font-size="20">{art}</svg>'
    return f"<figure>{svg}<figcaption>{caption}</figcaption></figure>"


def lesson(
    slug,
    chapter,
    title,
    question,
    prediction,
    options,
    steps,
    task,
    scope,
    exercise,
    answer,
    tol,
    hint,
    hint_attrs,
    solution,
    transfer,
    check,
):
    choices = "".join(
        f'<button data-correct="{"true" if ok else "false"}" data-feedback="{feedback}">{text}</button>'
        for text, feedback, ok in options
    )
    proof = "".join(
        f'<details data-build><summary>{i+1}　{name}</summary><div class="eq">{eq}</div><p>{why}</p></details>'
        for i, (name, eq, why) in enumerate(steps)
    )
    drawing = figure(slug)
    intro = f'<div class="grid opening"><p>{question}</p>{drawing}<div class="choices" data-topic="{slug}"><h2>{prediction}</h2>{choices}<p role="status">选一个判断，看看理由。</p></div></div>'
    if slug == "fourier":
        intro = intro.replace("grid opening", "opening panorama").replace(drawing, wave_plate())
    if slug == "eigen":
        intro = intro.replace("</figure>", """<div class="directions" role="group" aria-label="比较横向变换">
            <button aria-pressed="true">斜向</button><button aria-pressed="false">沿轴反向</button><button aria-pressed="false">压到原点</button>
            </div></figure>""")
    proof = f'<div class="grid proof"><div>{proof}</div>{drawing}</div>'
    saved = '<p class="saved note"></p>'
    # RC's short-desktop plot and playback should retain their size when a
    # baseline is captured. The saved conditions belong under their controls.
    chart_saved = "" if slug == "rc" else saved
    instruments_saved = saved if slug == "rc" else ""
    lab = f"""<div class="grid" data-lab><p>{task}</p>
    <p class="prediction-echo note" data-echo="{slug}" hidden></p>
    <div class="chart"><svg viewBox="0 0 500 260" role="img" aria-label="{title}参数关系图"></svg><output></output>{chart_saved}</div>
    <div class="transport"><button class="back">退一步</button><button class="play">播放</button><button class="step">前进一步</button>
    <select aria-label="播放速度"><option value="1">1×</option><option value=".5">0.5×</option><option value="2">2×</option></select></div>
    <div class="instruments"><div class="fields"></div><button class="save">留作对照</button><button class="reset">重置</button>{instruments_saved}</div>
    <small>{scope}</small></div>"""
    extra = " ".join(f'{k}="{v}"' for k, v in hint_attrs.items())
    practice = f"""<div class="rhythm practice"><div><h2>算一算</h2><form data-answer="{answer}" data-tolerance="{tol}" {extra}>
    <label>{exercise}<br><input required type="number" step="any" aria-label="数值答案"></label>
    <button class="primary">核对结果</button><p role="status"></p></form>
    <details><summary>一点提示</summary><p>{hint}</p></details><details><summary>参考解答</summary><p>{solution}</p></details></div>
    <div><h2>换个条件</h2><p>{transfer}</p><details><summary>对照自己的解释</summary><p>{check}</p></details>
    <p><a href="#{slug}-lab">返回实验验证</a></p></div></div>"""
    if slug == "bjt":
        practice += """<details><summary>追问 · 保留符号的两步计算</summary>
        <form data-follow="-40" data-factor="3"
        data-msg-both="两步都正确。换个输入幅度，预测输出如何变化。"
        data-msg-first="第一步正确。检查第二步的增益符号和输入幅值。"
        data-msg-follow="第一步有误，第二步与所填增益一致。请先复查并联电阻。"
        data-msg-neither="先检查第一步的并联电阻和反相符号，再用自己的增益乘输入值。">
        <p>仍取上述负载，瞬时输入为 +3 mV。</p>
        <label>有符号电压增益 <input type="number" step="any" required></label>
        <label>瞬时输出 / mV <input type="number" step="any" required></label>
        <button class="primary">逐步检查</button><p role="status"></p></form></details>"""
    proof_title, lab_title, test_title = {
        "rc": (
            "从回路电压推到充电曲线",
            "电阻加倍，多久充到 3.16 V？",
            "用时间常数预测电压",
        ),
        "bjt": (
            "从集电极电流推到电压增益",
            "负载越重，输出摆幅越小吗？",
            "从输入峰值算出输出峰值",
        ),
        "eigen": (
            "用面积判断两个向量是否共线",
            "拖动向量，让阴影消失",
            "反向和归零时的特征值",
        ),
        "fourier": (
            "两个正弦波相乘后，哪些项会抵消？",
            "把试探频率从 3 Hz 调到 4 Hz",
            "投影为零，信号就不存在吗？",
        ),
        "fiber": (
            "从折射率差推到单模条件",
            "多粗的纤芯能导引下一组模式？",
            "缩短波长，还能保持单模吗？",
        ),
        "tdlas": (
            "从吸收线形推到二次谐波",
            "改变调制深度，跟踪同相分量",
            "用参考相位解释读数变化",
        ),
    }[slug]
    pages = [
        dict(
            id=slug + "-" + key,
            chapter=chapter,
            title=name,
            heading=name.split(" · ")[-1],
            phase=phase,
            body=body,
        )
        for key, name, phase, body in [
            ("start", title, "01　先做预测", intro),
            ("proof", "分步推导 · " + proof_title, "02　分步推导", proof),
            ("lab", "动手验证 · " + lab_title, "03　动手验证", lab),
            ("test", "独立练习 · " + test_title, "04　独立练习", practice),
        ]
    ]
    lessons.append((slug, pages))


lesson(
    "rc",
    "第 1 章 · RC 暂态充电",
    "电容充电为什么越来越慢？",
    "初始未充电的电容与电阻串联，接通 5 V 理想直流源。电容电压越高，电阻分到的电压越小。",
    "电阻加倍，最终电压怎么变？",
    [
        ("仍为 5 V", "正确。稳态电流为零，电阻上没有压降。", True),
        (
            "降到一半",
            "只有两个电阻分压时才可直接套用电阻比。想想稳态时电容支路的电流。",
            False,
        ),
    ],
    [
        (
            "绕回路一周",
            "<math display=\"block\"><mn>5</mn><mo>−</mo><mi>u</mi><mo>=</mo><mi>R</mi><mi>i</mi></math>",
            "取电流流入电容正端。电源电压由电阻和电容分担。",
        ),
        (
            "把电流换成变化率",
            "<math display=\"block\"><mfrac><mrow><mi mathvariant=\"normal\">d</mi><mi>u</mi></mrow><mrow><mi mathvariant=\"normal\">d</mi><mi>t</mi></mrow></mfrac><mo>=</mo><mfrac><mrow><mn>5</mn><mo>−</mo><mi>u</mi></mrow><mrow><mi>R</mi><mi>C</mi></mrow></mfrac></math>",
            "由 i = C du/dt，电压差越小，曲线越平。",
        ),
        (
            "分离变量并积分",
            "<math display=\"block\"><mi>ln</mi><mrow><mo>(</mo><mfrac><mn>5</mn><mrow><mn>5</mn><mo>−</mo><mi>u</mi></mrow></mfrac><mo>)</mo></mrow><mo>=</mo><mfrac><mi>t</mi><mrow><mi>R</mi><mi>C</mi></mrow></mfrac></math>",
            "从 u(0)=0 积到 u(t)，解得 u = 5(1 − exp(−t/RC))。指数必须无量纲。",
        ),
    ],
    "先留作对照，再把 R 调到 2。将 t 调到新的 RC，比较两次读数。",
    "理想串联 RC。横虚线：63.2% 阈值。橙点：当前值。保存后灰虚曲线、空心标记表示旧条件。<span class=\"rc-units\">kΩ × μF = ms。</span>",
    "R = 2 kΩ，C = 3 μF。求到达终值约 63.2% 的时间，单位 ms。",
    6,
    0.01,
    "把题目中的 R 和 C 代入时间常数 τ 的定义，并核对 kΩ × μF 的量纲。",
    {
        "data-low": "时间偏小了，确认是否把 R 和 C 相乘而不是相加。",
        "data-high": "时间偏大了，注意 kΩ × μF 直接得到 ms，不必再乘 1000。",
        "data-hint": "令 t = RC，再检查单位。",
        "data-hint2": "t = RC = 2 kΩ × 3 μF = 6 ms，此时 1 − e⁻¹ ≈ 63.2%。",
    },
    "1 − exp(−1) ≈ 0.632，所以 t ≈ 2 × 3 = 6 ms。",
    "若初始电压为 2 V，一个时间常数后电压多少？",
    "与终值之差缩小到原来的 1/e，得到 5 − 3/e ≈ 3.90 V。",
)
lesson(
    "bjt",
    "第 2 章 · 共射放大电路",
    "负载为何改变放大倍数？",
    "共射级的负载经耦合电容接入。直流稳态下这条通路断开，中频时却给交流电流提供了另一条通路。",
    "负载电阻减小，增益绝对值如何变化？",
    [
        ("增大", "接入更小的电阻，同一信号电流产生的电压变化更小。", False),
        ("减小", "对，并联等效电阻变小。", True),
    ],
    [
        (
            "由偏置估算跨导",
            "<math display=\"block\"><msub><mi>g</mi><mi>m</mi></msub><mo>=</mo><mfrac><msub><mi>I</mi><mi>C</mi></msub><msub><mi>V</mi><mi>T</mi></msub></mfrac><mo>=</mo><mfrac><mrow><mn>1</mn><mspace width=\"0.2em\"/><mi mathvariant=\"normal\">mA</mi></mrow><mrow><mn>25</mn><mspace width=\"0.2em\"/><mi mathvariant=\"normal\">mV</mi></mrow></mfrac><mo>=</mo><mn>40</mn><mspace width=\"0.2em\"/><mi mathvariant=\"normal\">mS</mi></math>",
            "假设工作点在放大区，发射极交流接地，忽略输出电阻。",
        ),
        (
            "看集电极节点",
            "<math display=\"block\"><mfrac><msub><mi>u</mi><mi>o</mi></msub><mrow><msub><mi>R</mi><mi>C</mi></msub><mo>∥</mo><msub><mi>R</mi><mi>L</mi></msub></mrow></mfrac><mo>+</mo><msub><mi>g</mi><mi>m</mi></msub><msub><mi>u</mi><mrow><mi>b</mi><mi>e</mi></mrow></msub><mo>=</mo><mn>0</mn></math>",
            "小信号电源端为交流地。输入升高，受控电流流向发射极，集电极电压下降。",
        ),
        (
            "得到中频电压增益",
            "<math display=\"block\"><msub><mi>A</mi><mi>v</mi></msub><mo>=</mo><mo>−</mo><msub><mi>g</mi><mi>m</mi></msub><mfrac><mrow><msub><mi>R</mi><mi>C</mi></msub><msub><mi>R</mi><mi>L</mi></msub></mrow><mrow><msub><mi>R</mi><mi>C</mi></msub><mo>+</mo><msub><mi>R</mi><mi>L</mi></msub></mrow></mfrac></math>",
            "取 R<sub>C</sub> = 2 kΩ，输入指基射极小信号电压。",
        ),
    ],
    "把相位调到 90°，先留作对照，再比较负载为 2 和 8 kΩ 时的负峰值。",
    "中频线性近似，图示交流分量。未模拟截止、饱和或失真。",
    "保持上述偏置，负载 2 kΩ，输入峰值 3 mV。求输出峰值大小，单位 mV。",
    120,
    0.1,
    "先算 R_C 与 R_L 的并联电阻，再乘跨导 g_m 和输入峰值，最后注意题目问的是大小。",
    {
        "data-sign": "符号反了。题目问的是“峰值大小”，取正值。",
        "data-low": "结果偏小了，确认 g_m = 40 mS 乘 1 kΩ 等效电阻后再乘 3 mV。",
        "data-high": "结果偏大了，检查是否忘了 R_C 与 R_L 并联后电阻减半。",
        "data-hint": "并联后为 1 kΩ。峰值大小取正。",
        "data-hint2": "R_C ∥ R_L = 1 kΩ，|A_v| = 40 × 1 = 40，输出峰值 = 40 × 3 mV = 120 mV。",
    },
    "增益 −40，峰值 40 × 3 = 120 mV。",
    "若移去负载，增益趋向多少？",
    "负载趋于开路，增益趋于 −40 mS × 2 kΩ = −80。",
)
lesson(
    "eigen",
    "第 3 章 · 特征值与特征方向",
    "哪些向量留在原来的直线上？",
    "把横坐标乘以 a，纵坐标不变。先看斜向，再切换图下的状态，比较 x 与 Ax。",
    "切到「沿轴反向」：仍算特征方向吗？",
    [
        ("算", "对，负特征值对应反向。", True),
        ("不算", "共线允许反向。试把 a 设为 −2，方向取 0°。", False),
    ],
    [
        (
            "用角度描述单位向量",
            "<math display=\"block\"><mi mathvariant=\"bold\">x</mi><mo>=</mo><msup><mrow><mo>(</mo><mi>cos</mi><mi>θ</mi><mo>,</mo><mspace width=\"0.2em\"/><mi>sin</mi><mi>θ</mi><mo>)</mo></mrow><mi mathvariant=\"normal\">T</mi></msup></math>",
            "x 非零。变换得到 Ax = (a cos θ, sin θ)ᵀ。",
        ),
        (
            "用面积检查共线",
            "<math display=\"block\"><mi>det</mi><mrow><mo>[</mo><mi mathvariant=\"bold\">x</mi><mo>,</mo><mspace width=\"0.2em\"/><mi>A</mi><mi mathvariant=\"bold\">x</mi><mo>]</mo></mrow><mo>=</mo><mrow><mo>(</mo><mn>1</mn><mo>−</mo><mi>a</mi><mo>)</mo></mrow><mi>cos</mi><mi>θ</mi><mi>sin</mi><mi>θ</mi></math>",
            "两列向量生成的平行四边形有向面积为零，等价于 Ax = λx。Ax 为零时 λ = 0 也成立。",
        ),
        (
            "找出全部方向",
            "<math display=\"block\"><mi>a</mi><mo>≠</mo><mn>1</mn><mo>⇒</mo><mi>cos</mi><mi>θ</mi><mi>sin</mi><mi>θ</mi><mo>=</mo><mn>0</mn></math>",
            "此时只有两条坐标轴。a = 1 时每个非零向量都满足条件。",
        ),
    ],
    "拖动蓝色向量，让阴影消失。试试反向、压到原点，再判断哪些情况下仍是特征向量。",
    "蓝箭头 x 沿虚线，橙箭头表示 Ax。两者重合时蓝色在上。阴影平行四边形的面积等于行列式的绝对值。",
    "设 a = −2，x = (3, 0)ᵀ。求对应的特征值。",
    -2,
    0,
    "把 Ax 的每一分量写成 λ 乘 x 的对应分量，不要漏掉方向是否反转。",
    {
        "data-sign": "符号反了。变换后向量指向反方向，特征值应保留负号。",
        "data-low": "偏小了，特征值只描述伸缩倍数，不是输出向量第一分量的数值 −6。",
        "data-high": "偏大了，检查 Ax = (−6, 0)ᵀ 与 x = (3, 0)ᵀ 的比值。",
        "data-hint": "比较第一分量，保留方向符号。",
        "data-hint2": "由 Ax = λx 得 −6 = λ × 3，解出 λ = −2。",
    },
    "Ax = (−6, 0)ᵀ = −2x。",
    "若 a = 0，横轴上的非零向量还可以作为特征向量吗？",
    "可以。Ax = 0，特征值为 0。不能取零的是 x。",
)
lesson(
    "fourier",
    "第 4 章 · 傅里叶正弦投影",
    "如何识别波形中的频率？",
    "拖动竖线，看同一时刻的乘积。内积却要把整秒内的有符号面积相加。",
    "这两条正弦波在一秒内的内积是多少？",
    [
        ("必定为正", "试把乘积拆成两个余弦。它们的均值分别是多少？", False),
        ("为零", "对。3 Hz 和 4 Hz 的差频与和频都在一秒内走完整周期。", True),
    ],
    [
        (
            "构造投影",
            "<math display=\"block\"><mi>b</mi><mo>(</mo><mi>f</mi><mo>)</mo><mo>=</mo><mn>2</mn><msubsup><mo>∫</mo><mn>0</mn><mn>1</mn></msubsup><mi>sin</mi><mo>(</mo><mn>2</mn><mi>π</mi><mi>k</mi><mi>t</mi><mo>)</mo><mspace width=\"0.2em\"/><mi>sin</mi><mo>(</mo><mn>2</mn><mi>π</mi><mi>f</mi><mi>t</mi><mo>)</mo><mspace width=\"0.2em\"/><mi mathvariant=\"normal\">d</mi><mi>t</mi></math>",
            "时间用秒，频率用 Hz。单位正整数频率正弦的平方积分为 1/2，故乘 2。",
        ),
        (
            "用积化和差",
            "<math display=\"block\"><mtable><mtr><mtd><mn>2</mn><mi>sin</mi><mi>A</mi><mi>sin</mi><mi>B</mi></mtd></mtr><mtr><mtd><mo>=</mo><mi>cos</mi><mo>(</mo><mi>A</mi><mo>−</mo><mi>B</mi><mo>)</mo><mo>−</mo><mi>cos</mi><mo>(</mo><mi>A</mi><mo>+</mo><mi>B</mi><mo>)</mo></mtd></mtr></mtable></math>",
            "分别积分。定义 S(x) = sin(2πx)/(2πx)，连续延拓 S(0)=1。",
        ),
        (
            "得到响应",
            "<math display=\"block\"><mi>b</mi><mo>(</mo><mi>f</mi><mo>)</mo><mo>=</mo><mi>S</mi><mo>(</mo><mi>k</mi><mo>−</mo><mi>f</mi><mo>)</mo><mo>−</mo><mi>S</mi><mo>(</mo><mi>k</mi><mo>+</mo><mi>f</mi><mo>)</mo></math>",
            "若正整数 k=f，第一项为 1，第二项为 0。完整复频谱还需要余弦分量。",
        ),
    ],
    "拖动竖线，跟踪同一时刻。蓝色信号与橙色试探波同号时，乘积在横轴上方。改为 4 Hz，看看哪些面积抵消了。",
    "上图同频时两线重合。下图有符号面积的两倍就是 b(f)。使用一秒窗，非整数频率时未重新归一化。",
    "信号是 2 sin(2π·3t)，试探频率 3 Hz。求 b(3)。",
    2,
    0.001,
    "根据投影公式的线性性，比较信号振幅为 1 时的结果与振幅为 2 时的结果。",
    {
        "data-low": "偏小了，确认公式前面有归一化系数 2。",
        "data-high": "偏大了，sin² 在整周期的平均值为 1/2，不是 1。",
        "data-hint": "振幅加倍，积分也加倍。",
        "data-hint2": "b(3) = 2 × ∫₀¹ 2 sin²(6πt) dt = 4 × (1/2) = 2。",
    },
    "2 × 2 × 1/2 = 2。",
    "若换成同频余弦，b(3) = 0 能否排除信号？",
    "不能。余弦和正弦在此窗口正交，需同时检测另一个正交分量。",
)
lesson(
    "fiber",
    "第 5 章 · 阶跃光纤单模条件",
    "纤芯变粗会多出哪些模式？",
    "先研究圆对称弱导阶跃光纤。比较横向尺寸和波长，可以预判下一组模式能否被导引。",
    "NA 和波长不变，半径翻倍时 V 数怎样变？",
    [
        ("变成四倍", "这里比较的是长度尺度，不是截面积。", False),
        ("翻倍", "对，V 与半径成正比。", True),
    ],
    [
        (
            "确定横向波数尺度",
            "<math display=\"block\"><mi mathvariant=\"normal\">NA</mi><mo>=</mo><msqrt><msubsup><mi>n</mi><mn>1</mn><mn>2</mn></msubsup><mo>−</mo><msubsup><mi>n</mi><mn>2</mn><mn>2</mn></msubsup></msqrt></math>",
            "n₁ 和 n₂ 分别为纤芯和包层折射率，取 n₁ > n₂。",
        ),
        (
            "长度无量纲化",
            "<math display=\"block\"><mi>V</mi><mo>=</mo><mfrac><mrow><mn>2</mn><mi>π</mi></mrow><mi>λ</mi></mfrac><mspace width=\"0.15em\"/><mi>a</mi><mspace width=\"0.15em\"/><mi mathvariant=\"normal\">NA</mi></math>",
            "λ 为真空波长，a 为半径，使用相同长度单位。",
        ),
        (
            "与下一模组的截止条件比较",
            "<math display=\"block\"><mi>V</mi><mo>&lt;</mo><mn>2.405</mn></math>",
            "弱导标量模型中 LP₁₁ 截止值取自 J₀ 的首个正零点，约为 2.405。该常数需要边界条件，单凭量纲无法得出。",
        ),
    ],
    "固定波长 1.55 μm 和 NA = 0.12，找蓝线与橙色截止线的交点。",
    "仅作截止判据，不计算模场或有效折射率。假定 NA 不随波长变化。",
    "a = 4 μm，NA = 0.12，λ = 1.55 μm。求 V，保留两位小数。",
    1.95,
    0.005,
    "检查公式中使用的是纤芯半径 a 还是直径，并确保 a 与 λ 单位相同。",
    {
        "data-low": "结果偏小了，确认分子中有 2π 因子，不要漏掉 2。",
        "data-high": "结果偏大了，检查是否误把半径当作直径又乘了一次 2。",
        "data-hint": "注意半径与直径的区别。",
        "data-hint2": "V = (2π × 4 × 0.12) / 1.55 ≈ 1.946，保留两位小数为 1.95。",
    },
    "2π × 4 × 0.12 / 1.55 ≈ 1.946。",
    "相同光纤改用 1.2 μm 波长，还满足该单模判据吗？",
    "V ≈ 2.51，超过 LP₁₁ 截止值。可支持高阶模并不保证实际激励出高阶模。",
)
lesson(
    "tdlas",
    "第 6 章 · 二次谐波检测",
    "为什么在谱线中心仍能测到 2f？",
    "激光在对称吸收峰两侧往复扫描。一个调制周期内，两次经过同一吸收峰。",
    "锁定中心且忽略强度调制，半个周期后透射光强如何变化？",
    [
        ("重复原值", "对，失谐变号，对称吸收保持不变。", True),
        ("也跟着变号", "频率偏移可以变号，光强取决于失谐的平方。", False),
    ],
    [
        (
            "把频率换成无量纲失谐",
            "<math display=\"block\"><mi>z</mi><mo>=</mo><mi>d</mi><mo>+</mo><mi>m</mi><mi>cos</mi><mi>θ</mi></math>",
            "d 是中心失谐，m 是调制深度，均以半高半宽为单位。θ 为调制相位。",
        ),
        (
            "由吸收计算透射",
            "<math display=\"block\"><mfrac><mi>I</mi><msub><mi>I</mi><mn>0</mn></msub></mfrac><mo>=</mo><mi>exp</mi><mrow><mo>(</mo><mo>−</mo><mfrac><mi>A</mi><mrow><mn>1</mn><mo>+</mo><msup><mi>z</mi><mn>2</mn></msup></mrow></mfrac><mo>)</mo></mrow></math>",
            "A 是峰值吸光度。d = 0 时，θ 加 π 使 z 反号，光强不变。",
        ),
        (
            "与二倍频参考相关",
            "<math display=\"block\"><msub><mi>X</mi><mn>2</mn></msub><mo>=</mo><mfrac><mn>2</mn><mi>N</mi></mfrac><munderover><mo>∑</mo><mrow><mi>j</mi><mo>=</mo><mn>0</mn></mrow><mrow><mi>N</mi><mo>−</mo><mn>1</mn></mrow></munderover><mfrac><msub><mi>I</mi><mi>j</mi></msub><msub><mi>I</mi><mn>0</mn></msub></mfrac><mi>cos</mi><mo>(</mo><mn>2</mn><msub><mi>θ</mi><mi>j</mi></msub><mo>)</mo></math>",
            "在一周期取 N = 512 个等间隔点，不重复终点。乘 2 对应余弦级数系数，直接相乘取均值只有其一半。",
        ),
    ],
    "保持 d = 0，比较 m = 1 和 0。恢复后把 d 调离中心，观察系数符号。",
    "孤立洛伦兹线，无残余强度调制和滤波延迟。显示带符号的同相量，非锁相幅值 R 或实验标定数据。",
    "若归一化光强为 0.9 + 0.04 cos(2θ)，按本页定义求 X₂。",
    0.04,
    0.00001,
    "把表达式拆成常数项和 cos(2θ) 项，分别与 cos(2θ) 相乘后求一周期平均。",
    {
        "data-low": "结果偏小了，确认本页 X₂ 定义中包含乘 2 的余弦级数系数。",
        "data-high": "结果偏大了，cos²(2θ) 的整周期平均值为 1/2，会抵消外层的 2。",
        "data-hint": "常数项乘余弦后均值为零。",
        "data-hint2": "X₂ = 2 × ⟨0.04 cos²(2θ)⟩ = 2 × 0.04 × (1/2) = 0.04。",
    },
    "余弦平方均值为 1/2，乘 2 后得 0.04。",
    "若参考相位旋转 90°，单看同相量足够吗？",
    "不够。理想情况下信号会转移到正交分量，需联合观察 X 与 Y。",
)

if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("out", type=Path)
    cli.add_argument("--reveal", type=Path)
    args = cli.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)

    def emit(name, title, pages, js):
        src = args.out / (name + ".json")
        src.write_text(
            json.dumps(dict(title=title, pages=pages), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        src.with_suffix(".js").write_text(js, encoding="utf-8")
        build(src, src.with_suffix(".html"), args.reveal)

    for slug, pages in lessons:
        emit(slug, pages[0]["title"], pages, read(HERE / (slug + ".js")))
    emit(
        "all",
        "六个实验 · 从预测到验证",
        [p for _, pages in lessons for p in pages],
        "\n".join(
            read(HERE / (s + ".js")).replace(
                "lab({", "lab({target:'#" + s + "-lab [data-lab]',"
            )
            for s, _ in lessons
        ),
    )
