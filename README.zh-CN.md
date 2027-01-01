# AI for Education

[English](README.md) · **简体中文**

[v4.2 工程核验](evals/v4.2/README.md)：前四章线代速记、离线模拟卷与 A4 打印回归。两位 AI 评审分别给[同一任务的六份封存首稿](evals/v4.2/comparison/reviews/README.md)打分，结果一致：对照组三稿平均 **14.33/16**，Skill 组三稿平均 **15.00/16**。三份 Skill 稿都有实时考试计时器，对照稿都没有；两组的视觉与创意得分持平。尚无教师评价或学生学习成效数据。

[v4.3–v5.0 开发路线](docs/roadmap-v4.3-v5.md)各阶段均使用 `astra/v4.2` 同一工作分支。另见 [v4.1 教学正确性复核](docs/v4.1-review.md)

[根目录总 Skill 入口](SKILL.md)：先按学习目标选择教学形式，再加载具体 Skill。

八个可独立安装的教育 Skill，支持从教材、试题和论文构建离线 HTML。先试用[六个短课](examples/all.html)，或[选择其他教学形式](#更多教学形式)。在 GitHub 下载 HTML 原始文件后，用浏览器打开即可操作。

[create-interactive-courseware](skills/create-interactive-courseware/SKILL.md) 是一个制作交互式自学课件的 Agent Skill，也附有能生成离线 HTML 的构建器。输入可以是教材、教师讲义、试卷或项目代码；输出的目的不是让学生把一串动画看完，而是让他在换一道题后，仍能解释自己的判断。

## v5 技术集成候选（非最终发行）

[证据台账](docs/v5-readiness.md)与[统一复跑入口](docs/v5-integration-runner.md)将工程可复现、教材式审美认可和真实学习成效分别验收。视觉方向仍在修订，不用测试数量代替审美或教学效果。

## v4.6 候选｜可访问性与真实评估

[当前验证与真人试读状态](docs/v4.6-status.md)将键盘、浏览器可访问树、数值、编辑审稿和学习增益证据分开。试读包仍为零真人记录，不将 AI 评分或功能测试当成学习效果。

## v4.5 候选｜像一本书那样开始阅读

在本地仓库直接打开[中文读本目录](examples/index.html)或 [English shelf](examples/index.en.html)；按学习问题选读八篇，也可以顺着[三章学习路线](examples/learning-path.html)继续。作者参考[独立安装与构建指南](docs/v4.5-installation.md)。阅读包只含公开作品，不含 Skill 源码，也不自动传送学习数据。

## v4.4 候选｜错题到独立异题再回卷

[学习联动与复跑方法](docs/v4.4-learning-linkage.md)：考试、规划和辅导通过本人显式选择的最小离线书签连接；原卷首答、成绩不改。其余五种形态仅声明证据角色、不声称已连接。[八种作品的教材式改稿与对标账](docs/v4.4-editorial-retrospective.md)追溯参考机制是否真实落地、改了什么及仍不足之处；并不宣布达到作者艺术水准。

## v4.3 候选作品｜按下一步要做的事来选

| 我现在想…… | 打开这份离线作品 |
|---|---|
| 俯视影子重合，能否断言空间中的点重合？ | [空间观测室：影子重合，就有解吗？](examples/column-space-3d-view.html) |
| 先学两节零基础短课、查四章识题地图，或限时做卷后找缺步 | [30 分钟证据卷](examples/evidence-exam-30.html) |
| 从向量、线性组合和秩开始，再给出一个能作证的向量 | [一问一答：向量证人](examples/vector-witness-dialogue.html) |
| 用一道入口题判断下一站，比较半小时和一小时的取舍 | [双线限时复习单](examples/linalg-review-routes.html) |
| 盯住同一枚钉，弄清换坐标时究竟什么在转 | [交互长文：转动尺子，钉子去哪了？](examples/quadratic-frame-essay.html) |
| 自己挑下一次测量角度，夹住误差越界的位置 | [摆角实验手记](examples/pendulum-boundary-notebook.html) |
| 从两组干预的残差，区分采样不足与截断误差 | [采样定理证据对页](examples/nyquist-evidence.html) |
| 拿着未达标的那条指标改滤波器，再验同一份提交 | [传感器故障收据](examples/sensor-failure-receipt.html) |

**换个题目怎么办？** [八种教学方法工作台](docs/v4.3-methodology.md)把“观察了哪种实物、换学科如何用、故意做错哪里应露馅”一一对照。长文的下一幅图要回答上一段的疑问，路线的下一站要回答学生此时的困难。[Bartosz 实物对标](docs/research/v4.3/bartosz-benchmark.md)与[八件作品的独立视觉审阅](docs/research/v4.3/portfolio-visual-review.md)记录了具体取舍、修订及剩余差距，不宣称艺术水准或教学效果同级。

**竞品与技术取舍：** [七个开源教育项目](docs/research/v4.4/competitive-synthesis.md) 和 [八个框架](docs/research/v4.4/education-frameworks.md) 的机制支撑第二轮打磨。课件逐页单重点，其他教学形式保留各自最合适的阅读路径；依赖以体验收益与验证成本决定，零依赖不是硬约束。

**公开范围：** 八件作品中，以独立空间观测课作为交互课件代表作；与特定教材对齐的完整复习课件已另行私下交付与核验，不公开其源码、课件或验证材料。见[公开 3D 设计研究](docs/research/v4.3/v43-3d-learning-plan.md)与[候选版核验记录](docs/v4.3-verification.md)。首轮公开检查点的 [CI 已通过](https://github.com/YueTsai2007/ai-for-education/actions/runs/53109509024)，后续增量须另行验证；没有真人学习成效结论。

## v3.1 · 遇到新教材怎样决定讲法

从 [Skill 入口](skills/create-interactive-courseware/SKILL.md) 开始。先用真实题目定位学生需要独立作出的判断，比较两种解释，选能区分它们的证据，再决定表现形式。制作端按需调用下列工具。既有课件无需更换引擎。

维护时用[独立任务评测](skills/create-interactive-courseware/tests/skill-routing.md)区分自动选择、教学设计、只审查和最小修复。

[查看 v3.1 逐项核验](docs/v3.1-verification.md)，包含分镜复测记录、运行时检查和未验证范围。

| 遇到的问题 | 先读 | 可执行核验 |
|---|---|---|
| 公式、器件或路径跨页后认不出来 | [连续推演](skills/create-interactive-courseware/references/continuous-scenes.md) | 对象身份、反向拖动、切页中断和离散拓扑 |
| 旋转模型看不出到底改了什么 | [空间模型](skills/create-interactive-courseware/references/spatial-models.md) | 镜头独立、剖面读数、WebGL 降级 |
| 学生可以用错误理由答对 | [自主教学设计](skills/create-interactive-courseware/references/teaching-design.md) | 比较区间、分类预测和迁移条件 |
| 返修后旧截图被当作新版本证据 | [六视角复核](skills/create-interactive-courseware/references/review-cycle.md) | 绑定候选、发现漏项、排列复验任务并核对证据 |

[光纤单模边界](examples/fiber-studio.html) 是一个离线验证片段。先改变视角，再改变半径，最后保持半径换波长。它采用 SVG 正交投影，独立的 Three.js 适配器用最小几何测试验证。这个示例没有求解真实光场，也不规定其他课程的画面。

从仓库根目录运行以下命令。交付流程见[审稿说明](skills/create-interactive-courseware/references/review-cycle.md)。示例测试不会代替新教材自身的验收。

```bash
cd skills/create-interactive-courseware
node tests/timeline.cjs
python tests/skill_decisions.py
python scripts/contrast.py tests/fixtures/contrast.json
python scripts/build_studio.py ../../examples/fiber-studio.html --check
python tests/fiber_studio.py ../../examples/fiber-studio.html
```

浏览器测试使用 Playwright 与 PATH 中的 Chromium。可选空间测试另需在 NODE_PATH 下安装 three@0.180.0，运行 `python tests/scene_tools.py`。所有新增能力均从 v2.7.1 的发布检查延伸而来。

## 从教材里的一处难点开始

例如，学生会背“电容电压不能突变”，却觉得把已充电的理想电容断开后，电压会立刻变为零。这时最有用的不是一部三维大片，而是请他画出**开关刚断开后，电荷可以沿哪条闭合路径离开**。开路与接入放电电阻的结果不同；把相同初始电压下的两种电路和曲线对照，方程才有了要解释的对象。若课程讨论实际电容，再明确漏电路径，不把理想模型的结论推到现实。

这只是一个判断方式，不是课件范本。作者应先读本课实际资料，再决定该把什么放大、叠加、变动或干脆留白。16 种构图允许任选、混合、改写或不用；不规定标杆课、固定样板数和动画配额。**检验学生能否根据证据区分两种原本容易混淆的解释，而不是作品像不像某个示例。**

## 先用哪一条路径？

- **只想上课**：下载[六个短课合辑](examples/all.html)或[独立 RC 实验](skills/create-interactive-courseware/examples/rc-studio.html)，在浏览器里打开。单文件即可，不用安装 Python、Node，也不需要联网。GitHub 文件页请用 **Download raw file**，而不是保存网页外壳。
- **要让 AI 制作新课件**：安装下方的 Skill，让它先读你的教材和试题。现成的六课是演示，不是必须仿照的课纲。
- **要自己构建或参与开发**：从仓库根目录按下面命令重建；根目录的 [`examples/all.html`](examples/all.html) 是发布产物，不是备课源文件。升级内容或排版应改 [课程源码](skills/create-interactive-courseware/examples/course.py) 及相应组件，再重新生成。

### 安装 Skill

将[整个目录](skills/create-interactive-courseware)（含 `SKILL.md`、`references/`、`scripts/`、`assets/` 等）复制到支持 Agent Skills 的客户端。以 Codex 的个人目录为例：检出本仓库后，在仓库根目录执行。以下命令不会覆盖已有安装；已安装者请先比较本地修改，再更新整个目录。Windows 用户也可以直接复制同一目录。

```sh
mkdir -p ~/.agents/skills
test ! -e ~/.agents/skills/create-interactive-courseware && \
  cp -R skills/create-interactive-courseware ~/.agents/skills/
```

调用示例：

> 用 $create-interactive-courseware，根据我的讲义和练习题制作离线 HTML。读者学过欧姆定律，但总分不清开关断开后哪些量还能改变。请先核对原题中的电路和参考方向，选择能消除这个误解的讲法，再给一道改了连接方式的题让我独立判断。不要套用固定样课。

### 不安装 Skill，直接构建

```bash
cd skills/create-interactive-courseware
python examples/course.py out
python scripts/build.py out/rc.json out/lesson.html
```

默认构建仅需 Python 3.10+ 标准库，原生 MathML 不需要 Node。已有课照常可用。选用 TeX 预渲染才需要构建机有 Node 和本地 KaTeX；选用 Reveal.js 需要它的本地发行目录；Playwright、Pillow、jsdom 属于相应的开发测试，不是发给学生的依赖。只编译可信的课程源，因为构建器会原样内嵌作者的 HTML 和脚本。具体参数见[运行接口](skills/create-interactive-courseware/references/runtime.md)。

## 更多教学形式

v4 新增七个 Skill，共提供 11 组示例。构建器使用 Python 3.10+ 标准库，输出带内容安全策略的单文件 HTML。四个 Skill 支持本地插件。请仅运行已审阅且可信的脚本，路径检查不能隔离代码执行。

| 教学形式 Skill | 核心机制与解耦架构 | 示例（含第二学科对照） |
|---|---|---|
| [explorable-articles](skills/explorable-articles/SKILL.md) | Bartosz 式单栏交互长文 + 内联状态触发；通用构建器内置 `curve-series`，学科舞台经 `figure_runtime` / `oracle_script` 插件挂载 | [相机针孔与光圈（HTML）](examples/explorable-article-demo.html) · 源码含第二学科 `fourier_epicycles` |
| [virtual-lab-workbench](skills/virtual-lab-workbench/SKILL.md) | 预习预测 → 先散点后理论 → 声明式 `coverage_checks` 混淆审计；学科装置与求解器经 `bench_script` / `model_script` 挂载 | [RLC 串联谐振（HTML）](examples/virtual-lab-demo.html) · 源码含第二学科 `pendulum_lab`（AGM 精确解） |
| [socratic-tutor-practice](skills/socratic-tutor-practice/SKILL.md) | 误区诊断探查 → 最小反例纠偏 → 提示记账 → 无提示迁移；支持 `localStorage` 续练与诊断交接 JSON 导出 | [跨学科诊断练习（HTML）](examples/tutor-practice-demo.html) |
| [research-paper-repro](skills/research-paper-repro/SKILL.md) | 论文符号词典 → 强制本地实测对拍（SHA-256 + `match`/`bound`）+ 超界反例 + `gap`；支持 `widget_script` 或通用多序列 SVG 曲线回退 | [Polyak 1964 重球动量（HTML）](examples/paper-repro-demo.html) · 源码含第二学科 `nyquist_sampling` |
| [project-based-learning](skills/project-based-learning/SKILL.md) | 里程碑 DAG + ADR 权衡 + 非平凡 Starter/Reference 可执行对拍 + 双轨量规；支持 `sandbox.widget_script` 或通用验收矩阵回退 | [1D 因果传感滤波（HTML）](examples/pbl-studio-demo.html) · 源码含第二学科 `lru_cache_project` |
| [exam-prep-coach](skills/exam-prep-coach/SKILL.md) | 蓝图校验（100 分）+ 计时模拟隐藏题眼 + 逐题计时自动标超时 + 错因标签差异化建议 + 复盘交接 JSON | [线性代数期末模拟排雷卷（HTML）](examples/exam-prep-demo.html) |
| [curriculum-designer](skills/curriculum-designer/SKILL.md) | 逆向目标与里程碑 → 先修 DAG 无环与周学时校验 → 七类形式路由 + 本地完成进度勾选与自动解锁高亮 | [6 周信号与一阶优化路线图（HTML）](examples/curriculum-roadmap-demo.html) |

论文复现默认引用正常实验。若主张描述超界失效，请在该主张中设置 `"evidence_kind": "counterexample"`，仅引用反例 ID。详见[复现验证与证据边界](skills/research-paper-repro/references/repro-verification.md)。

从仓库根目录安装，按需把 `skill` 改为上表的目录名。目标已存在时跳过复制。

```sh
skill=explorable-articles
mkdir -p ~/.agents/skills
test ! -e "$HOME/.agents/skills/$skill" && cp -R "skills/$skill" ~/.agents/skills/
```


维护者可在仓库根目录校验生成产物一致性并运行全部七套回归（含负例、路径越界检查与三视口离线 Chromium 检查）：

```sh
python3 -W error scripts/build_v4_demos.py --check
python3 -W error skills/explorable-articles/tests/test_explorable_article.py
python3 -W error skills/virtual-lab-workbench/tests/test_virtual_lab.py
python3 -W error skills/socratic-tutor-practice/tests/test_tutor_practice.py
python3 -W error skills/research-paper-repro/tests/test_paper_repro.py
python3 -W error skills/project-based-learning/tests/test_pbl.py
python3 -W error skills/exam-prep-coach/tests/test_exam_prep.py
python3 -W error skills/curriculum-designer/tests/test_curriculum.py
```

**诚实边界**：交互式光学长文忽略衍射与像差，傅里叶示例为理想方波部分和；RLC 实验台忽略电感 ESR 与寄生参数，单摆动画用等周期余弦相位示意（周期数值为 AGM 精确解）；诊断状态机与本地进度保存不代表跨时间真实掌握；论文精读仅在二维病态二次函数和理想正弦采样上运行复现（非凸与 SGD 标为 `gap`）；PBL 基准为合成波形与内存字典演示，不代表工业现场可靠性；应试模拟卷不预测真实考场分数；课程路线图周学时为规划估算值。

## v2.7.1：把返工提前解决

正式交付执行[前置质量关卡](skills/create-interactive-courseware/references/release-gates.md)：资料与教案先核，模块边做边查，成品按六个视角独立复核、修复并复测。可选 `python scripts/release_gate.py path/to/release.json`（在 Skill 目录运行）验证审核记录完整性、文件摘要、[八类历史缺陷复验](skills/create-interactive-courseware/references/regression-catalog.md)与阻断问题关闭；不会替代真实课堂、科学或视觉审查。

## v2.7：为知识设计准确且可读的科学图解

绘图不是在教材里装饰一个结论。纸张拉宽时，原本垂直的向量仍应垂直；交换万用表表笔能让读数变号，却不一定改变电路中的电流；缺测位置出现预测曲线，也不代表那里有实测点。这一版用这些可判别的差异改进插图方法。编写其他学科课件时应自行发现该课值得表现的关系，不必复制示例。

| 哪个表达难点 | 可选方法和工具 |
|---|---|
| 数学几何与数据的精确读取 | [数学与数据图](skills/create-interactive-courseware/references/math-data-illustration.md)：`ScientificPlot.draw`、`frame`、`ticks`、`segments`、`angle` 辅助等比例几何、明确单位和定义域、样本/模型及缺测的区分。 |
| 工程原理图与结构 | [工程插图](skills/create-interactive-courseware/references/engineering-illustration.md)：从端口及电气网络恢复导线几何，区分交叉与连接；`SchematicFigure.compile` 检查所描述的拓扑，`readVoltage` 与 `seriesDivider` 供指定理想分压器教学使用。 |
| 标注拥挤但对象不能随意挪动 | [可选标注布局](skills/create-interactive-courseware/references/annotation-layout.md)：独立于对象本身布置文字和引线，必要时保留编号及对应图例；在实际窄屏复查读序，不压缩到难辨。 |
| 从教材推导出专业、准确的视觉语言 | [学科绘图判断依据](skills/create-interactive-courseware/references/discipline-figure-standards.md)、[作品拆解](skills/create-interactive-courseware/references/visual-research.md)：借鉴 Bartosz 的结构与读数联读、3Blue1Brown 的几何构建、Distill 的证据与解释、Red Blob Games 的算法状态，以及 Observable Plot、Penrose、CircuiTikZ、Mafs 和 IBM 的具体方法。 |

这些是作者可按需内嵌的小工具和写作指南，不是通用仿真求解器、自动绘制任意电路的 CAD 工具、科学正确性保证或强制版式。原有默认构建仍然可用。复杂定量模型与教学证据仍由作者提供并独立检验；标注排布不得通过移动本应固定的几何对象“修好”重叠。

六课合辑中的正弦投影、特征方向和 RC 对照图也用于审查读序、方向、尺度与符号。这一轮新增图形和模型的独立数值、DOM 和真实 Chromium 回归；运行结果及 PNG 请在对应提交的 [Actions](https://github.com/YueTsai2007/ai-for-education/actions/workflows/courseware-checks.yml) 核对（`courseware-state-evidence/v27/`）。没有看到实际图的状态仍需检查，不能把脚本存在当成已通过，也不能由截图推断实际学习效果。

## v2.6：改讲法，而不只是换外观

同一张 RC 充电图，可以拿来背公式，也可以问：“电阻翻倍，最后两只电容都会充到电源电压。只看终点，能认出哪个电阻更大吗？”对于接到同一正直流电源、从零电压起充的相同理想电容，比较**充电途中同一时刻**的电压就能分辨：电压较低的那一路电阻较大。这种改动不用新组件，却把学生从看答案变成了选择证据。若初始电压本就等于电源，两条曲线始终重合，这个实验不再能判别。

| 备课时碰到的问题 | 现在怎么做 |
|---|---|
| 演示很漂亮，但错误解释也能说通 | [直观讲解](skills/create-interactive-courseware/references/intuition.md)和[讲法对照](skills/create-interactive-courseware/references/seven-methods.md)：找能让两种解释产生不同预测的条件。若一张图已足够，不做交互，也不为交差另做一版。 |
| 读者把剖面示意当作实测结果 | [科学图解](skills/create-interactive-courseware/references/scientific-illustration.md)：分清照片拍到的、模型假设的和图上算出的。转动器件是换视角，改变偏置才是换实验条件；两类操作不能混用。 |
| 照着例题会，换个条件就不会 | 从[教材与教案](skills/create-interactive-courseware/references/teaching.md)核到具体条件，用[学习活动](skills/create-interactive-courseware/references/activities.md)设计去掉提示的新题。考点依据和题源另记，不把原创题说成老师原题。 |
| 网页测试通过，人在手机上却读反了 | 依[视觉编辑复核](skills/create-interactive-courseware/references/visual-editorial-review.md)先读真实截屏：箭头到底指谁、公式负号读不读得到？同一页面状态和视口改前改后对照；没看到的状态标为未查。 |

可单独取用[物体／探针／视角联读辅助](skills/create-interactive-courseware/assets/runtime/linked-probe.js)、[作者侧教材依据表及检查命令](skills/create-interactive-courseware/references/evidence-map.md)或[真实截屏复核说明](skills/create-interactive-courseware/references/visual-editorial-review.md)。它们分别辅助状态管理、核对记录、人工看图，不是仿真求解器、自动事实核验或美观打分。

### 八类参考，借的是方法

| 参考 | 值得带走的一招 |
|---|---|
| [Bartosz Ciechanowski · 相机与镜头](https://ciechanow.ski/cameras-and-lenses/) | 不从镜头剖面大全开始，先让裸传感器尝试成像；前一步暴露的难题说明为什么要引入下一个部件。 |
| [3Blue1Brown · 傅里叶变换](https://www.3blue1brown.com/lessons/fourier-transforms/) | 把绕圈的速度和曲线重心与公式里的量一一对应，让读者说出一个运算做了什么，再推公式。动图本身不是证明。 |
| [Distill · 怎样读 t-SNE](https://distill.pub/2016/misread-tsne/) | 让原始数据已知的例子和输出图并排，看出可视化可能造成的误读；不要靠图“看着像”就下结论。 |
| [PhET · Wave Interference](https://phet.colorado.edu/en/simulations/wave-interference) | 把判别交给学生：选一个位置、只改一个因素，用观察来支持或推翻原判断，而非照着预设动画点下一步。 |
| [Mathigon · Rigid Transformations](https://mathigon.org/course/transformations/rigid) | 从辨认刚性变换走到画对称轴、画反射后的图形。借用时把“认出来”和“独立做出来”分开，提示只给下一处可观察的线索。 |
| [Tufte · Beautiful Evidence](https://www.edwardtufte.com/book/beautiful-evidence/) 与 [Tufte CSS（排版实现）](https://edwardtufte.github.io/tufte-css/) | 图注跟在它所解释的图旁。换成单列时，决定正负、方向和单位的文字仍留在图边，不藏在注释开关里。 |
| [IBM Design Language · 2x Grid](https://www.ibm.com/design/language/2x-grid/) | 用共同的对齐线和间距把图、式、正文读成一组；同一套规则可以容纳跨栏主图和窄幅推导，不强求一套构图。 |
| [OpenStax · Kirchhoff’s Rules](https://openstax.org/books/university-physics-volume-2/pages/10-3-kirchhoffs-rules)、[Interactive Linear Algebra · Diagonalization](https://textbooks.math.gatech.edu/ila/diagonalization.html) | 用旧方法不够用的例子引入新规律；写出定理的适用条件，再找不满足条件的例子解释为什么。指定主教材仍决定符号和范围。 |

右栏是可借鉴的备课选择，不是必须模仿的样板，也不是引进素材的许可。可以只借一招，或不用任何一招。更多按难点分类的比较见[作品拆解](skills/create-interactive-courseware/references/visual-research.md)。

## v2.5 起已有的能力

| 什么时候值得用 | 设计选择与验收 |
|---|---|
| 学生知道两个量，却看不出它们为什么相关（P2） | 让相关证据在同一视野；复杂推导可以单栏板书，不为统一外观硬排双栏。参考[设计系统](skills/create-interactive-courseware/references/design-system.md)和[16 种可组合版式](skills/create-interactive-courseware/references/composition-recipes.md)。 |
| 一个符号或对象在变化中“丢了”（P3） | 保留对象、坐标和尺度；让同一参数下的图、数值、公式对应。先问光靠静态标注是否足够，再决定要不要交互或三维。参阅[科学图解与稳定场景](skills/create-interactive-courseware/references/scientific-illustration.md)和[模型与边界](skills/create-interactive-courseware/references/models.md)。需要严谨长式或图中量的定位时，另选[数学排版与页内链接](skills/create-interactive-courseware/references/math-and-links.md)。 |
| 不确定某种讲法是否能呈现关键证据（P4，可选） | 用**当前课程**的一个真实片段试，不另造一门“标杆课”。若要训练独立判断，可以先记下预测，再看证据、修正理由，用新条件检验。见[学习活动](skills/create-interactive-courseware/references/activities.md)。 |
| 准备交付（P5） | 核对定理条件、原题和图文；实际操作最易出错的状态，单列打印、手机、键盘或减少动效中适用的检查。报告哪些是实测、哪些仍未知。见[评审与发布](skills/create-interactive-courseware/references/review-release.md)。 |

### 既有接口与适用范围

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

### 什么已经验证，什么仍需验证？

- [v2.6 对应提交的 Chromium 回归](https://github.com/YueTsai2007/ai-for-education/actions/runs/53003946518)已经通过，包括模型联读、依据表及视觉编审检查；[v2.5 的独立记录](https://github.com/YueTsai2007/ai-for-education/actions/runs/53003322787)保留供回查。它们是**特定版本、视口和样例**的结果，不是后续版本自动通过的证明。
- 维护者可在 [GitHub Actions](https://github.com/YueTsai2007/ai-for-education/actions/workflows/courseware-checks.yml) 查看当前提交的实际结果。发布示例有两道不同的检查：重新生成的 HTML 是否与仓库一致；用真实 Chromium 在指定页面、视口和交互状态下截到的图究竟是什么样。成功的截图步骤提供 `courseware-public-previews`（五张 JPEG 和拍摄清单）供下载；不自动改写仓库。
- 文件一致、无溢出及数值断言通过，不等于图解好懂。编辑应实际打开图，读一遍标注、单位和方向，再操作一次。未做真机或学生试验，就不据此声称通过相应验收。

在仓库根目录可以单独复核公开示例。修改源文件后，用 `--rebuild` 有意更新发布 HTML；只验不写时用 `--check`：

```bash
python scripts/refresh_examples.py --check
# 安装项目 CI 使用的 Playwright / Chromium、Pillow 和中文字体后：
python scripts/refresh_examples.py --capture /tmp/courseware-public-previews
```

要复算 v2.6 的四项作者侧检查，从仓库根目录执行：

```bash
cd skills/create-interactive-courseware
python tests/check_teaching_contrasts.py
node tests/linked_probe.cjs
python tests/evidence_map.py
python tests/editorial_review.py
```

以上不需要真实浏览器，最后一项只用合成图验证审稿流程。要看实际渲染，请用上面的捕获命令或工作流产物。更多版本信息见[更新记录](CHANGELOG.md)。

## 下载与预览

v2.7 的三个独立小课与回归测试共用源码，无需安装即可下载供阅读：

- [数学与数据图：坐标变换与缺测（HTML）](examples/scientific-plot-demo.html)。
- [工程图：交换表笔与反转电源（HTML）](examples/engineering-divider-demo.html)。
- [算法图：第一次入队与最短路径（HTML）](examples/annotation-graph-demo.html)。

这些片段用于检验特定科学图解和标注方法，不是新课件必须模仿的模板。像其他示例一样保存 raw file，浏览器打开即可。维护者在仓库根目录执行 `python scripts/build_figure_demos.py --check` 检查三份下载文件与测试共用的构建函数输出逐字节一致，修改源码后以 `--rebuild` 同步；生成只需 Python 和 Node，不需要浏览器或联网。

- [六个短课合辑（24 页）](examples/all.html)：RC 充电、共射放大、特征方向、正弦投影、光纤截止、TDLAS。第 13 页可拖动竖线，对齐信号、试探波和乘积；某一时刻同号，并不保证整段积分为正。
- [RC 独立实验课](skills/create-interactive-courseware/examples/rc-studio.html)：切换开关，对照同一初态之后的轨迹。极板是三维坐标的 SVG 投影，不是电场数值求解器。
- [图文编排参考](skills/create-interactive-courseware/references/visual-research.md) · [七种讲法对照](skills/create-interactive-courseware/references/seven-methods.md) · [资料来源](skills/create-interactive-courseware/references/sources.md)。用于借鉴方法，不规定外观，也不授权转载原作素材。

[手机上的实际截屏](examples/mobile-preview.jpg) · [特征方向](examples/eigen-preview.jpg) · [独立 RC 实验](examples/rc-preview.jpg)。下图是合辑中的同轴视图；截屏展示指定状态，下载 HTML 才能操作。

![同一条时间游标贯穿信号、试探波和瞬时乘积](examples/layout-preview.jpg)

## 历史兼容性证据（v2.4）

旧版已对默认合辑和 RC 实验课进行离线回归，覆盖 1366×768、390×844、320×640、844×390 四种 Chromium 视口，首屏另测 1280×720。旧版 `audit.py`、`check_models.py`、`stress.py` 使用 Chrome 158.0.8127.36；`layout.py`、`teaching_interactions.py`、`rc_studio.py` 使用 Playwright Chromium 159.0.8154.6。检查包括 MathML、读数与叠图、输入反馈、键盘与窄屏读序、SVG 标注及打印折叠区展开。这是那些版本和样例的记录，不能自动推及修改后的课件、所有浏览器或全部设备。该轮未重跑可选 Reveal.js，也不构成 WCAG 认证或学习效果试验。

[许可](LICENSE)
