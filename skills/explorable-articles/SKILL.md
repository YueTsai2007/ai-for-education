---
name: explorable-articles
description: 创作 Bartosz Ciechanowski / Distill 风格的交互式科学长文（Explorable Articles）：单栏克制排版、宽幅嵌入式交互图、正文内联状态触发链接与直接拖拽操作，按「暴露缺陷→引入单个部件→定量权衡→边界声明」逐步建构物理/数学直觉，并输出严格离线 CSP 单文件 HTML。构建器保持通用外壳，学科图形通过 built-in `curve-series` 或安全本地 `figure_runtime` 插件挂载，数值断言通过可选 `oracle_script` 独立校验。
---

# 交互式科学长文

**适用**：一个现象值得用连续正文和就地可操作的图逐步解释；若读者要逐页投影片，使用课件流程。目标是读者能说明为什么必须引入下一步，不是让每段配一个控件。

## 写作次序：让下一幅图有出场理由

1. 从一个可观察的矛盾开篇。写出读者在本节能判断什么、哪种解释仍站不住，下一节只引入解决它的必要机制。先写[因果分镜](references/narrative-progression.md)，标出模型省略什么；光学例见[近似边界](references/optics-and-boundaries.md)。
2. 选一个可复查的见证物。同一对象换表示时，拖动或正文触发只改变声明过的量；键盘与滑块提供等价操作。从图中试验后能回到触发那句话和对应状态。图注区分本模型算出的量与真实系统未建模的量。
3. **像读一本有图的书。** 首屏一问一图，正文保持适中行宽、字阶和行距；长式独立显示并按逻辑段换行。图注与所指的读数紧邻，次要矩阵或运算原位展开。只顺着主栏也要能读懂论证，不把长文拆成幻灯片。
4. 写长文 JSON：`meta_summary`、`model_assumptions`、`model_boundaries`、`boundaries_intro`、递进 `sections`、`figure` 与 `presets`。正文用 `[说明文字](trigger:<figure_id>:<preset_id>)` 定位状态。仓库根运行：

   ```bash
   python3 skills/explorable-articles/scripts/validate_article.py path/to/essay.json
   python3 skills/explorable-articles/scripts/build_article.py path/to/essay.json out/essay.html
   ```

## 选舞台，不套皮肤

按需使用声明式 `curve-series`、可信本地 `figure_runtime` 与独立 `oracle_script`；见[插件接口与校验](references/figure-runtime.md)。复杂几何、图表、有遮挡的空间关系才分别考虑 JSXGraph、D3、Three.js，锁版本查许可，说明离线条件，不让组件移走正文。

- [光学长文源](examples/camera_optics_essay.json)逐步引入针孔、薄透镜与光圈；[傅里叶源](examples/fourier_epicycles_essay.json)讲旋转叠加与 Gibbs 过冲。两者各自声明舞台和数值校验器。
- [二次型长文](../../examples/quadratic-frame-essay.html)只用一枚黑钉和一把尺。多段共用[单图源](examples/quadratic-frame/article.html.in)及[构建器](examples/quadratic-frame/build.py)，不是每幕复制控件。[与原作的具体对标](../../docs/research/v4.3/bartosz-benchmark.md)不等于同级评价。

独立安装不需要上述仓库级成品或对标文档。从本 Skill 目录运行 `python3 examples/quadratic-frame/build.py quadratic-frame-essay.html`，即可直接打开生成的本地样例。

## 拒收条件

构建器须先校验引用、相对路径、边界与指定数值对拍。实际从正文触发、拖动、用键盘返回，验证原句的角度与读数；故意只换坐标不换系数时，错值应能被指出。桌面与窄屏连读两段跨图推理，关掉二级读数仍能判断，展开后可以反驳；静态替代也要可核查。不能由模拟或图形成功推断真实学习成效。

编辑每幕前，请参照 [固定对象的三案取舍](references/narrative-progression.md#编者工作样例一枚钉子的四幕)，写清图能排除哪种误解，再决定是否需要交互。

**当前长文视觉基准：** 正文以自然滚动、清楚的无衬线文字和行距为主，不模拟纸张、页框、大标题封面或仪表盘。先问一个具体问题，再在同段引入主图；图中数学/物理对象、线色、标记在后续论证中保持一致。控件紧贴图且不抢主线，数字和公式只在需解释的地方出现；几何推理使用真实比例。可参考实际原创的《转动坐标轴》公开样例，学习其组织方式，不复制作者的代码、图像或文章，也不把用户认可某次样稿推广为所有作品已达标。
