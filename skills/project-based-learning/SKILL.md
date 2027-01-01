---
name: project-based-learning
description: 构建面向大学工程与编程实践的项目驱动学习（Project-based Learning）工作台：定义真实约束与里程碑 DAG、记录架构权衡（ADR）、内置可执行验收脚本强制对比 Starter（基线可过但核心失败）与 Reference（全部通过）确保题目非平凡，并严格分离「自动测试核验分」与「文档自评分」，输出严格离线 CSP 单文件 HTML。不把合成基准测试通过冒充真实产线部署验证。
---

# 项目驱动学习工作台（Project-based Learning）

## 核心原则

好的工程项目不能只丢给学生一段需求文档，也不能把参考答案做成无脑模板：

- **非平凡起点验证**：`validate_project.py` 会真正运行 `acceptance.py` 检查两份代码：`starter.py` 必须通过至少 1 项基线检查（证明接口可运行）并至少失败 1 项核心检查（证明确实存在待解决工程难点）；`reference_solution.py` 必须 100% 通过。
- **架构权衡记录（ADR）**：每项关键设计决策至少列出 2 个真实备选方案及其代价，让学生学会解释「为什么不用更简单的做法」。
- **严格分离评分证据**：总权重必须为 100 分，其中 `automated` 评分项必须绑定真实的验收 check ID，`self_reported` 评分项显式标注为文档自评，绝不混算成客观总分。

详规见 [项目架构与 ADR 规范](references/pbl-architecture.md) 与 [评分量规与边界](references/rubric-and-boundaries.md)。

## 工作流程

1. 编写 `starter.py`、`reference_solution.py`、可执行验收脚本 `acceptance.py` 与项目描述 `project.json`；可选通过 `sandbox.widget_script`（实现 `window.PBL_SANDBOX_MOUNT(root, DATA)`）挂载领域专属交互沙盒。未提供插件时构建器会自动绘制通用的 Starter vs Reference 验收通过对比图。
2. 运行项目校验与工作台构建：
   ```bash
   python3 skills/project-based-learning/scripts/validate_project.py path/to/project.json
   python3 skills/project-based-learning/scripts/build_pbl_studio.py path/to/project.json out/pbl.html
   ```
   `build_pbl_studio.py` 会强制先运行 `validate_project(..., run_code=True)`；里程碑成环、权重不为 100、路径越界或基线/参考解不符合非平凡校验时拒绝构建。
