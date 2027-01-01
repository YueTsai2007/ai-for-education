---
name: research-paper-repro
description: 面向高校学生与研究者精读科研论文，建立「问题与假设→符号词典与推导定位→最小可运行复现→超界反例实验→未复现缺口声明」工作流，校验实测数值与论文预期对拍，并生成可离线打开的交互式精读简报 HTML。适用于算法/物理/工程论文精读与复现核验；不把合成演示冒充真实运行结果。
---

# 论文精读与最小可运行复现

**先分清任务**：重跑作者程序、独立重实现、只解释定理，是三种不同的交付。用本 Skill 验证一项主张的适用条件；只做摘要翻译不必启动复现工作流。若缺作者程序、原始数据或算力，标 `gap` 并说明原因，不拿合成曲线冒充原作者结果。

## 建立一条可回查的证据链

1. **定位主张**：给论文元数据、问题与假设、符号及单位，记录章节／公式号 `paper_locator`。把原文、有限示例推论、事先确定的验收界和实际结果分开。见[精读与分镜](references/reading-protocol.md)。
2. **设计反例**：若两种机制都可能解释眼前现象，做只改一项因素的成对比较，固定输入、网格、单位和分母。至少一个可运行实验打破关键假设；不可控观测不强做因果推断，保留反对预期的结果。
3. **实跑并归类**：脚本向 stdout 输出结构化 JSON 指标与轨迹。`reproduced` 须经 `verify_repro.py` 真实执行、核对脚本指纹和数值；正常 `experiment` 与越界 `counterexample` 不互借证据，旧数据不要盲补字段。散列只是版本完整性，不保证科学结论。规范见[验证、容差与证据类型](references/repro-verification.md)。
4. **让学生能复核**：为读数提供同条件、同参考列的原始表行，提供参数、命令、版本与未验证项，再设理解题。首屏先看一项可辨认的观察；常规阅读、缩放、查看封存数据都不称为执行计算。

## 构建与按需工具

从仓库根目录运行。构建须先通过验证；数值不符、缺反例或插件路径越界均不能通过。

```sh
python3 skills/research-paper-repro/scripts/verify_repro.py skills/research-paper-repro/examples/nyquist_sampling/study.json
python3 skills/research-paper-repro/scripts/build_reading_brief.py skills/research-paper-repro/examples/nyquist_sampling/study.json /tmp/brief.html
```

简单曲线用内置多序列 SVG。需交互计算可选 JupyterLite 或科学计算库，锁解释器、内核、包与输入；提供无服务读数但不冒称已实跑。图表插件与封存输出约定见[验证指南](references/repro-verification.md)。

## 代表作与拒收条件

[采样与截断](examples/nyquist_evidence/README.md)从相同离散点开始，分别改变两个条件，看哪次观察能区分解释。原理、原始表行和本例推论不能指向同一条泛泛引用。小残差可放大但要标比例，换图不换数。

跑[通用精读测试](tests/test_paper_repro.py)和[采样证据测试](tests/test_nyquist_evidence.py)。换组后用键盘回查对应行；对“增大窗口总更准”，用同输入、同参考但误差上升的数值反驳。没有实测、数据来自另一面板、把查看快照写成“重现原实验”，都要退回。

选图前先比较两种不同的证据组织方式，写明弃案的教学代价；正文先提出要观察的问题，再把交互当作带图注的教材插图。见 [证据构图约定](references/reading-protocol.md)。

**当前视觉方向：** 从一句具体研究问题进入同一图上的当前数据与候选模型，正文指出观察对象、图后给出限定结论。样点表与真值可回查，无脚本仍能读数；复核全表和下载按需出现，不用数据大屏代替论文论证。
