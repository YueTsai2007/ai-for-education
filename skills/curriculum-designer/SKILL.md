---
name: curriculum-designer
description: 面向大学课程与个人自学路径做逆向课程设计：校验先修知识有向无环图（DAG）、周学时上限与学习目标覆盖度，按认知任务把每个模块路由至合适的教学形式 Skill（交互课件 / 误区诊断辅导 / 论文精读复现 / 综合项目），并生成可离线打开的交互式学习路线图 HTML。适用于多模块路线规划与总复习编排；不把排期模板冒充经实证验证的学习时长或掌握率。
---

# 课程体系与交互式学习路线设计

## 目标与原则

好的课程路线不是知识点清单，而是**先修依赖严密、每周负荷均衡、教学形式各司其职、验收证据清晰**的学习地图。

- **逆向设计**：先定义可测量的 `outcomes`（学习成果）与 `milestones`（验收里程碑），再倒推模块、先修依赖与练习形态。
- **DAG 严格无环且时序一致**：`validate_curriculum.py` 通过拓扑分层检测循环依赖、悬空先修以及「先修周次晚于后续周次」的倒置错误。
- **按认知任务路由教学形式**：
  - 概念直观建立 / 动态推导 → `courseware`（`create-interactive-courseware`）
  - 易错概念排雷 / 独立迁移核验 → `tutor-practice`（`socratic-tutor-practice`）
  - 文献假设辨析 / 可运行复现与反例 → `paper-repro`（`research-paper-repro`）
  - 开放综合应用 → `project`（`custom-project`）
- **诚实标明规划边界**：学时预算为规划估算值，不代表真实学习者一定能在该时长内达成掌握。

详规见 [逆向设计与形式路由](references/curriculum-design.md) 与 [校验规则与边界](references/validation-and-boundaries.md)。

## 工作流程

1. 明确目标学习者起点、总学时预算 `total_hours_budget`、每周上限 `max_hours_per_week` 与核心限制条件。
2. 编写可测量的 `outcomes`、带先修依赖 `prerequisites` 的 `modules` 以及要求独立产出的 `milestones`。
3. 运行校验与离线路线图构建：
   ```bash
   python3 skills/curriculum-designer/scripts/validate_curriculum.py validate path/to/curriculum.json
   python3 skills/curriculum-designer/scripts/build_roadmap.py path/to/curriculum.json out/roadmap.html
   ```
   `build_roadmap.py` 会强制先运行 `validate_curriculum.py`；出现循环依赖、先修周次倒置、超负荷或未覆盖目标时拒绝构建。

### 限时复习不必做成周计划

先问「多给半小时，什么能做得更深，什么证据却不能省？」画一张**分叉支援、共用出口**的时间账。结构示例 [双线复习单](examples/review-routes/routes.json) 沿用 schema 1；[小型构建器](examples/review-routes/build.py) 先运行原校验器，再逐路径查总分钟、重复站、硬先修、公共出口。运行 `python3 skills/curriculum-designer/examples/review-routes/build.py` 可重建 [限时路线实物](../../examples/linalg-review-routes.html)。若用户要学期路线，继续用原 DAG 构建器，不硬套双线格式。

**路线还要解释为什么现在走这一步。** 若题目要求个性化规划，用一个真实阻塞及等价表示做分诊；保留初答，记录支援后的新观察。验证同一预算下正确、错误、恢复三种状态分别推荐什么，明确未覆盖项。见[可观察的改道方法](references/curriculum-design.md#4-把-explorable-essay-的因果推进变成一个真正可改道的决定)和[实物对标笔记](../../docs/research/v4.3/bartosz-benchmark.md)。

同一个正确选项可能来自相反的规则。必要时让学生选出刚在用的理由，未答就标「理由未辨」，不凭选项判定先修已通过。只想看一步算例，是当下的阅读选择，不改自记进度、出口首答或下一次路线。

**规划首页不是控制台。** 先给一个可行动的下一站；长短预算可并排，详细分钟账、先修图、算例随后按需展开。学生提交后用一行原答代替一排灰按钮，保留跳过与原记录。用桌面和窄屏截图检查读者无需先研究图例就能开始，展开账本仍可独立验出总分钟。

### 体验优先的工具选择

路线图若原生语义列表不能清楚呈现决策关系，可采用 D3 或其他可访问图组件；图与可读列表必须共享同一 DAG、时长和推荐状态，锁版本，测试窄屏、键盘和失效退路。不能只为看起来复杂而上图。
