# 实验设计与控制变量协议

## 标准五步实验流程

1. **Pre-lab 预习预测**：先要求学生写下或选择对关键现象的判断（例如：“谐振时电感两端电压有效值会低于、等于还是高于电源电压 5 V？”）。
2. **明确变量角色**：在 JSON 中显式区分 `independent`（自变量，如频率 $f$）、`control`（控制变量，如 $R, L, C$）与 `measured`（观测量，如 $I, \phi, V_R, V_L, V_C$）。
3. **跨关键点采样**：扫描实验至少同时覆盖关键特征点左侧与右侧（例如 RLC 谐振必须同时有 $f < f_0$ 与 $f > f_0$ 的样本）。
4. **先实测散点，再叠理论曲线**：记录至少 3 组样本前保持「叠加理论曲线」禁用，避免学生把理论曲线当成自己测出来的结果。
5. **自动混淆审计**：若同一组记录中本应保持不变的控制变量发生变化（如中途调了 $R$），审计面板直接标记为 `confounded`，提醒重新分组记录。

## 噪声与自动扫频标注

- 可选 `1.5%` 确定性伪随机示值抖动仅用于体验测量误差，不代表真实仪器的统计噪声分布。
- 提供「自动参考扫描」按钮时必须显式在行备注中标为 `auto`，与学生手动记录区分开。

## 插件化与声明式覆盖规则

- `bench_script`（安全相对路径 `.js`）：实现 `window.VIRTUAL_LAB_BENCH.solve(params)` 与 `mountApparatus(container, api)`，可选实现 `formatSummary(trials, refSol, task)`。
- `model_script`（可选安全相对路径 `.py`）：接收 JSON 参数并输出求解 JSON，供 `lab_verifier.py solve` 与 `audit_notebook` 使用（限时 15s）。
- `tasks[*].coverage_checks` 支持 `straddle_value`（跨参考值两侧）、`span_at_least`（自变量跨度下限）与 `any_gt`（至少一个样本超过阈值/参考键）。

