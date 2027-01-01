---
name: curriculum-designer
description: 面向大学课程与个人自学路径做逆向课程设计：校验先修知识有向无环图（DAG）、周学时上限与学习目标覆盖度，按认知任务把每个模块路由至合适的教学形式 Skill（交互课件 / 误区诊断辅导 / 论文精读复现 / 综合项目），并生成可离线打开的交互式学习路线图 HTML。适用于多模块路线规划与总复习编排；不把排期模板冒充经实证验证的学习时长或掌握率。
---

# 课程路线设计

**适用**：为多模块学习或限时总复习安排先修、时间和下一步；不是把每种教学形式用一遍。先确定学生最后要独立交付什么，再倒推完成它真正需要的模块。

## 先选路线形态

- **学期／多周**：用目标、里程碑和先修 DAG 排周次，验证每周上限、总预算与目标覆盖。
- **限时复习**：长短两条路径共享独立出口，说明多出的时间用于补哪条证据。不把双线样例硬套为学期计划。
- **单个概念的直接讲解**：不必先做一张路线图，请对应教学形式直接完成。

## 编排与构建

1. 定学习者起点、限制、`total_hours_budget` 与 `max_hours_per_week`；写可检验的 `outcomes`、要求独立产物的 `milestones`、有 `prerequisites` 的 `modules`。
2. 为每个模块选**一种有理由的主要形式**。先修只连接真正阻塞下一步的能力；用[逆向设计与形式路由](references/curriculum-design.md)处理复杂权衡。

   | 要解决的问题 | schema 的形式 → 对应 Skill |
   |---|---|
   | 概念演示／连续论证 | `courseware` → create-interactive-courseware；`explorable-article` → explorable-articles |
   | 误解与迁移／计时与采分 | `tutor-practice` → socratic-tutor-practice；`exam-prep` → exam-prep-coach |
   | 预测与测量／文献复现 | `virtual-lab` → virtual-lab-workbench；`paper-repro` → research-paper-repro |
   | 开放交付 | `project` → project-based-learning，或明确标注的非空项目工作流 |
3. 首页给出一个可行动的**下一站及理由**；详细分钟账、先修图、算例按需展开。相同选项可能来自相反理由，未给理由标「理由未辨」，不推断已掌握。看算例不改首答。若 D3 等能改善依赖图，可采用，但可读列表和图必须共用 DAG、预算及状态，锁版本并保留无脚本退路。
4. 在仓库根运行校验与离线构建：

   ```bash
   python3 skills/curriculum-designer/scripts/validate_curriculum.py validate path/to/curriculum.json
   python3 skills/curriculum-designer/scripts/build_roadmap.py path/to/curriculum.json out/roadmap.html
   ```

## 代表作：同样 30 分钟，为何要换站？

[限时复习实物](../../examples/linalg-review-routes.html)用一个真阻塞和另一种表示分诊。[双线源](examples/review-routes/routes.json)沿用 schema 1，[专项构建器](examples/review-routes/build.py)另查逐路径分钟、重复站、硬先修和共用出口。[实物对标](../../docs/research/v4.3/bartosz-benchmark.md)说明“为什么绕行”，不是模仿外观。

独立安装不需要上述仓库级成品或对标文档。从本 Skill 目录运行 `python3 examples/review-routes/build.py linalg-review-routes.html`，即可直接打开生成的本地样例。

## 验收：路线能被推翻吗？

故意加入悬空先修、环、周次倒置、超负荷或未覆盖目标，构建应拒绝；见[校验规则](references/validation-and-boundaries.md)。同一预算下分别模拟答对、答错、支援后恢复与理由未辨；保留原答，只在证据支持时换下一站。桌面、窄屏、键盘及禁脚本核对下一站和总分钟。明确哪些先修尚未检查：排期是估算，不是实测学习速度或掌握率。

编辑每幕前，请参照 [复习路线的三案取舍](references/curriculum-design.md#编者工作样例复习路线为什么做成书里的习题页)，把下一站写成能立即动笔的任务。

**当前视觉方向：** 先让学习者面对真实的小问题；同一选项的不同理由改变下一站。预算、总表、选择记录只辅助读者做这一决定，错因图紧邻相关短解释。借互动长文的论证节奏，不把规划变成卡片式课程列表。
