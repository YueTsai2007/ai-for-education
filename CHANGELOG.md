# 更新记录

版本名对应仓库中的功能批次，不代表已发布同名 Git 标签、软件包或通过了后续版本的测试。查验某一修订时，以提交及其对应的 CI 运行为准。

## v4.3 候选 · 八种教学决定，八件独立作品

- 从[方法与实物对照](docs/v4.3-methodology.md)查八项 Skill 的制作规则、原创离线作品及具体拒收条件。线代课件、短卷、向量辅导、限时路线和坐标长文各有不同的学习动作；摆角实验、采样推论与滤波项目不套复习课件的格式。
- 增加公开[实物、开源机制与教育研究](docs/research/v4.3/)拆解。交互课件的公开代表作是[空间观测室](examples/column-space-3d-view.html)，通过俯视歧义、显式剖切与镜头／模型分离检验空间判断。特定教材对齐的完整复习课件及其源码、验证材料另行私下交付，不纳入公开示例。参照优秀交互长文的是论证节奏，不是页面皮肤或效果背书。
- 应试和辅导分别增加两节零基础微课；应试另有四章识题地图与 19 节回查锚点，和计时卷证据分开。规划实际按入口证据改变下一站；长文的尺端可拖，局部矩阵图与错点解释跟正文推进。[Bartosz 对标与剩余差距](docs/research/v4.3/bartosz-benchmark.md)及[独立视觉审阅](docs/research/v4.3/portfolio-visual-review.md)。
- 八个候选输出各有构建入口与反例检查，见[运行索引](scripts/build_v43_flagships.py)。保持同一工作分支 `astra/v4.2`。[候选核验记录](docs/v4.3-verification.md)汇总逐项实物复核。首轮八件公开作品 [CI 已通过](https://github.com/YueTsai2007/ai-for-education/actions/runs/53109509024)，本轮新修订须另行核验；这里不宣布发布标签或提分。

### 第二轮精修

- [七个教育开源项目](docs/research/v4.4/competitive-synthesis.md)按机制取舍：定点解释、原卷与补学分离、可回查的图和读数、证据归属。八种 Skill 同步补充作者规则和反例；跨作品最小证据交换留给 v4.4。
- 课件逐页单重点和明确翻页；规划、辅导、短卷、实验等采用各自合适的单主任务与渐进披露。简洁不以删除教学证据为代价。
- 八个 Skill 主入口重排为适用范围、核心教学决策、步骤、按需工具与示例、验收条件；长技术合同下沉至可查参考。独立复核相对链接、元数据与长文／规划单装重建，不因缩短主文取消关键限制。课件增加书籍式排印：字体层级、图文邻近、公式对齐与有意义的移动端换行。
- [教学框架选型](docs/research/v4.4/education-frameworks.md)将依赖视为体验决策，比较 Reveal.js、Slidev、KaTeX、JSXGraph、D3、Three.js、H5P、JupyterLite 的用途、运行与验收；未声称已引入每种框架。

## v4.2 · 四章线代复习样例与首稿对照

- [样例与复跑方法](evals/v4.2/README.md)：19 节目录定位、四页速记与 12 道原创题；核验关键计算、离线交互和四张 A4 的分页、章内内容与文字边界。PDF 检查不取代印件审阅。
- [首稿对照](evals/v4.2/comparison/README.md)：无 Skill、有 Skill 各三份原始交付，六份回执与原稿按指纹封存。[两位 AI 评审的独立评分](evals/v4.2/comparison/reviews/README.md)一致：对照组与 Skill 组分别平均 14.33/16、15.00/16。实时考试计时器仅见于三份 Skill 稿；视觉与创意得分持平。尚无教师评价或学生学习成效数据。
- 评审后另行修订 `exam-prep-coach` 的线代术语及窄屏排版，并在 Linux Chromium 检查 320 CSS 像素下的页面溢出与实际倒计时。修订针对当前生成器和示例，不回填六份首稿，也不改变其评分。
- 课件的[视觉设计指南](skills/create-interactive-courseware/references/visual-design.md)补充参照作品拆解与原创方案取舍；后续旗舰、八类作品及真人验证见 [v4.3–v5.0 路线图](docs/roadmap-v4.3-v5.md)，各阶段继续使用同一工作分支 `astra/v4.2`，不计为本版已完成。

## v4.1 · 教学正确性复核

- 检查八个 Skill 的判分与证据边界。区分误区、首次作答、同题重试、提示辅助与新题迁移。详见[变更及旧题库注意事项](docs/v4.1-review.md)。

## v4.0 · 多教学形式 Skill

- 论文复现将常规实验和反例分开校验，旧反例主张需显式标记 `evidence_kind`。光纤示例增加读数字体回退及可见尺寸检查。默认 README 为英文，中文见 [README.zh-CN.md](README.zh-CN.md)。
- 新增七个可独立安装、仅依赖 Python 3.10+ 标准库构建、输出严格离线 CSP 单文件 HTML 的教育 Skill：
  - `socratic-tutor-practice`（误区诊断辅导与无提示迁移练习）
  - `research-paper-repro`（论文精读与强制实测对拍/超界反例复现）
  - `curriculum-designer`（先修 DAG 与周学时校验、支持全部七类教学形式路由）
  - `explorable-articles`（Bartosz 式交互式科学长文：单栏阅读、内联状态触发与可拖拽光学图）
  - `virtual-lab-workbench`（虚拟仿真实验台：预习预测、表笔原理图、双踪示波器、先散点后理论与控制变量混淆审计）
  - `project-based-learning`（项目驱动学习：里程碑 DAG、ADR 权衡、非平凡 Starter vs Reference 自动验收与双轨量规）
  - `exam-prep-coach`（期末/专题应试复习：蓝图分值校验、计时模拟隐藏提示、双轨计分与失分超时优先级分诊）
- **P0 插件化架构解耦与第二学科验证（共 11 组示例）**：将四个重交互 Skill 的构建器/校验器拆分为「通用外壳 + 安全相对路径插件/独立校验脚本」，新增 `..`/绝对路径拦截并各增第二学科示例：
  - `research-paper-repro`：`widget_script` 插件 + 通用多序列 SVG 回退；新增 `nyquist_sampling`（零自定义 JS）。
  - `project-based-learning`：`sandbox.widget_script` 插件 + 通用验收矩阵 SVG 回退；新增 `lru_cache_project`（零自定义 JS）。
  - `explorable-articles`：`figure_runtime` + 内置 `curve-series` + 可选 `oracle_script`；新增 `fourier_epicycles`（方波部分和与 Gibbs 精确首峰 `π/(N+1)`）。
  - `virtual-lab-workbench`：`bench_script` + 可选 `model_script` + 声明式 `coverage_checks`；新增 `pendulum_lab`（AGM 完全椭圆积分精确解）。
- **P1 联动与交互增强**：
  - `exam-prep-coach`：新增逐题聚焦用时统计与超时自动勾选、错因标签差异化复盘建议及 `#handoff-json` 导出。
  - `socratic-tutor-practice`：新增带异常保护的 `localStorage` 断点续练与 `#session-handoff` 诊断摘要 JSON 导出。
  - `curriculum-designer`：新增本地进度勾选、已完成节点 `✓` 标记与解锁后续模块高亮（绿虚线 + “当前可学”）。
- `scripts/build_v4_demos.py` 统一构建并逐字节校验 `examples/` 下全部七份离线示例 HTML；`.github/workflows/courseware-checks.yml` 的 `v4-education-forms` 任务运行七套负例与三视口离线 Chromium 回归。
- 边界声明：示例验证均在本地合成/玩具模型与 Chromium 离线视口完成，不代表真实学生学习效果、完整物理仿真/工业现场可靠性、非凸/SGD 论文复现或真实考场成绩预测。

## v3.1 · 交付前六视角审稿

- 在原有八项检查和八类历史风险之上，按六个视角记录质疑、观察、证据与定位。新增草稿、复验队列与版本检查。默认草稿全部待核验，不自动签发通过。

## v3.0 · 自主教学决策

- 从学生的独立判断倒推教学表达。新增误解与证据选择、退提示、跨学科迁移和可选预测区分检查。

## v2.9 · 空间科学表达

- 视角与物理条件分离。增加参数化 SVG、可选 Three.js 适配器、剖切和无加速回退说明。光纤验证片段与五种视口测试。

## v2.8 · 连续动画与交互

- 增加可逆时间轴、对象移交、公式项、路径、拓扑、镜头与中断回归。使用按需加载，不将整套动画库注入每份课件。

## v2.7.1 · 前置质量门禁

- 从备课、教案、模块初验、整合冻结、六个审稿视角到修复复验，避免把用户当最终测试者。按风险适配，不规定视觉模板、代理数量或教学成果评分。
- 记录曾发生的图文矛盾、公式转义、模型边界、布局裁切、深链初始化、印刷漏页和版本错配等缺陷，形成八类固定历史风险；未来新问题补具体反例与复验。
- 增加可选的版本绑定验收记录检查器：要求八项审核记录、真实文件摘要、阻断问题关闭；错误或未核验不冒充通过。完整性检查不能证明实际科学性或教学效果。

## v2.7 · 专业科学图解

- 新增按学科选择的绘图依据与专业作品拆解：坐标和尺度、拓扑与参照、剖面、数据与误差、程序执行状态、证据与推断。保留跨学科原创的空间，不规定图形库、样板或画风。
- 加入可选科学图、工程连通示意及标注布局模块；比较改变画框与改变对象、交换测量顺序与改变电源，以及缺测和模型预测。能力限于文档所述模型与布局，不代替任意电路或物理量求解。
- 改进合辑中的 RC、特征方向与正弦投影图，新增独立数值和 DOM 测试、指定浏览器状态截屏。审稿基于真实画面；实际通过情况以对应提交的 CI 与图像为准，不将测试代码本身当作验收。

## v2.6.1 · 发布维护

- 修复公开示例与课程生成器脱节的问题：六课合辑从作者源重建；新增可重复的生成结果检查，以及按指定页面、交互状态、视口截取五张真实预览图的命令。保留 `layout-before.jpg` 作为历史对照，不把它说成当前效果。
- 将同一套回归用于主分支、后续开发分支及拉取请求。固定 Ubuntu 24.04；工作流仅有读取仓库的权限，不保存检出凭证、不自动提交截图。截图与清单是可下载的 CI 产物。
- 重写安装、阅读、构建和验证入口；区分发布 HTML 与作者源码，区分不需要 Node 的基础构建、可选数学排版和浏览器测试。清理“遇到多个可用构图就一定试两种”与“无固定试样数”之间的冲突，保留作者自主设计空间。
- 此版本不宣称已实现后续路线图中的自动绘图、三维引擎或学习效果评价。当前变更的实际运行结果请查 [Actions](https://github.com/YueTsai2007/ai-for-education/actions/workflows/courseware-checks.yml)。

## v2.6 · 自主教学设计与证据联读

- 先找能区分两种解释的观察条件，再决定用哪种讲法；保留原创设计的自由，不设置标杆课件。
- 增加可选的物体／探针／视角联读、教材依据表、基于实际画面的编辑复核；三者分别处理观察状态、依据追溯和审稿记录，不代替科学求解或学生试验。
- [代码修订 365d825](https://github.com/YueTsai2007/ai-for-education/commit/365d825d53671b67a1a197b5f709cd40a4c6067e) · [已通过的真实 Chromium CI](https://github.com/YueTsai2007/ai-for-education/actions/runs/53003946518)。

## v2.5 · 构图、公式与交互基础

- 可组合构图、可选 KaTeX 与 MathML、公式与图形链接、稳定场景、先预测后看证据、命名状态截图与打印回归。
- [对应 Chromium 验收](https://github.com/YueTsai2007/ai-for-education/actions/runs/53003322787)。更早的兼容性记录保存在 [README](README.md#历史兼容性证据v24)。
