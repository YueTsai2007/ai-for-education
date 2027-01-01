---
name: socratic-tutor-practice
description: 面向零基础或已有初步概念的自学者，设计误区诊断题库、苏格拉底式渐进支架辅导、自适应选题调度和条件变换后的无提示迁移验证，并生成可离线打开的自适应练习 HTML。适用于查漏补缺、错因定位和练习巩固；不替代整本交互数字教材制作。
---

# 误区诊断辅导与自适应练习

**适用**：学生想学第一步、弄清一句话或检验自己是否会做变式。要整章系统教材，改用 `create-interactive-courseware`。交付可以是一轮短对话，也可以是结构化题库与单文件离线练习；不要为了调用题库而强迫查定义的人先答题。

## 先选入口

| 学生此时需要什么 | 第一件事 |
|---|---|
| 从零起步 | 一次教一个符号、一幅动作示意、一个识题词和一道小练习。例：把 (2,1) 读成“右 2、上 1”，算三倍位移，再比较重复方向是否增加秩。记为**教学后表现**。 |
| 查定义或卡在某一句 | 直接答。先定位原句，问要看图还是算例，用同一个对象重讲；只选中短语不提前展示答案。求助、跳过、退出都不是失败。 |
| 已有基础，想检验 | 未看题者可直接首答。先收判断，再要一个能区分猜测与理解的见证；暂时区分不开就记证据不足。 |

## 设计一轮辅导

1. **找岔路。** 写出同一回答背后的两种可能理由，设计一个最小区分反例。题库按无环先修排列，每个错项绑定误区与反馈，未匹配的数值错答不猜错因。
2. **给恰好的帮助。** 提示先指对象，后给步骤；不泄答案。原答、用过的帮助和订正分别留痕。两个出口即使最终都答对，也可一个推荐再找方向，另一个推荐升一维。记录只在适用题库／会话内解释。
3. **撤去支架。** 改变关键条件，收未见过的新题首答及依据。原题辅助答对不能追记为独立，异题通过不能证明长期掌握。判定前读[六种证据状态与隐私边界](references/evidence-boundaries.md)；写题、备用题与调度细则见[诊断协议](references/diagnostic-protocol.md)。

## 制作与按需参考

以下命令从仓库根目录执行。通用模式用[跨学科题库](examples/cross_discipline_bank.json)：

```sh
python3 skills/socratic-tutor-practice/scripts/diagnostic_engine.py validate skills/socratic-tutor-practice/examples/cross_discipline_bank.json
python3 skills/socratic-tutor-practice/scripts/build_practice.py skills/socratic-tutor-practice/examples/cross_discipline_bank.json /tmp/practice.html
```

需要回放尝试时，另用 `diagnostic_engine.py simulate BANK.json ATTEMPTS.json`。[向量证人](references/witness-case.md)适合精确核对“这个向量是否属于两边”，不按标准答案字符串判分；其[专用数据](examples/rank-witness-bank.json)不是通用题库：

```sh
python3 skills/socratic-tutor-practice/scripts/build_witness_dialogue.py skills/socratic-tutor-practice/examples/rank-witness-bank.json /tmp/vector-witness.html
```

## 交付前验收

- 首屏只保留一个建议动作，查词、替代入口、详细回执按需展开。不同表示必须指向同一点；可用几何／数学组件改善解释，锁版本，并提供键盘、文字读数及无提示出口。
- 跑[通用题库测试](tests/test_tutor_practice.py)与[见证对话测试](tests/test_witness_dialogue.py)。在 320px 用键盘走完「只查后退出、先提示再答、异题独答」；三条不能变成同一份通过记录。样片只细教向量、线性组合和秩，不认证整章速成。

起步页是一页能独立读懂的讲义，不是启动菜单：把一个与诊断题不同的小例作为正文插图，再请学生选证人；核实插图未透露诊断原题的证据。

先对比两种教法：保留同一张直观图贯穿全程，还是只在起步时画图、换题时撤去？若图中已经标出独立题的答案，选后者；用不同数字或方向重画。失败干预只问一个可执行的问题，再给相应输入，不把整段推导塞进题头。

**当前视觉方向：** 像概念图解一样先摆出同一对象的一次变化，再在问题发生的位置画清证据图，控制就地且普通。使用真实等比例坐标、可读数学和一个主任务；展开细节与独立作答状态必须区分。
