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

### 可选的证据优先版式
`interactive_lab.layout = "evidence-first"` 配合同目录受信插件，仍用原构建命令，不能跳过阈值验证。此版式只接收同一脚本生成的共享数据集。脚本 JSON 新增 `evidence` 对象：`summary_labels` 和矩形 `summary` 为无脚本/打印摘要；`csv` 为原精度 UTF-8 / LF，`manifest.sha256_csv_utf8_lf` 与 `manifest.sha256_script` 在构建时核对。用 `manifest.interpreter`、`manifest.csv_command` 说明环境与重算命令。CSV 必须为有唯一表头的矩形数据表。若另列用于绘图的 `columns` / `records`，两者必须与 CSV 的表头、行序和原精度数据逐单元相符；可选的 `manifest.csv_data_rows` 也会核对。可按摘要的行列形状提供 `summary_metric_keys`，用指标名把摘要格绑定到实跑指标；条件标签填 `null`。其余仪表字段由案例自定义；该布局的插件从 `DATA.evidence` 读冻结数据。页面附运行清单、脚本和验收配置。普通插件与通用轨迹布局不要求新字段。

可选 `interactive_lab.publication` 用同目录受限相对路径 `file`、`output_file` 与对应 `sha256`、`output_sha256` 引用真实发布时的原始清单/完整输出。清单另含规范 UTF-8 JSON 全输出摘要（排序键、无额外空白、禁止 NaN）。公开页面以封存的完整输出作为唯一展示数据来源；当前脚本必须重新实际执行、独立校验阈值、CSV 与原精度 JSON 的逐格一致性。比较各自数据完整性后，所有参数/整数/字符串、结构必须一致（当前解释器与各自 CSV 散列除外），本归一化幅度案例中全部浮点字段最大绝对偏差不超过 5e-13。不是舍入比较，更不许自动更新发布数据；CLI 明示当前执行环境、精确重放或容差结果、差异数、最大差值、当前 CSV 散列。`--exact-publication` 要求原始数值与 CSV 精确重放，CPU、libm 的末位差异也会拒绝。新发布需重新实跑、审阅，普通构建不写封存。散列用于完整性检查，不是作者签名。其他数值尺度或求和策略的案例须另定经论证的误差标准，不应盲用此案例的绝对阈值。

逐点交叉检验：下载表，先不看图，自己按组、未舍入的参考值与重建值重算残差和 RMSE；再改变一个机制，确认输入、标签、图形、聚合读数一致。刻意换错候选频率、把主实验绑到反例、缩放坐标不换数据、用四位小数画图点计算微小差值，逐项寻找哪条证据会反驳它。轴缩放本身不应改变读数。不把有限个点的误差单调外推给任意窗宽。对于原作者实现、不可控观测或只有图片的论文，分别报告缺失材料或归因不确定。

### 常规简报的最小接口

在 `study.json` 连结主张、实验 ID 和理解题，按需指定 `scope_labels`。运行脚本的 stdout JSON 提供数值和轨迹，规则 `match`／`bound_lt`／`bound_gt` 逐项检查。可选受信本地相对路径 `interactive_lab.widget_script` 实现 `window.PAPER_LAB_MOUNT(root, DATA)`；缺省从 `traces` 画多序列 SVG。普通轨迹和 Polyak 插件仍可使用此入口，无需套用证据对页布局。
