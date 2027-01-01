# 计时模拟与复习分诊协议

## 1. 试卷蓝图约束

- `topics[]` 的 `weight` 之和必须恰好为 `100`；
- `items[]` 必须精确匹配各专题权重（每个专题下所有题目 `points` 之和 `== topic.weight`）；
- `rubric_steps` 类型的解答题，其各采分步骤 `points` 之和必须恰好等于该题满分；
- 每道题必须填写 `method_cue`（识别题眼后先想哪条工具）、非空 `common_traps[]`（高频扣分坑）以及 `target_minutes > 0`。

## 2. 失分与超时双因子排序

交卷后对每个专题计算：

`priority_score = lost_points + 2.0 × overrun_count`

其中 `lost_points` 为未获得的分值，`overrun_count` 为作答耗时超过 `target_minutes` 的题目数量。同时鼓励学生勾选每道错题的错因标签（`概念混淆` / `符号粗心` / `漏看条件` / `时间不足`），针对 `概念混淆` 优先建议回到 `socratic-tutor-practice` 做最小反例排雷。
