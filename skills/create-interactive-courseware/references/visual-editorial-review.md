# 可选：拿真实截图做一次独立视觉编辑

几何检查能回答「这两个框相交吗」，不能回答「初学者会把这个数读成哪根支路的电流」。当作者已经太熟悉自己的图、同一页在手机上换了阅读顺序，或评审意见只有“乱”“空”“不好看”时，用这项复核把意见落实到图片中的位置、学习任务和可复验的改动。普通文字小修不必逐页走流程；**不规定样板课、版式、图文比例、评审数量或美学分数**。

## 怎样看一页，而不是给一页打分

1. **定一件读者要做的事。** 例如“不看解析，指出哪条支路的实际电流与参考箭头相反”。把页、揭示步、设备视口、选择值固定在已有状态计划里。考虑无答案的初始态、错误反馈、参数极值或移动布局中哪一拍最容易误读，不必组合穷举。
2. **先陈述看得见的事实。** 在原尺寸截图定位：“390 像素宽时，−0.33 A 位于两支路中间，二者与数值都没有连接线。”再写推测：“可能会误认为右支路反向。”不要写“学生都看不懂”。若有独立同伴，可先不告诉他设计意图，问“你先看到了什么？哪处证据让你这样想？”这一步可跳过；模型或同行的第一眼不等于学生实测。
3. **做局部修订，保留反例。** 可把数值直接贴近对应支路、配同一参考箭头；窄屏把次要解释移到下方带键的注释。若冷静的留白让“电流方向”和“代入等式”两组更容易区分，保留它；复杂线路为辨认节点所需的局部二维平移也不一定有错。真正的问题是拖整页才能看到题干、关键轴标被裁掉、当前值与图分离，或反馈只能靠颜色猜。先检验任务，再决定是否修。不要把同一个修法套到每页。
4. **按同一动作复查。** 在新版本重现完全相同的页、状态、媒介、视口和环境。先看局部是否能辨认，再看整页：把读数移近元件，是否挡住了箭头或单位？有多种视口风险就分别看，不能用电脑截图关闭手机问题。比对不同截图只证明画面可能变化，不能证明可读或已经学会。

新课若在最难处比较了两张草图，复核只看选中的成品，不以「作者试过两案」当成加分项。遮住设计说明，用桌面首屏和手机操作后画面各答一次原问题：第一眼被什么吸引？指哪一点能支持判断？若目光先落在彩色答案而非必要证据，修层级或揭示时机。另用键盘、减少动效模式实际完成同一判断；截图不能代替操作。未做的检查如实标明。

**示例记录（假设场景，不是实际课件问题）：** 目标是读出不同时刻的电压。图中的两个圆点都标为“输出”；第一条证据是时刻没有附在点旁，不是“配色太单一”。可在点旁标出两个时刻，把同一段公式放在图旁；如果不得不缩得很小才放得下，改为先后两个状态，保持时间轴范围不动。验收要让另一双眼在不提示的情况下找到对应点，而非只确认圆点不重叠。

## 参考的是判断方法，不是外观

- [Distill：反卷积与棋盘伪影](https://distill.pub/2016/deconv-checkerboard/)把二维现象拆成读者能逐项跟踪的一维覆盖问题，再回到二维。复核截屏时问：这张简图保留了原推理中真正起作用的关系吗？
- [Tufte CSS](https://edwardtufte.github.io/tufte-css/)的旁注说明正文与辅助证据可有轻重；[IBM 2x Grid](https://www.ibm.com/design/language/2x-grid/)展示共享对齐与间距如何建立关联。二者不意味着要用衬线字体、侧栏或固定栅格。重要依据不得藏在手机打不开的旁注里。
- [Datawrapper：响应式图注](https://www.datawrapper.de/blog/better-more-responsive-annotations-in-Datawrapper-data-visualizations)展示窄屏可将部分注释改为编号，也可将关键标记保留在图中。看真实手机截图判断“题目所问的证据还在原处吗”，不要只把所有字缩小。
- [Red Blob Games：路径搜索导读](https://www.redblobgames.com/pathfinding/a-star/introduction.html)把搜索过程放回能逐步检查的地图，而非让读者自己把图例和算法表拼上。跨步比较时尽量保持语义锚点、视图与比例可追踪。
- [W3C：理解 Reflow](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html)解释某些含义依赖二维布局的内容为何例外。这个例外不适用于整个课件、普通段落或本可重排的控件。键盘、读屏、触摸和实机体验仍需相应测试，不能由静态截图认证。

## 本地证据包（不依赖 AI、外部账号或外部服务）

在技能目录运行。先用原有 v2.5 工具捕获已命名状态；浏览器失败时先处理失败，不拿 DOM 推测截图。每个修订用**独立目录**保存原文件和证据，避免盖掉基线：

```bash
python scripts/audit.py v1/course.html --state-plan states.json --viewport 390x844 --evidence run-before
python scripts/editorial_review.py pack run-before --source v1/course.html --plan states.json --revision v1
# 编辑、冻结新文件，再按同一个计划捕获；有意改变画面时不把像素差当退化。
python scripts/audit.py v2/course.html --state-plan states.json --viewport 390x844 --evidence run-after
python scripts/editorial_review.py pack run-after --source v2/course.html --plan states.json --revision v2
python scripts/editorial_review.py check run-before notes.json --after run-after
```

- 打开每个目录的 `editorial-index.html`，点缩略图看整个原尺寸 PNG。`editorial-packet.json` 索引源文件内容、计划、运行器、采集清单、截图指纹，以及入口页、实际页、状态、视口、媒介、动效和环境。审查一段滚动或动画需捕获多个确定状态；打印的全页布局看原审计生成的 PDF，PNG 不是全份讲义。
- `pack` 核对真实 `report.json`、HTML 和状态计划。目录中另存原始状态计划以核验媒介、动效及入口页。截图丢失、PNG 截断、尺寸不符、读错源版本、无可用采集记录时拒绝建包。原审计失败但有截图时可**用于诊断**，警告保留；建出联系表不等于通过技术审核。图片与网页都只保存在本地。
- 每个意见在 `inspections` 数组中占一项；不标问题也要写任务、实际所见和理由。以下为结构示意，尖括号处必须换成生成的真实指纹。可从两包复制，不靠文件名或人工版本标签猜测。

```json
{
  "format": "editorial-notes/1",
  "reviewer": "独立视觉编辑",
  "sourceSha256": "<旧包 sourceSha256>",
  "manifestSha256": "<旧包 manifestSha256>",
  "inspections": [{
    "image": "initial-390x844.png",
    "imageSha256": "<旧包 images[文件名].sha256>",
    "learnerTask": "在代入公式前找到反向支路",
    "region": "电路图左下方的参考箭头",
    "regionPx": [15, 205, 110, 72],
    "findingId": "branch-label",
    "observed": "负值位于两个支路之间，没有线指向对应节点。",
    "possibleConsequence": "可能把负号归给另一条支路；尚未做学生测试。",
    "proposedRepair": "把负值连到对应支路，保留原方向箭头。",
    "disposition": "closed",
    "closure": {
      "sourceSha256": "<新包 sourceSha256>",
      "manifestSha256": "<新包 manifestSha256>",
      "image": "initial-390x844.png",
      "imageSha256": "<新截图 sha256>",
      "changed": "调整了数值与引线位置。",
      "observedAfter": "引线现在明确连到左支路，未压住箭头或单位。",
      "reviewer": "复核者"
    }
  }]
}
```

- `open`：省略 `closure`；保留原图与具体问题。`closed`：新源、同名状态的同视口图、新图指纹和复核说明均必需；目标状态若还有采集错误，不能作为关闭证据。`intentional` 与 `no-issue-observed`：写 `rationale` 取代问题和修复字段，前者用于有意的设计取舍，后者只意味着**这一张图中的这项任务**未观察到问题。有采集错误时不得作此类认定。
- 可选 `regionPx` 为原始 PNG 中的 `[左,上,宽,高]`；新图可在 `closure` 下另记区域。可另附裁片方便定位，不用局部裁片代替整图。当前工具不制作裁片，也不把裁片当版本证据。
- `check` 只核验证据与记录的一致性。采集计划、运行器或浏览器/字体环境不同则拒绝据此关闭；需要重新采集可比的两版，或记录为不可比。关闭意见时沿用 v2.5 的 Pillow 像素解码器；没有 Pillow 则无法验证，保留为未关闭。仅 PNG 压缩或文本元数据不同不算画面有变化。两图有变化不等于改好了；纸面布局、实时动效、科学正确性和学习迁移各有不同的验证方法。没有真实学习者试用，写“编辑复核”，不要写“已证明易学”。

**验证工具本身**：`python tests/editorial_review.py` 测试协议与失败分支（关闭记录的像素核查使用 Pillow）；有可用 Chromium 和 Playwright 时运行 `python tests/editorial_review.py --browser`，对极小的合成标签图做两次真实采集并验证关闭记录。测试夹具不是设计模板或教学标杆。
