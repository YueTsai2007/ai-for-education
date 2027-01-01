---
name: exam-prep-coach
description: 构建面向高校期末与专题复习的应试排雷与计时模拟考工作台（Exam Preparation）：严格校验分值蓝图（专题权重=100、题目合计匹配专题分值、步骤采分点=题分），提供「计时模拟考（隐藏题眼速查）」与「专题排雷/题眼速查」双模式，分离客观自动分与解答题按步自评分，并按失分与超时计算考前复习优先级，产出严格离线 CSP 单文件 HTML。不以单套模拟卷分数预测真实考场成绩。
---

# 应试复习与计时模拟

**适用**：需要从零识题、按范围备考、计时短卷或逐步核分。先选入口：从未学过，主动作是「从零起步」；已准备模拟考，主动作是「开始计时」。不要先递整卷给不认识符号的人，也不要在正式题旁泄露题眼。

## 按学生所处的步骤工作

1. **起步：一次一型。** 先说术语与读法，用小数表或具体解演示一个动作，再把题干条件连到第一步；换数让学生独答。看过资料、做过引导练习或查过题眼分别记录，不计作计时卷成绩。
2. **组卷：检查蓝图。** JSON 写明 `topics`、`items`、`method_cue`、`common_traps`、`rubric_steps`、`scope_note`。权重合计 100，各专题题分精确对应权重，各解答题的步骤分合计等于题分。验算题干、选项、题眼、解析和量规的动词：拿一个非退化输入，再拿区分相反说法的反例。
3. **计时：保护首答。** 模拟中隐藏题眼与陷阱；卷末保留交卷，起步、速查与提前交卷作为从属入口。到时或交卷冻结当时原稿及选择。选择／数值题客观自动分与步骤自评分分别报告；没有依据就留作未核。
4. **复盘：分数指路，不给误区下诊断。** 通用工作台按 `失分 + 2 × 超时题数` 排队。回到原稿指出缺步，再决定给算例还是换题独答。比如一道题分别漏验特解或齐次方向，应给不同运算与不同新题。新题首答独立封存；错填、退出、重开或撤销错因均不得改原卷。撤回缺步就关闭过时补练，但不抹历史首答。必要时路由辅导或课件，不默认传自由文本或整份核卷记录。[分诊协议](references/exam-triage-protocol.md) · [计分边界](references/scoring-and-boundaries.md)。

## 选择构建器

**一般专题工作台**（从仓库根运行）：

```bash
python3 skills/exam-prep-coach/scripts/exam_engine.py validate path/to/exam.json
python3 skills/exam-prep-coach/scripts/build_exam_studio.py path/to/exam.json out/exam.html
```

**限时可打印短卷**：[四章样源](examples/four-chapter-evidence-exam.json)及[生成器](scripts/build_evidence_exam.py)仅适配该定版四短四过程，不是任意题量排版器。30 分钟是卷面预算；40 原始分由客观 12 分和自评 28 分组成，四章各占 25%。两节起步微课和 19 个节级回查锚点，不等于已教会 19 节。[实例与验收](references/evidence-paper.md)。

```bash
python skills/exam-prep-coach/scripts/build_evidence_exam.py skills/exam-prep-coach/examples/four-chapter-evidence-exam.json examples/evidence-exam-30.html
python skills/exam-prep-coach/tests/test_evidence_exam.py
```

若 H5P 等题型组件或 KaTeX 能改善体验，可采用；呈现、首答、计时和计分分开，注明网络、许可及离线退路，不默认上传学习记录。

## 交付前做一次真模拟

- 在交付 HTML 看剩余时间真实减少，作答、交卷、自核、检查交接摘要；不能用按钮变色代替计时验证。
- 用两份同分却漏不同步骤的答卷走两条补练；检查错误、空提交、撤回缺步后原答／原分不变；仅打开算例、退出不算失败。
- 在 320 px 和桌面实看首屏、最长公式及交卷报告，键盘可展开工具，最后一项可读且整页不横滚。空白学生卷打印不含答案或已填值。套卷分和超时排序不预测真实考场成绩。

试卷插图只呈现作答条件，不预解核心判断。窄屏与纸面逐题核对行列关系，错因提示留到首答之后。见 references/evidence-paper.md。

**当前视觉方向：** 学生在题干处读数、看数学结构、写步骤；避免各题边上同时展示分数、技巧和多种提示。计时与来源说明退居次要位置，讲评只在原题旁显示有关的证据图或解释。试卷不强行套用长文的交互。
