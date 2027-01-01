---
name: socratic-tutor-practice
description: 面向已有初步学习材料或核心概念的自学者，设计误区诊断题库、苏格拉底式渐进支架辅导、自适应选题调度和条件变换后的无提示迁移验证，并生成可离线打开的自适应练习 HTML。适用于查漏补缺、错因定位和练习巩固；不替代整本交互数字教材制作。
---

# 误区诊断辅导与自适应练习

## 目标与边界

本技能解决“学生做错或听完觉得懂了，但不知道卡在哪个具体误区、换个条件又不会”的问题。核心产出是**可校验的结构化诊断题库（JSON）**和**单文件离线自适应练习 HTML**。

- **做**：先探查初始判断 → 定位具体误区（而非只说“错误”）→ 推送针对该误区的最小区分反例 → 提供不提前泄题的渐进提示 → 在改变关键条件且无提示下做迁移检验。
- **不做**：不替代 `create-interactive-courseware` 的整章讲解与科学可视化教材；绝不把提示下做对、反复刷同一题或点击次数称为“已经掌握”。

## 六种会话证据状态

| 状态 | 含义 | 可否宣称“独立迁移” |
|---|---|---|
| `untested` | 尚未作答 | 否 |
| `insufficient` | 有作答但证据不足以判断错因或独立表现 | 否 |
| `misconception_active` | 已命中某误区且尚未通过无提示对应反例纠正 | 否 |
| `guided_only` | 答对但使用了提示 | 否 |
| `independent_verified` | 无提示答对诊断或反例题，但尚未通过改条件迁移题 | 否 |
| `transfer_verified` | 独立通过诊断或对应纠偏后，首次无提示答对变式，无活跃误区 | 仅限本题库范围 |

详规见 [诊断与支架协议](references/diagnostic-protocol.md) 与 [证据边界声明](references/evidence-boundaries.md)。

## 工作流程

1. **列概念与先修依赖（DAG）**：每个概念写清前置依赖、容易混淆的误区（`misconceptions`），避免循环依赖。
2. **编写三类题**：为每个概念至少配诊断题（`diagnostic`）、针对误区的反例纠偏题（`remediation`，标 `targets_misconception`）与改变关键条件的迁移题（`transfer`，写明 `changed_condition` 与 `why_transfer`）。
   - 选择题正确选项位置必须打散（不能全在 A），每个错误选项绑定具体 `misconception` 与针对性反馈。
   - 数值题配置容差与方向性/符号反转诊断规则（`sign_flip` / `lt` / `gt` / `near`）。
   - 每题备好至少 2 条渐进提示（迁移时不显示），第 1 条不得直接泄露正确选项或精确答案。每个概念准备备用诊断和迁移题，改变表面条件并保持待测原理不变。
3. **运行校验器**：
   ```bash
   python3 skills/socratic-tutor-practice/scripts/diagnostic_engine.py validate path/to/bank.json
   ```
4. **模拟或生成离线练习 HTML**：
   ```bash
   python3 skills/socratic-tutor-practice/scripts/diagnostic_engine.py simulate path/to/bank.json path/to/attempts.json
   python3 skills/socratic-tutor-practice/scripts/build_practice.py path/to/bank.json out/practice.html
   ```
5. **验收**：按 `tests/test_tutor_practice.py` 的标准验证题库合法性、调度逻辑、负对照拦截以及多视口离线浏览器渲染。
