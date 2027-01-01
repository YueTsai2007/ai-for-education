# 复现验证与证据边界

## 三类信息严格分离

- **原文声明（Claimed）**：作者在指定位置给出的理论值、复杂度或收敛边界。
- **独立数值复现（Reproduced）**：由本地脚本实际运行产出、通过 SHA-256 绑定且满足 `match` / `bound_lt` / `bound_gt` 断言的指标。
- **未复现缺口（Gap）**：本次精读没有运行验证的部分，必须写清 `gap_reason`。

## 安全与可靠性约束

- `verify_repro.py` 仅允许执行位于 `study.json` 所在目录（或其子目录）内的相对路径脚本；可选前端插件 `interactive_lab.widget_script` 同样强制拒绝绝对路径与 `..` 路径穿越。
- 只运行可信本地复现脚本，单次执行设 15 秒超时。
- 所有数值对拍只能验证对应玩具模型和参数点，不能自动证明论文全文无误。

## 复现证据类型

`reproduced` 主张默认使用 `evidence_kind: "experiment"`，其 `experiments` 只能引用正常实验。描述越界失效的主张必须显式设置 `evidence_kind: "counterexample"`，仅引用 `counterexamples` 中的 ID。旧数据若引用反例，需先确认主张描述的是失效现象，再补上该字段。两类证据分开记录，结论与数值是否相符仍需审阅。
