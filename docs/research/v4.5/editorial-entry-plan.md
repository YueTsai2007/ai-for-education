# v4.5 编辑方案：先读一页，再翻目录

**需求**：独立学习者可以直接做一个任务；作者可以找到并安装恰当的 Skill。两者共用一本目录，不共用一套操作步骤。此文是实现规格，不是视觉或学习效果的验收报告。

## 从原作到具体取舍

- [Bicycle，Bartosz Ciechanowski](https://ciechanow.ski/bicycle/)：开头让读者操纵骑手，接着退回木箱；先推箱子，再改变质量，再加入第二个力。借鉴的是“一次引入一个变化”，不是木纹、三维或滑块。入口先问“俯视图中两个点重合，它们就一定是同一个点吗？”只提供一次翻页动作，实际实验在作品内。反例：把八个模型摆在首页让读者自己摸索。
- [Georgia Tech《Interactive Linear Algebra》目录](https://textbooks.math.gatech.edu/ila/)：同一主题分别从代数、几何进入；编号、章名和真实节链接承担导航。借鉴结构，不照搬章数。八件作品按学习任务列出，读者不必知道 Skill 名，也不用按编号顺读。
- [Diátaxis 官方五分钟入口](https://diataxis.fr/start-here/)：作者建议从实际应用开始，把深入材料留到需要时再看；教程和操作指南解决不同问题。学习示例不以安装开始；作者安装页不先讲教育理论。多语言用另一份完整目录，不逐行堆双语。

## 三种方案与选择

1. **问题扉页＋任务目录（选用）**：第一个真实问题加一个文本链接；熟悉项目的人用目录或作者索引跳转。代价是首例有学科偏向，通过一句“也可以从任意一篇开始”解决。
2. **先选身份**：学习者、作者两条等权按钮。角色明确，但迫使第一次来的人先回答“我是谁”；既想学习又想创作的人得折返。
3. **八站连续阅读**：有教材的连续感，却会制造不存在的先修关系，尤其是线代和传感器设计之间。仅在单件作品内保留前后推进。

## 版样、文字、路由

桌面：单栏书心居中，正文约 36 个汉字宽；左上角书名，右上角一个语言链接。标题「八种学法，一本实验读本」后放引题，唯一主动作「翻开第一篇：重合的影子」／“Open the first study: coincident shadows”。下一段“只想复习某个问题？从下列任一篇开始。”作者入口为普通文字链接「制作自己的教材」，不与第一篇争主次。目录不用卡片，不做整行悬浮动画。320px：同一阅读顺序，缩小页边距；编号与标题同行，副题自然换行；无侧栏、悬浮栏、横滑或固定高度。用系统字体，不下载字体或缩略图。

入口页与作品同放 examples/，以下八个真实文件名即可作为相对 href。读者动作也作链接名，英文目录注明 “The worked examples are in Chinese.”；不要暗示作品已翻译。

| 学习动作 | English entry | 本地文件 |
|---|---|---|
| 从侧面辨认两个重合的影子 | Separate two points with the same shadow | column-space-3d-view.html |
| 找出答卷里缺失的得分步骤 | Find the missing step in an exam solution | evidence-exam-30.html |
| 用一个向量证明两个空间不同 | Use a vector to distinguish two spaces | vector-witness-dialogue.html |
| 在半小时预算里选择下一站 | Choose your next half-hour review stop | linalg-review-routes.html |
| 坐标轴在转，那个点动了吗？ | Turn the axes and track one fixed point | quadratic-frame-essay.html |
| 用下一次测量缩小误差边界 | Bracket a threshold with your next measurement | pendulum-boundary-notebook.html |
| 区分采样过慢与观察时间太短 | Distinguish slow sampling from a short observation | nyquist-evidence.html |
| 根据一次失败修改滤波方案，再测一次 | Revise a filter after a failed test and retry | sensor-failure-receipt.html |

作者页（可为同页锚点）：说明本页用于制作而不是阅读；选择一个目标 → 对应完整 skills/<name>/ 目录 → 已验证的仓库根目录复制方法 → 用该 Skill 与一个明确的错觉提出首个请求。示例：「从我的笔记做一页电路课件。学生以为断开开关后电容电压会立刻归零。先让他们预测，再比较两个回路。」不要求学生安装 Python。不自动覆盖旧安装。区分下载整库后双击入口与 GitHub 上只看到 HTML 源码的情况；单独下载目录文件不能离线访问其余篇章。

## 可证伪的验收

1. 完整下载后断网，以 file:// 打开中英文入口；分别核验八个 href、作品标题、实际教学操作，回退不得丢失入口。禁用 JS 仍能选篇。作者路线能在本地看到完整操作而非要求网络渲染 Markdown。
2. 在 320px 和桌面分别检查目录首屏、长标题、键盘焦点和作者说明。读屏顺序为页名、引题、第一篇、目录、作者；语言互链使用 lang/hreflang，文字链接有明确名称和可见焦点。不能仅靠颜色表示当前链接，不用图片替代目录，也不把“截图未溢出”当教学验收。
3. 任务盲测（待实际招募，不伪报）：不给操作提示，读者找到“只剩半小时”，作者找到合适 Skill 并说出首个请求；记录是否完成、错误入口、需要的提示，而非用主观分数替代。对标 Bartosz 不等于自证同等审美；必须能指出哪一处前后对比使读者修正了原先的判断。
