---
name: explorable-articles
description: 创作 Bartosz Ciechanowski / Distill 风格的交互式科学长文（Explorable Articles）：单栏克制排版、宽幅嵌入式交互图、正文内联状态触发链接与直接拖拽操作，按「暴露缺陷→引入单个部件→定量权衡→边界声明」逐步建构物理/数学直觉，并输出严格离线 CSP 单文件 HTML。构建器保持通用外壳，学科图形通过 built-in `curve-series` 或安全本地 `figure_runtime` 插件挂载，数值断言通过可选 `oracle_script` 独立校验。
---

# Bartosz 式交互式科学长文（Explorable Articles）

## 核心特征

不同于分页课件（Slide），交互式长文强调**连续阅读节奏与对象原位演化**：

- **先暴露问题，再引入部件**：每节只引入一个最小机制解决上一节暴露的矛盾（例如裸传感器混叠 → 小孔 → 薄透镜 → 可变光圈，或单谐波正弦 → 多项累加 → 截断边缘 Gibbs 过冲）。
- **正文内联触发**：读者点击正文中的带虚线短语（例如 `[缩小针孔到 4 mm](trigger:fig-pinhole:small)`）时，下方配图立即切换到对应状态并高亮关键量，文字和图形协同讲解。若链接带读者离开原句，给出就地读图证据；试过其他状态后应能用键盘回到同一句，并明确复现哪一个角度或条件。
- **直接拖拽操作**：关键对象支持鼠标/触控直接拖拽，同时保留键盘与滑块精确输入回退。
- **诚实声明近似边界**：文末与每幅图注都明确区分「当前模型算出的结果」与「被忽略的真实物理/数学效应」。

## 插件化架构（通用外壳 + 学科插件）

`build_article.py` 与 `validate_article.py` 不绑定任何特定学科：

- **内置模式（零自定义 JS）**：`stage_kind: "curve-series"` 直接按 JSON 里的声明式 `series` / `controls` 渲染多曲线 SVG 对比图与滑块。
- **自定义交互舞台（`figure_runtime`）**：在 JSON 顶层声明安全的相对路径（禁止绝对路径与 `..` 越界），该 JS 在离线构建时内联，通过 `window.EXPLORABLE_KIT`（通用 SVG/DOM 工具）注册 `window.EXPLORABLE_STAGES[fig.stage_kind]`。
- **独立数值校验器（可选 `oracle_script`）**：在 JSON 顶层声明安全的相对路径 Python 脚本；`validate_article.py` 会以子进程（15s 超时）调用它，并读取返回的 JSON `{"errors": [...]}`，确保示例预设与数值结论有真实脚本背书。

详规见 [叙事递进与内联交互](references/narrative-progression.md) 与 [光学模型与近似边界](references/optics-and-boundaries.md)。

## 示例

- `examples/camera_optics_essay.json` + `camera_optics_stages.js` + `camera_optics_oracle.py`（针孔 → 薄透镜 → 光圈景深）
- `examples/fourier_epicycles_essay.json` + `fourier_stages.js` + `fourier_oracle.py`（方波傅里叶旋转圆周与 Gibbs 过冲）

## 工作流程

1. 编写长文结构 JSON（含 `meta_summary`、`model_assumptions`、`model_boundaries`、`boundaries_intro`、递进 `sections`、嵌入式 `figure` 及预设 `presets`；按需配置 `figure_runtime` 与 `oracle_script`）。
2. 在正文中使用 `[说明文字](trigger:<figure_id>:<preset_id>)` 嵌入内联触发链接。
3. 运行校验与单文件构建：
   ```bash
   python3 skills/explorable-articles/scripts/validate_article.py path/to/essay.json
   python3 skills/explorable-articles/scripts/build_article.py path/to/essay.json out/essay.html
   ```
   `build_article.py` 会强制先执行 `validate_article.py`（检查路径安全、内联触发无悬空引用、可选 `oracle_script` 数值对拍及边界声明完整性）。

### 一个主图也可以撑起一篇长文

遇到「同一对象换表示」的命题，优先选一个能揭穿错误的见证点。先猜什么会变，再读同一点的位置与数值，最后故意只换半边让错值露出来。若三段话追的都是同一枚钉子，**不要为了三段配三份控件**：用 [单图文章源](examples/quadratic-frame/article.html.in) 与 [固定几何和静态双图的构建器](examples/quadratic-frame/build.py) 而非多图 schema；它是作者选择，不是新模板要求。运行 `python3 skills/explorable-articles/examples/quadratic-frame/build.py` 可重建[《转动尺子，钉子去哪了？》](../../examples/quadratic-frame-essay.html)。

检查“单图”时问：对象要不要搬走，证据要不要靠近正文？二次型例把一个尺角传给纸面全景与正文内的分量图，另用静态错点叠图标出错误答案究竟在何处。可交互不等于已解释；逐段验收表及直接观察见 [机制与成品的对照](../../docs/research/v4.3/bartosz-benchmark.md)。

**长文先让人读下去。** 第一屏只提一个问题，让一幅图和一句动作承接它。显示能回答该问题的主读数，矩阵全表、回代细节等留给原位展开。核对桌面和窄屏并读一遍：关上二级读数仍能说出看到什么，打开后仍能据完整数据反驳正文。不要为模仿幻灯而把一个连续论证拆成控件。

### 体验优先的工具选择

复杂约束几何可考虑 JSXGraph，科学图表可用 D3，确有遮挡／剖切问题才用 Three.js。先用与正文同一个对象和状态证明读者得益；键盘及静态替代能复核读数。锁定依赖版本、许可证与交付条件，不位移正文来适配组件。
