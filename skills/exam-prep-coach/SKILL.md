---
name: exam-prep-coach
description: 构建面向高校期末与专题复习的应试排雷与计时模拟考工作台（Exam Preparation）：严格校验分值蓝图（专题权重=100、题目合计匹配专题分值、步骤采分点=题分），提供「计时模拟考（隐藏题眼速查）」与「专题排雷/题眼速查」双模式，分离客观自动分与解答题按步自评分，并按失分与超时计算考前复习优先级，产出严格离线 CSP 单文件 HTML。不以单套模拟卷分数预测真实考场成绩。
---

# 期末与专题应试复习工作台（Exam Preparation）

## 先分入口，再限时

完全没学过时，**不要先发整卷或给一串缩写**。第一屏让人任选「从零起步」和「已学过，直接做」。把新手要做的第一件事缩到能动笔：①给术语、符号和读法；②用小数表或两三个具体解示范；③把一个题干词连到一个选法；④换数字，让学生只写一个量，答后解释，错了回到对应一步。每次一型，不以速通暗示速成全部。

本样片的两条实做入口是「矩阵行、列与乘法配边」和「从一个解到自由参数」。四章识题地图再指到行列式的变换、秩与解的个数、实对称二次型的定性等 19 个节级回查点；**地图不是已教完 19 节**。学过者可不打开任何学习入口直接作答；初学者看过的教学、练习与速查分别留痕，不计入 40 分。30 分钟是卷面预算，不是从零掌握时间。

## 核心原则

高效备考不是刷一套“做完只给个总分”的 PDF，而是**按蓝图限时模拟 → 抓出高频失分陷阱 → 按步采分与错因归类 → 排出考前复习优先级**：

- **蓝图强校验**：`exam_engine.py` 强制核对各专题权重之和 = 100、每专题题目原始分之和精确等于总分乘该专题的权重百分比、解答题步骤采分点之和精确等于该题满分。
- **模拟考隐藏提示**：处于「计时模拟考」模式时隐藏题眼速查与易错陷阱列表，避免假装会做；切换至「专题排雷与题眼速查」或交卷后展开复盘。
- **客观分与自评分严格分离**：选择题/数值填空自动判分；多步解答题以分步量规自检并单独统计「按步自评分」，不混入客观自动得分。
- **失分 + 超时双因子分诊**：交卷后按 `priority_score = 失分 + 2 × 超时题数` 对专题排序，并把薄弱项路由回 `socratic-tutor-practice` 或 `create-interactive-courseware`。

详规见 [模拟分诊协议](references/exam-triage-protocol.md) 与 [计分规则与诚实边界](references/scoring-and-boundaries.md)。

## 工作流程

1. 编写专题试卷蓝图 JSON（含 `topics`、`items`、`method_cue`、`common_traps`、`rubric_steps`、`scope_note`）。
2. 运行校验与工作台构建：
   ```bash
   python3 skills/exam-prep-coach/scripts/exam_engine.py validate path/to/exam.json
   python3 skills/exam-prep-coach/scripts/build_exam_studio.py path/to/exam.json out/exam.html
   ```

3. **验算术语，不只核答案**：把题干、选项、题眼、解析和量规中的关键动词还原成实际运算；选一个最简单的非退化输入代入。刻意再选一个会区分相反说法的反例。数值答案正确，不代表文字解释正确。
4. **在交付的 HTML 上真做一遍**：启动倒计时，观察剩余时间确实减少（显示“45 分钟”或按钮变色不算）；作答、交卷、按步自评、打开交接结果。另在 **320 CSS 像素**宽度打开排雷模式的最长公式，再交卷并展开报告，检查公式/表格的最后一项可读且整页不横向滚动。逐态验收方法见[模拟分诊协议](references/exam-triage-protocol.md)。

## 证据优先的短卷（可直接重建）

若目标是“给我一份能打印、限时、交卷后知道具体哪一步要补的卷子”，使用[四章 30 分钟样卷源](examples/four-chapter-evidence-exam.json)和[证据卷生成器](scripts/build_evidence_exam.py)，而非把专题排行榜直接当诊断。40 **原始分**不是 40%：4 章各占 25%，即各 10 分；客观 12 分与自评 28 分分别报告。

```bash
python skills/exam-prep-coach/scripts/build_evidence_exam.py skills/exam-prep-coach/examples/four-chapter-evidence-exam.json examples/evidence-exam-30.html
python skills/exam-prep-coach/tests/test_evidence_exam.py
```

这是一份定版的“4 道短答＋4 道过程”样片，不是任意题数的通用排版器。题前不揭方法；交卷先冻结当时的数值、选项与原稿，允许调整的只是自评。每个采分点交“能从原稿指出的证据”，缺哪条就发对应补做动作。单项错答或答得慢，都不是已定位认知错误。见[分步核分的实例、来源与验收界限](references/evidence-paper.md)。
