# 逆向课程设计与教学形式路由

## 1. 逆向设计四步法

1. **先写可验收目标（Outcomes）**：使用可观察动词（推导、识别反例、复现、诊断、构建），避免「了解」「熟悉」。
2. **再定证据与里程碑（Milestones）**：每个核心阶段至少绑定一个可核验的产出或独立验证（`independent` / `transfer` / `repro` / `project`）。
3. **组织模块与先修依赖（DAG）**：只保留**真正阻断理解**的硬先修边，避免把推荐阅读连成死板单链。
4. **分配周次与负荷**：按拓扑深度由浅入深排周，控制每周总学时不超过 `max_hours_per_week`，并在重推导或重实验模块后留出缓冲。

## 2. 按认知任务选择教学形式 Skill

| `form` 值 | 适用认知任务 | 推荐 Skill (`recommended_skill`) | 核心产出 |
| --- | --- | --- | --- |
| `courseware` | 建立几何/物理直觉、动态公式与模型联动 | `create-interactive-courseware` | 交互式数字课件 HTML |
| `explorable-article` | 单栏叙事渐进拆解机制、内联触发联动图文 | `explorable-articles` | Bartosz 式交互长文 HTML |
| `tutor-practice` | 诊断高频误解、最小反例纠偏与无提示迁移 | `socratic-tutor-practice` | 诊断题库 + 离线练习 HTML |
| `virtual-lab` | 预习预测、单变量控制实验、记录本与误差对照 | `virtual-lab-workbench` | 虚拟仿真实验台 HTML |
| `paper-repro` | 论文假设定位、实测对拍与超界反例验证 | `research-paper-repro` | `study.json` + 精读简报 HTML |
| `project` | 多知识点综合工程建模与 ADR 权衡 | `project-based-learning`（或自定义名称） | 验收脚本 + PBL 工作台 HTML |
| `exam-prep` | 考前计时模拟、题眼排雷与失分超时分诊 | `exam-prep-coach` | 模拟卷蓝图 + 复习分诊 HTML |

## 3. 避免「全能模板」陷阱

不要把所有模块都做成同一种课件，也不要在没有前置直觉的情况下直接安排论文复现或应试模考。典型微循环：

`explorable-article / courseware（建直觉） → virtual-lab（做受控实验） → tutor-practice（排误解与迁移） → paper-repro（验边界与反例） → project / exam-prep（综合应用与应试分诊）`
