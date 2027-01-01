---
name: explorable-articles
description: 创作 Bartosz Ciechanowski / Distill 风格的交互式科学长文（Explorable Articles）：单栏克制排版、宽幅嵌入式交互图、正文内联状态触发链接与直接拖拽操作，按「暴露缺陷→引入单个部件→定量权衡→边界声明」逐步建构物理/数学直觉，并输出严格离线 CSP 单文件 HTML。适用于深度科普与大学概念精读长文；不把近轴几何光学或玩具模型冒充完整物理仿真。
---

# Bartosz 式交互式科学长文（Explorable Articles）

## 核心特征

不同于分页课件（Slide），交互式长文强调**连续阅读节奏与对象原位演化**：

- **先暴露问题，再引入部件**：不要一上来画完整透镜剖面，先让裸传感器接收全部光线导致影像混叠，再逐步加入小孔、薄透镜与可变光圈。
- **正文内联触发**：读者点击正文中的带虚线短语（例如 `[缩小针孔到 4 mm](trigger:fig-pinhole:small)`）时，下方配图立即切换到对应物理状态并高亮关键量，文字和图形协同讲解。
- **直接拖拽操作**：关键物理对象（物点位置、孔径边界、传感器平面）支持鼠标/触控直接拖拽，同时保留键盘与滑块精确输入回退。
- **诚实声明近似边界**：文末与每幅图注都明确区分「当前几何模型算出的结果」与「被忽略的真实物理效应」（如衍射艾里斑、厚透镜与色差）。

详规见 [叙事递进与内联交互](references/narrative-progression.md) 与 [光学模型与近似边界](references/optics-and-boundaries.md)。

## 工作流程

1. 编写长文结构 JSON（含 `model_assumptions`、`model_boundaries`、递进 `sections`、嵌入式 `figure` 及预设 `presets`）。
2. 在正文中使用 `[说明文字](trigger:<figure_id>:<preset_id>)` 嵌入内联触发链接。
3. 运行校验与单文件构建：
   ```bash
   python3 skills/explorable-articles/scripts/validate_article.py path/to/essay.json
   python3 skills/explorable-articles/scripts/build_article.py path/to/essay.json out/essay.html
   ```
   `build_article.py` 会强制先执行 `validate_article.py`（检查内联触发无悬空引用、光学预设公式对拍及边界声明完整性）。
