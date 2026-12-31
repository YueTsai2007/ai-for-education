# AI for Education

[create-interactive-courseware](skills/create-interactive-courseware/SKILL.md) 是一个制作交互式自学课件的 Agent Skill，也附有能生成离线 HTML 的构建器。输入可以是教材、教师讲义、试卷或项目代码；输出的目的不是让学生把一串动画看完，而是让他在换一道题后，仍能解释自己的判断。

## 从教材里的一处难点开始

例如，学生会背“电容电压不能突变”，却觉得把已充电的理想电容断开后，电压会立刻变为零。这时最有用的不是一部三维大片，而是请他画出**开关刚断开后，电荷可以沿哪条闭合路径离开**。开路与接入放电电阻的结果不同；把相同初始电压下的两种电路和曲线对照，方程才有了要解释的对象。若课程讨论实际电容，再明确漏电路径，不把理想模型的结论推到现实。

这只是一个判断方式，不是课件范本。作者应先读本课实际资料，再决定该把什么放大、叠加、变动或干脆留白。16 种构图允许任选、混合、改写或不用；不规定标杆课、固定样板数和动画配额。**检验学生能否根据证据区分两种原本容易混淆的解释，而不是作品像不像某个示例。**

## 使用

将整个[技能目录](skills/create-interactive-courseware)放入支持 `SKILL.md` 的客户端并保留相对路径；例如 Codex 可放入 `~/.agents/skills/create-interactive-courseware/`。一个可以直接改写的请求：

> 用 $create-interactive-courseware，根据我的讲义和练习题制作离线 HTML。读者学过欧姆定律，但总分不清开关断开后哪些量还能改变。请先核对原题中的电路和参考方向，选择能消除这个误解的讲法，再给一道改了连接方式的题让我独立判断。不要套用固定样课。

也可以不安装 Skill，只使用构建器：

```bash
cd skills/create-interactive-courseware
python examples/course.py out
python scripts/build.py out/rc.json out/lesson.html
```

原有基础构建使用 Python 3.10+ 标准库；浏览器离线打开生成的 HTML 即可。只编译可信源文件。需要可选的 Reveal.js、浏览器测试或自定义页面时看[构建与运行说明](skills/create-interactive-courseware/references/runtime.md)。旧课不必为了使用新能力改换引擎。

## v2.5：按需要取用能力

| 什么时候值得用 | 设计选择与验收 |
|---|---|
| 学生知道两个量，却看不出它们为什么相关（P2） | 让相关证据在同一视野；复杂推导可以单栏板书，不为统一外观硬排双栏。参考[设计系统](skills/create-interactive-courseware/references/design-system.md)和[16 种可组合版式](skills/create-interactive-courseware/references/composition-recipes.md)。 |
| 一个符号或对象在变化中“丢了”（P3） | 保留对象、坐标和尺度；让同一参数下的图、数值、公式对应。先问光靠静态标注是否足够，再决定要不要交互或三维。参阅[科学图解与稳定场景](skills/create-interactive-courseware/references/scientific-illustration.md)和[模型与边界](skills/create-interactive-courseware/references/models.md)。需要严谨长式或图中量的定位时，另选[数学排版与页内链接](skills/create-interactive-courseware/references/math-and-links.md)。 |
| 不确定某种讲法是否能呈现关键证据（P4，可选） | 用**当前课程**的一个真实片段试，不另造一门“标杆课”。若要训练独立判断，可以先记下预测，再看证据、修正理由，用新条件检验。见[学习活动](skills/create-interactive-courseware/references/activities.md)。 |
| 准备交付（P5） | 核对定理条件、原题和图文；实际操作最易出错的状态，单列打印、手机、键盘或减少动效中适用的检查。报告哪些是实测、哪些仍未知。见[评审与发布](skills/create-interactive-courseware/references/review-release.md)。 |

### 新接口与实际适用范围

- CSS 构图按 `.cw-compose` 作用域启用，不改造已有课件。用空的 `data-tex` 公式占位符和可选式号做严格渲染；公式和图的联动需要作者明确绑定符号、对象与原生按钮。
- `lab({scene:{mount}})` 可以保留持久图元、参数快照、同帧绘制与销毁逻辑，仍允许旧 `render/mount`。它不是新的数值求解器或内置 3D 引擎；作者负责实际模型和证据图。
- `data-inquiry` 与 `form[data-transfer]` 是可选的判断、证据、修改与独立作答接口。它们保留当前文档中的选择及提示使用状态，不建立跨设备学习档案。
- 状态验收可保存命名断言、PNG 与打印 PDF，并比较同环境基线；视觉美感及公式、模型教学正确性仍需人工与独立算例核对。

启用 LaTeX（默认 MathML 路径不需要 Node）：

```bash
cd skills/create-interactive-courseware
npm install --prefix vendor --ignore-scripts katex@0.16.22
python scripts/build.py lesson.json lesson.html --katex vendor/node_modules/katex
```

可选的 `--reveal vendor/node_modules/reveal.js` 可与 KaTeX 合用；需要本地 Reveal.js 5.x，仍只封装原有扁平章节。可选功能的参数及回归命令见[运行接口](skills/create-interactive-courseware/references/runtime.md)，不把演示课当成模板。

### 本轮验证记录（v2.5）

| 检查 | 已实际执行的范围 |
|---|---|
| 版式与旧课程 | 16 种作用域构图结构/隔离测试通过；重新生成既有六课合辑（24 页、6 个实验），使用 jsdom 操作全部 17 个滑块的两个端点。 |
| 场景接口 | jsdom 检查普通和减少动效两种模式，以及图元/焦点身份、同帧合并、快照复原、旧版接口、销毁。 |
| 数学与导航 | 用 KaTeX 0.16.22 执行严格离线预渲染和失败案例；验证内嵌字体、公式语义链接、页内锚点及 Reveal.js 5.2.1 路径的 DOM 行为。 |
| 学习接口 | DOM 测试核查初始隐藏、预测/修改记录、独立作答及反馈，兼容旧组件。 |
| 命名状态验收 | 3 个一般单测通过；真实浏览器的状态与注入错误测试未执行（跳过）。 |

以上 DOM 测试**不是真实浏览器视觉回归**。本轮运行环境缺少可启动的 Chromium（启动尝试受限），未完成 v2.5 截图、打印 PDF 和设备布局验收；状态检查记录为 `blocked-before-capture`。无新版美感评分、真机/跨浏览器验证、读屏认证或学生学习效果数据。发布自己的课件前，应在可用浏览器里复测真实页面，而不是沿用任何旧成绩。

## 可下载的既有实例

- [六个短课合辑（24 页）](examples/all.html)：RC 充电、共射放大、特征方向、正弦投影、光纤截止、TDLAS。第 13 页可拖动竖线，对齐信号、试探波和乘积；某一时刻同号，并不保证整段积分为正。
- [RC 独立实验课](skills/create-interactive-courseware/examples/rc-studio.html)：切换开关，对照同一初态之后的轨迹。极板是三维坐标的 SVG 投影，不是电场数值求解器。
- [图文编排参考](skills/create-interactive-courseware/references/visual-research.md) · [七种讲法对照](skills/create-interactive-courseware/references/seven-methods.md) · [资料来源](skills/create-interactive-courseware/references/sources.md)。用于借鉴方法，不规定外观，也不授权转载原作素材。

在 GitHub 文件页选择 **Download raw file**，保存后在浏览器中打开。可以[看手机效果](examples/mobile-preview.jpg)或先看下面的同轴图，但不要用截图代替实际操作。

![同一条时间游标贯穿信号、试探波和瞬时乘积](examples/layout-preview.jpg)

## 历史兼容性证据（v2.4）

旧版已对默认合辑和 RC 实验课进行离线回归，覆盖 1366×768、390×844、320×640、844×390 四种 Chromium 视口，首屏另测 1280×720。旧版 `audit.py`、`check_models.py`、`stress.py` 使用 Chrome 158.0.8127.36；`layout.py`、`teaching_interactions.py`、`rc_studio.py` 使用 Playwright Chromium 159.0.8154.6。检查包括 MathML、读数与叠图、输入反馈、键盘与窄屏读序、SVG 标注及打印折叠区展开。这是那些版本和样例的记录，不能自动推及修改后的课件、所有浏览器或全部设备。该轮未重跑可选 Reveal.js，也不构成 WCAG 认证或学习效果试验。

[许可](LICENSE)
