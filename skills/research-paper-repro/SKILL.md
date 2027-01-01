---
name: research-paper-repro
description: 面向高校学生与研究者精读科研论文，建立「问题与假设→符号词典与推导定位→最小可运行复现→超界反例实验→未复现缺口声明」工作流，校验实测数值与论文预期对拍，并生成可离线打开的交互式精读简报 HTML。适用于算法/物理/工程论文精读与复现核验；不把合成演示冒充真实运行结果。
---

# 科研论文精读与最小可运行复现

## 目标与原则

精读论文不是把摘要翻译一遍，而是让读者**亲自验证哪条核心结论在什么假设下成立、越过哪个边界会失效，以及哪些结论尚未复现**。

- **真运行对拍**：所有标为 `reproduced` 的主张必须关联真实可执行脚本，由 `verify_repro.py` 实际运行并核对 SHA-256 与数值指标（`match` / `bound_lt` / `bound_gt`）。
- **必须有反例**：至少包含 1 个打破论文关键假设的可运行反例实验（如超出稳定步长上界导致发散）。
- **诚实标缺口**：受算力、数据或范围限制未复现的部分标为 `gap` 并说明原因，严禁以示意图或估算值冒充实验结果。

详规见 [精读五步法](references/reading-protocol.md) 与 [复现验证与边界](references/repro-verification.md)。

## 工作流程

1. 梳理论文元数据、核心假设、符号词典（单位与含义）与关键公式（记录 `paper_locator` 章节/公式号）。
2. 编写零依赖（或明确标注环境依赖）的最小复现脚本（例如 `repro.py`），向 stdout 输出结构化 JSON，包含正常收敛与超界反例指标及绘图轨迹。
3. 编写 `study.json`，把每条核心主张连接到实验 ID 或标为 `gap`，配批判性理解自测题；可选配置 `scope_labels` 与本地相对路径插件 `interactive_lab.widget_script`（实现 `window.PAPER_LAB_MOUNT(root, DATA)`）。若未提供自定义插件，构建器会自动复用内置多曲线 SVG 轨迹对比图（读取 `traces`）。
4. 运行复现校验与简报构建：
   ```bash
   python3 skills/research-paper-repro/scripts/verify_repro.py path/to/study.json
   python3 skills/research-paper-repro/scripts/build_reading_brief.py path/to/study.json out/brief.html
   ```
   `build_reading_brief.py` 会强制先运行 `verify_repro.py`；任意数值对拍失败、缺少反例或插件路径越界将拒绝构建。

## 复现证据类型

`reproduced` 主张默认使用 `evidence_kind: "experiment"`，其 `experiments` 只能引用正常实验。描述越界失效的主张必须显式设置 `evidence_kind: "counterexample"`，仅引用 `counterexamples` 中的 ID。旧数据若引用反例，需先确认主张描述的是失效现象，再补上该字段。两类证据分开记录，结论与数值是否相符仍需审阅。

## 当“看起来重合”不足以回答问题

先分清请求的是**重跑作者程序**、**独立实现**还是**只解释定理**。没有作者程序或原始数据，不能用新的合成曲线冒充逐点复现。把“原文位置 → 本例推论 → 预设验收界 → 本次实测”拆开写。脚本指纹标识文件版本，不证明结论正确。

- 两种机制都可能解释同一现象时，先找能区分它们的观测，再设计只改一个因素的成对比较。固定输入、评价网格、误差单位与分母。小残差用明示比例的局部图，不改算数；保留不支持猜想的条件。
- 给读者可重算的逐点值、参数、命令、版本、指纹及未验证项。预先算好的轨迹叫“查看快照”，不要把拖动读数称为“重新运行实验”。不能操控的观测研究不要强行得出单因素因果结论。
- [采样与截断独立精读](examples/nyquist_evidence/README.md)以相同离散点开场，随后连接双干预、读数与核验底稿。旧版通用轨迹与 Polyak 插件仍按原接口构建。
