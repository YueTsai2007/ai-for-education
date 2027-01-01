# 校验规则与诚实边界

## 自动校验覆盖（`validate_curriculum.py`）

- **结构与唯一性**：`schema == 1`；`outcomes`、`modules`、`milestones` 均非空且 ID 各自唯一。
- **DAG 无环与悬空引用**：检查所有 `prerequisites` 存在且无自环，并用 Kahn 拓扑排序生成层级 `layers`。
- **周次先修一致性**：若模块 `B` 依赖 `A`，则必须满足 `week(A) <= week(B)`。
- **学时预算与周上限**：所有模块 `estimated_hours` 之和 `<= total_hours_budget`；任意一周合计 `<= max_hours_per_week`。
- **目标覆盖度**：每个 `outcome` 至少被 1 个模块覆盖；模块不能引用不存在的 `outcome` ID。
- **教学形式路由合法性**：`form` 仅允许 `courseware` / `tutor-practice` / `paper-repro` / `project`，且对应推荐 Skill 必须匹配（`project` 允许自定义名称但不可为空）。
- **里程碑完整性**：每个里程碑必须引用有效 `module_ids` 并说明可验收标准 `criteria`。

## 明确不保证的内容（边界）

- 自动校验通过仅说明**结构自洽、无循环依赖、未超排期预算**。
- 它**不验证**：学时估算对具体学习者是否真实准确、难度跃迁是否平缓、先修关系是否符合学科共识，或按该路线学习后一定达成 mastery。
- 实际开课或自学前应结合学习者前测结果动态压缩或补足先修模块。
