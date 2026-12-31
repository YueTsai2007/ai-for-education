# AI for Education

首个模块 [create-interactive-courseware](skills/create-interactive-courseware/SKILL.md) 面向交互式自学教材的设计、制作与验收。可以单独用作 Agent Skill，也可以只运行其中的 Python 构建器。当前范围为课件制作。

## 图文排版

[作品拆解](skills/create-interactive-courseware/references/visual-research.md) · [基础设计系统](skills/create-interactive-courseware/references/design-system.md) · [排版验收](skills/create-interactive-courseware/references/layout.md)

打开[六课合辑](examples/all.html)第 13 页。拖动竖线从 200 ms 到 150 ms，观察两个波形和乘积怎样同时变化。想一想，某一刻的乘积为正，能说明整秒的内积也为正吗？

![共用时间轴的信号、试探波和乘积](examples/layout-preview.jpg)

[手机预测页](examples/mobile-preview.jpg) · [改版前同一页](examples/layout-before.jpg) · [第 9 页特征方向对照](examples/eigen-preview.jpg) · [桌面 RC 实验](examples/lab-preview.jpg)

## 从学习困难选择讲法

[七种讲法、分镜和验收方法](skills/create-interactive-courseware/references/seven-methods.md) 将七项设计参考落实到具体任务。演示时单击正文或空白处推进，← 回退，→ 前进。图形、表单和选择文字保留原有操作。减少动效设置下可直接看终态。

| 想试什么 | 打开后怎么做 |
|---|---|
| [RC 实验课](skills/create-interactive-courseware/examples/rc-studio.html) | 第一幕点图下的“斜视角”，第二幕单击逐行推导，第三幕做出预测再切换刻度 |
| [特征向量](examples/all.html) | 在合辑的第 11 页拖动蓝色向量，试试反向和压到原点 |
| [傅里叶正弦投影](examples/all.html) | 在第 15 页拖动竖线对照两张图，再把试探频率从 3 调到 4 Hz |

## 先试一次断电

[rc-studio.html](skills/create-interactive-courseware/examples/rc-studio.html) 是一份独立的离线实验课。点 GitHub 文件页的 Download raw file，保存后用浏览器打开。无需安装任何依赖。

1. 合上开关，看到极板开始带电后再断开。先判断如果再等一个时间常数，电容会怎样，然后看同一初态下两种选择的轨迹。
2. 点板书里的式子。观察 5 V 如何在电阻和电容之间分配，再用切线读出电压上升的速度。
3. 预测电阻加倍后充到 3.16 V 所需的时间。把横轴从秒换成 t/τ，解释两条曲线为什么重合。
4. 选一个电阻，让检测器在第 2 秒触发。根据误差方向调整。

![断开开关后的两种电压轨迹](examples/rc-preview.jpg)

极板图采用三维坐标的 SVG 投影，定性展示电场方向。电路按理想 RC 计算，不包含漏电或介质场求解。参考[直观讲解与原创场景](skills/create-interactive-courseware/references/intuition.md)了解如何从具体误区选择文字、公式、图形和交互。此课只展示一种做法。

在技能目录下运行 `python tests/rc_studio.py` 复测。已在下述四种 Chromium 视口离线验证开关、分支对照、换件、切线、预测、曲线重合和延时反馈。

## 基础组件与回归样例

**快速体验**　下载 [六个实验合辑](examples/all.html)，保存到本地并用浏览器打开。无需服务器、登录或 API 密钥。GitHub 文件页显示 HTML 源码，使用 Download raw file 下载。手机上可切换连续阅读。

## 直接试一个问题

打开合辑的 RC 充电实验，先保存初始读数。把电阻加倍，保持 t = 1 ms，观察电压。再把时间调到 2 ms，解释为什么电压与原值相同而电流不同。最后换一个初始电压，独立求解。

| 主题 | 操作与验收 |
|---|---|
| RC 充电 | 比较相同时刻与相同时间常数倍数 |
| 共射放大 | 观察负载效应，分辨增益符号和连带错误 |
| 特征方向 | 观察反向、重合以及零特征值 |
| 正弦投影 | 改变试探频率，观察正交与有限窗效应 |
| 阶跃光纤 | 改变半径、波长和 NA，比较 LP₁₁ 截止条件 |
| TDLAS | 对归一化透射率进行一周期数值积分，观察带符号的 2f 同相项 |

六个短课共 24 页，各含预测、分步推导、参数实验和迁移练习。示例展示教学机制，模型边界见[模型说明](skills/create-interactive-courseware/references/models.md)。

## 使用技能

将整个 [技能目录](skills/create-interactive-courseware) 放到支持 SKILL.md 的客户端的技能目录下，保留相对路径。例如 Codex 可放入 ~/.agents/skills/create-interactive-courseware/。可用以下请求试用。

> 使用 $create-interactive-courseware，面向学过欧姆定律、首次接触暂态电路的学生，制作一份单文件离线 HTML。先让学生预测改变电阻的影响，再用参数实验和独立题检验。附上浏览器实测范围和模型限制。

## 本地构建

```bash
cd skills/create-interactive-courseware
python examples/course.py out
python scripts/build.py out/rc.json out/lesson.html
```

默认构建只依赖 Python 3.10+ 标准库。out 里有六份单课、合辑及可编辑 JSON 和 JS。只编译可信源文件。可选 Reveal.js 打包、Playwright 测试和自定义页面见[使用手册](skills/create-interactive-courseware/references/runtime.md)。

## 验证与限制

本版在离线环境执行默认合辑与 RC 实验课回归（`audit.py`、`check_models.py`、`stress.py` 运行于 Chrome 158.0.8127.36；`layout.py`、`teaching_interactions.py`、`rc_studio.py` 运行于 Playwright Chromium 159.0.8154.6），视口为 1366×768、390×844、320×640、844×390（首屏检查另覆盖 1280×720）。本轮已统一 Design Tokens、将六课 18 条推导公式升级为原生 MathML、补齐曲线刻度/参考线/对照虚线叠图、打散预测题正确选项并支持跨页预测留痕、新增符号/方向/二次分级数值提示、增加章节目录分组与打印自动展开 `<details>`、修复表单失焦误翻页与窄屏 DOM 焦点倒序，并消除 RC 实验课 3D 极板语义色冲突、补齐深度排序与分叉区位置优化。`audit.py` 另增 SVG 退化尺寸、SVG 文本互重叠与打印展开检查。未重新执行 Reveal.js 可选构建回归，也未进行真实学生学习效果试验、跨浏览器测试或 WCAG 合规认证。

[教学设计](skills/create-interactive-courseware/references/activities.md) · [研究与项目来源](skills/create-interactive-courseware/references/sources.md) · [许可](LICENSE)
