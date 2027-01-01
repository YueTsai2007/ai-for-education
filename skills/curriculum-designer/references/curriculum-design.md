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
| `tutor-practice` | 诊断高频误解、最小反例纠偏与无提示迁移 | `socratic-tutor-practice` | 诊断题库 + 离线练习 HTML |
| `paper-repro` | 论文假设定位、实测对拍与超界反例验证 | `research-paper-repro` | `study.json` + 精读简报 HTML |
| `project` | 多知识点综合建模与开放问题报告 | `custom-project`（或自定义工程模板） | 可复现代码与技术短报告 |

## 3. 避免「全能模板」陷阱

不要把所有模块都做成同一种课件，也不要在没有前置直觉的情况下直接安排论文复现或诊断考核。典型微循环：

`courseware（建直觉） → tutor-practice（排误解与迁移） → paper-repro（验边界与反例） → project（独立迁移）`
