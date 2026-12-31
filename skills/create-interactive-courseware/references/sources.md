# 设计参考与复用边界

以下链接是教学设计及实现思路的来源。研究对象、测量时间、学科和任务会限制外推。组件依据本项目接口编写，未嵌入下列教学项目的运行时代码或题库。使用可选 Reveal.js 时额外内嵌本地发行包及其许可证。

## 研究如何改变设计

- [IES 教学与学习时间组织指南](https://ies.ed.gov/ncee/wwc/PracticeGuide/1) 提醒交替安排完整例题与学生解题。先写独立题，再决定要保留哪些示范。
- [Yang 等，课堂测验元分析](https://pubmed.ncbi.nlm.nih.gov/33683913/) 支持把主动回忆放在课堂中。本项目将预测反馈与独立复测分开。
- [Lazonder 与 Harmsen，探究指导元分析](https://eric.ed.gov/?id=EJ1108443) 与 [PhET 隐性支架](https://arxiv.org/abs/1306.6544) 启发实验先给任务、基准值和可恢复状态，再开放参数探索。
- [Belland 等，STEM 支架元分析](https://eric.ed.gov/?id=EJ1133348) 提醒帮助方式会影响效果。学生可自主展开提示，不按固定页数收回支持。
- [动画和静态图元分析](https://eric.ed.gov/?id=EJ780451) 支持按教学目标选择动画。结构辨识保留静态图，连续变换才增加时间控制。
- [Bastani 等，辅助与独立表现](https://pubmed.ncbi.nlm.nih.gov/40560616/) 提醒区分使用工具完成练习与撤除帮助后的表现。不要由点击记录推断掌握度。

## 项目映射

| 参考 | 在本项目中体现 |
|---|---|
| [teaching-explainer](https://github.com/rlfordon/teaching-explainer) | 先预测、反馈、答案可回看 |
| [VisualLearning.Skill](https://github.com/andrewalumkal/VisualLearning.Skill) | 分步引导和自由实验共享概念 |
| [animated-technical-illustrations](https://github.com/shivaylamba/animated-technical-illustrations) | 基于数据的 SVG、可控播放、步进 |
| [revealjs-skills](https://github.com/lestermarch/revealjs-skills) | 分开处理内容、实现、运行检查与发布 |
| [Distill](https://distill.pub/2020/communicating-with-interactive-articles/) 与 [Mathigon](https://github.com/mathigon/textbooks) | 在正文附近直接操作模型 |
| [Numbas](https://docs.numbas.org.uk/en/latest/question/parts/reference.html) | 共射增益练习区分前一步错误和连带错误 |
| [Interactive Linear Algebra](https://textbooks.math.gatech.edu/ila/eigenvectors.html) | 先观察共线，再验证判据 |
| [W3C 关于拖动动作](https://www.w3.org/WAI/WCAG22/Understanding/dragging-movements.html) | 除拖动外提供步进与键盘控制。仍需人工复查无障碍体验 |


## 从七个作品到课件制作

[分镜指南与实例对照](seven-methods.md)具体记录了 Ciechanowski 的相机、机械表、声音三篇文章，3Blue1Brown 的傅里叶讲解，Distill 的 t-SNE 反例，PhET 的电路实验与隐性支架，Mathigon 的反射构造，Interactive Linear Algebra 的特征向量，以及 VisualLearning.Skill 的双路径工作流。引用公开说明、原作和论文用于学习设计，采用独立编写的中文内容、图形、数学模型和程序。没有复制第三方课程的图形、题库或运行时代码。非必要动效参照 [W3C 关于交互动效](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html)。
