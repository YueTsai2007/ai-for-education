"""Generate six standalone mini-lessons or one chaptered anthology."""

import argparse, json, sys, math
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
from build import build, read

lessons = []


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
        blue, red = "#1551bd", "#b3420b"
        if slug == "eigen":
            art = "".join(
                f'<path d="M{x} 18V242" stroke="#e4eaf1"/>' for x in range(50, 471, 40)
            )
            art += "".join(
                f'<path d="M30 {y}H470" stroke="#e4eaf1"/>' for y in range(40, 241, 40)
            )
            art += """
            <path d="M30 200H470M130 18V242" stroke="#77869a"/>
            <path d="M90 240L307 23" stroke="#67798c" stroke-width="2" stroke-dasharray="5 5"/>
            <path d="M250 80H370" stroke="#77869a" stroke-dasharray="4 4"/>
            <path d="M130 200L370 80m-10 14 10-14-17 0" stroke="#b3420b" stroke-width="4" fill="none"/>
            <path d="M130 200L250 80m-4 17 4-17-17 4" stroke="#1551bd" stroke-width="4" fill="none"/>
            <text x="208" y="76" fill="#1551bd">x</text><text x="379" y="76" fill="#b3420b">Ax</text>"""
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
    title,
    question,
    prediction,
    yes,
    no,
    steps,
    task,
    scope,
    exercise,
    answer,
    tol,
    hint,
    solution,
    transfer,
    check,
):
    choices = "".join(
        f'<button data-feedback="{feedback}">{text}</button>'
        for text, feedback in (yes, no)
    )
    proof = "".join(
        f'<details data-build><summary>{i+1}　{name}</summary><p class="eq">{eq}</p><p>{why}</p></details>'
        for i, (name, eq, why) in enumerate(steps)
    )
    drawing = figure(slug)
    intro = f'<div class="grid opening"><p>{question}</p>{drawing}<div class="choices"><h2>{prediction}</h2>{choices}<p role="status">选一个判断，看看理由。</p></div></div>'
    proof = f'<div class="grid proof"><div>{proof}</div>{drawing}</div>'
    lab = f"""<div class="grid" data-lab><p>{task}</p>
    <div class="instruments"><div class="fields"></div><button class="save">留作对照</button><button class="reset">重置</button></div>
    <div class="chart"><svg viewBox="0 0 500 260" role="img" aria-label="{title}参数关系图"></svg><output></output>
    <p class="saved note"></p></div>
    <div class="transport"><button class="back">退一步</button><button class="play">播放</button><button class="step">前进一步</button>
    <select aria-label="播放速度"><option value="1">1×</option><option value=".5">0.5×</option><option value="2">2×</option></select></div>
    <small>{scope}</small></div>"""
    practice = f"""<div class="grid practice"><div><h2>算一算</h2><form data-answer="{answer}" data-tolerance="{tol}" data-hint="{hint}">
    <label>{exercise}<br><input required type="number" step="any" aria-label="数值答案"></label>
    <button class="primary">核对结果</button><p role="status"></p></form>
    <details><summary>一点提示</summary>{hint}</details><details><summary>参考解答</summary>{solution}</details></div>
    <div><h2>换个条件</h2><p>{transfer}</p><details><summary>对照自己的解释</summary>{check}</details>
    <p><a href="#{slug}-lab">返回实验验证</a></p></div></div>"""
    if slug == "bjt":
        practice += """<details><summary>追问 · 保留符号的两步计算</summary>
        <form data-follow="-40" data-factor="3"><p>仍取上述负载，瞬时输入为 +3 mV。</p>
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
    "电容充电为什么越来越慢？",
    "初始未充电的电容与电阻串联，接通 5 V 理想直流源。电容电压越高，电阻分到的电压越小。",
    "电阻加倍，最终电压怎么变？",
    ("仍为 5 V", "正确。稳态电流为零，电阻上没有压降。"),
    ("降到一半", "只有两个电阻分压时才可直接套用电阻比。想想稳态时电容支路的电流。"),
    [
        ("绕回路一周", "5 − u = Ri", "取电流流入电容正端。电源电压由电阻和电容分担。"),
        (
            "把电流换成变化率",
            "du/dt = (5 − u)/(RC)",
            "由 i = C du/dt，电压差越小，曲线越平。",
        ),
        (
            "分离变量并积分",
            "ln[5/(5 − u)] = t/(RC)",
            "从 u(0)=0 积到 u(t)，解得 u = 5(1 − exp(−t/RC))。指数必须无量纲。",
        ),
    ],
    "先留作对照，再把 R 调到 2。将 t 调到新的 RC，比较两次读数。",
    "理想串联 RC。橙点标记当前时刻。kΩ × μF = ms。",
    "R = 2 kΩ，C = 3 μF。求到达终值约 63.2% 的时间，单位 ms。",
    6,
    0.01,
    "令 t = RC，再检查单位。",
    "1 − exp(−1) ≈ 0.632，所以 t ≈ 2 × 3 = 6 ms。",
    "若初始电压为 2 V，一个时间常数后电压多少？",
    "与终值之差缩小到原来的 1/e，得到 5 − 3/e ≈ 3.90 V。",
)
lesson(
    "bjt",
    "负载为何改变放大倍数？",
    "共射级的负载经耦合电容接入。直流稳态下这条通路断开，中频时却给交流电流提供了另一条通路。",
    "负载电阻减小，增益绝对值如何变化？",
    ("减小", "对，并联等效电阻变小。"),
    ("增大", "接入更小的电阻，同一信号电流产生的电压变化更小。"),
    [
        (
            "由偏置估算跨导",
            "gₘ = I<sub>C</sub>/Vₜ = 1 mA / 25 mV = 40 mS",
            "假设工作点在放大区，发射极交流接地，忽略输出电阻。",
        ),
        (
            "看集电极节点",
            "uₒ/(R<sub>C</sub> ∥ R<sub>L</sub>) + gₘu<sub>be</sub> = 0",
            "小信号电源端为交流地。输入升高，受控电流流向发射极，集电极电压下降。",
        ),
        (
            "得到中频电压增益",
            "Aᵥ = −gₘ R<sub>C</sub>R<sub>L</sub>/(R<sub>C</sub> + R<sub>L</sub>)",
            "取 R<sub>C</sub> = 2 kΩ，输入指基射极小信号电压。",
        ),
    ],
    "把相位调到 90°，比较负载为 2 和 8 kΩ 时的负峰值。",
    "中频线性近似，图示交流分量。未模拟截止、饱和或失真。",
    "保持上述偏置，负载 2 kΩ，输入峰值 3 mV。求输出峰值大小，单位 mV。",
    120,
    0.1,
    "并联后为 1 kΩ。峰值大小取正。",
    "增益 −40，峰值 40 × 3 = 120 mV。",
    "若移去负载，增益趋向多少？",
    "负载趋于开路，增益趋于 −40 mS × 2 kΩ = −80。",
)
lesson(
    "eigen",
    "哪些向量留在原来的直线上？",
    "把平面中每个点的横坐标乘 a，纵坐标不变。看蓝色单位向量和橙色变换结果。",
    "向量恰好反向，算特征方向吗？",
    ("算", "对，负特征值对应反向。"),
    ("不算", "共线允许反向。试把 a 设为 −2，方向取 0°。"),
    [
        (
            "用角度描述单位向量",
            "x = (cos θ, sin θ)ᵀ",
            "x 非零。变换得到 Ax = (a cos θ, sin θ)ᵀ。",
        ),
        (
            "用面积检查共线",
            "det[x, Ax] = (1 − a) cos θ sin θ",
            "两列向量生成的平行四边形有向面积为零，等价于 Ax = λx。Ax 为零时 λ = 0 也成立。",
        ),
        (
            "找出全部方向",
            "a ≠ 1 ⇒ cos θ sin θ = 0",
            "此时只有两条坐标轴。a = 1 时每个非零向量都满足条件。",
        ),
    ],
    "拖动蓝色向量，让阴影消失。试试反向、压到原点，再判断哪些情况下仍是特征向量。",
    "蓝箭头 x 沿虚线，橙箭头表示 Ax。两者重合时蓝色在上。阴影平行四边形的面积等于行列式的绝对值。",
    "设 a = −2，x = (3, 0)ᵀ。求对应的特征值。",
    -2,
    0,
    "比较第一分量，保留方向符号。",
    "Ax = (−6, 0)ᵀ = −2x。",
    "若 a = 0，横轴上的非零向量还可以作为特征向量吗？",
    "可以。Ax = 0，特征值为 0。不能取零的是 x。",
)
lesson(
    "fourier",
    "怎样从波形中找出一个频率？",
    "把信号和一个试探正弦波逐点相乘，再对一秒内的乘积求和积分。正负抵消的程度告诉我们两者有多相似。",
    "两个不同正整数频率的正弦波，在一秒窗内的内积呢？",
    ("为零", "对，和频与差频都恰好走完整周期。"),
    ("必定为正", "试把乘积拆成两个余弦。它们的均值分别是多少？"),
    [
        (
            "构造投影",
            "b(f) = 2∫₀¹ sin(2πkt) sin(2πft) dt",
            "时间用秒，频率用 Hz。单位正整数频率正弦的平方积分为 1/2，故乘 2。",
        ),
        (
            "用积化和差",
            "2 sin A sin B = cos(A−B) − cos(A+B)",
            "分别积分。定义 S(x) = sin(2πx)/(2πx)，连续延拓 S(0)=1。",
        ),
        (
            "得到响应",
            "b(f) = S(k−f) − S(k+f)",
            "若正整数 k=f，第一项为 1，第二项为 0。完整复频谱还需要余弦分量。",
        ),
    ],
    "拖动竖线，跟踪同一时刻。蓝色信号与橙色试探波同号时，乘积在横轴上方。改为 4 Hz，看看哪些面积抵消了。",
    "上图同频时两线重合。下图有符号面积的两倍就是 b(f)。使用一秒窗，非整数频率时未重新归一化。",
    "信号是 2 sin(2π·3t)，试探频率 3 Hz。求 b(3)。",
    2,
    0.001,
    "振幅加倍，积分也加倍。",
    "2 × 2 × 1/2 = 2。",
    "若换成同频余弦，b(3) = 0 能否排除信号？",
    "不能。余弦和正弦在此窗口正交，需同时检测另一个正交分量。",
)
lesson(
    "fiber",
    "纤芯变粗会多出哪些模式？",
    "先研究圆对称弱导阶跃光纤。比较横向尺寸和波长，可以预判下一组模式能否被导引。",
    "NA 和波长不变，半径翻倍时 V 数怎样变？",
    ("翻倍", "对，V 与半径成正比。"),
    ("变成四倍", "这里比较的是长度尺度，不是截面积。"),
    [
        (
            "确定横向波数尺度",
            "NA = √(n₁² − n₂²)",
            "n₁ 和 n₂ 分别为纤芯和包层折射率，取 n₁ > n₂。",
        ),
        (
            "长度无量纲化",
            "V = (2π/λ) a NA",
            "λ 为真空波长，a 为半径，使用相同长度单位。",
        ),
        (
            "与下一模组的截止条件比较",
            "V < 2.405",
            "弱导标量模型中 LP₁₁ 截止值取自 J₀ 的首个正零点，约为 2.405。该常数需要边界条件，单凭量纲无法得出。",
        ),
    ],
    "固定波长 1.55 μm 和 NA = 0.12，找蓝线与橙色截止线的交点。",
    "仅作截止判据，不计算模场或有效折射率。假定 NA 不随波长变化。",
    "a = 4 μm，NA = 0.12，λ = 1.55 μm。求 V，保留两位小数。",
    1.95,
    0.005,
    "注意半径与直径的区别。",
    "2π × 4 × 0.12 / 1.55 ≈ 1.946。",
    "相同光纤改用 1.2 μm 波长，还满足该单模判据吗？",
    "V ≈ 2.51，超过 LP₁₁ 截止值。可支持高阶模并不保证实际激励出高阶模。",
)
lesson(
    "tdlas",
    "为什么在谱线中心仍能测到 2f？",
    "激光在对称吸收峰两侧往复扫描。一个调制周期内，两次经过同一吸收峰。",
    "锁定中心且忽略强度调制，半个周期后透射光强如何变化？",
    ("重复原值", "对，失谐变号，对称吸收保持不变。"),
    ("也跟着变号", "频率偏移可以变号，光强取决于失谐的平方。"),
    [
        (
            "把频率换成无量纲失谐",
            "z = d + m cos θ",
            "d 是中心失谐，m 是调制深度，均以半高半宽为单位。θ 为调制相位。",
        ),
        (
            "由吸收计算透射",
            "I/I₀ = exp[−A/(1+z²)]",
            "A 是峰值吸光度。d = 0 时，θ 加 π 使 z 反号，光强不变。",
        ),
        (
            "与二倍频参考相关",
            "X₂ = (2/N) Σ (Iⱼ/I₀) cos(2θⱼ)",
            "在一周期取 N = 512 个等间隔点，不重复终点。乘 2 对应余弦级数系数，直接相乘取均值只有其一半。",
        ),
    ],
    "保持 d = 0，比较 m = 1 和 0。恢复后把 d 调离中心，观察系数符号。",
    "孤立洛伦兹线，无残余强度调制和滤波延迟。显示带符号的同相量，非锁相幅值 R 或实验标定数据。",
    "若归一化光强为 0.9 + 0.04 cos(2θ)，按本页定义求 X₂。",
    0.04,
    0.00001,
    "常数项乘余弦后均值为零。",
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
