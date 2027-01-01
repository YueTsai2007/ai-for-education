# 更新记录

版本名对应仓库中的功能批次，不代表已发布同名 Git 标签、软件包或通过了后续版本的测试。查验某一修订时，以提交及其对应的 CI 运行为准。

## v4.0 扩展分支（`v4-education-forms`）· 多教学形式 Skill

- 在不改动 `skills/create-interactive-courseware/` 的前提下，新增三个可独立安装、仅依赖 Python 3.10+ 标准库构建的 Skill：`socratic-tutor-practice`（误区诊断辅导与无提示迁移练习）、`research-paper-repro`（论文精读与强制实测对拍/超界反例复现）、`curriculum-designer`（先修 DAG 与周学时校验、教学形式路由）。
- 新增 `scripts/build_v4_demos.py` 与三份严格 CSP 单文件离线示例（`examples/tutor-practice-demo.html`、`examples/paper-repro-demo.html`、`examples/curriculum-roadmap-demo.html`），并在 `.github/workflows/courseware-checks.yml` 中增加独立的 `v4-education-forms` 回归任务。
- 边界声明：示例验证均在本地样例与 Chromium 离线视口完成，不代表真实学生学习效果、非凸/SGD 完整论文复现或跨浏览器全部兼容性。

## v2.7.1 · 前置质量门禁

- 从备课、教案、模块初验、整合冻结、六个审稿视角到修复复验，避免把用户当最终测试者。按风险适配，不规定视觉模板、代理数量或教学成果评分。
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
