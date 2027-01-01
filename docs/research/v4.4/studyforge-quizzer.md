# 两种“自适应学习”究竟在适应什么？StudyForge × Quizzer

**对 v4.3 的判断：先学 StudyForge 如何不把补习当成绩，再学 Quizzer 怎样把一次学习做短；暂时不装任何一套。** 两者都能把材料变成可答的题，但“浏览了课程、从答案学会了、同题重答正确、独立解决新题、隔几天仍会”是五件事。对我们的公开离线作品，区分这五件事比追加一个排程器重要。

### 对象、版本与核查方法

|对象|把名字对上的理由|本次核查边界|
|---|---|---|
|[Akhilvallala1/studyforge](https://github.com/Akhilvallala1/studyforge/blob/d6fc95751e308b0dea7f45c1f666d52e95657901/README.md) · `d6fc957`|项目自述的材料→个性化课程、测验、间隔复习与概念辅导四环齐全；取这个实现。|读固定提交的 Python 服务、表模型、React 组件、回归用例与作者公布的生成试验；没有运行服务、付费模型、复核界面的真实渲染或组织学员试用。|
|[suncloudsmoon/quizzer](https://github.com/suncloudsmoon/quizzer/blob/81714d8191e3c8eebc3ff65965233fcee3bc4749/README.md) · `81714d8`|PDF 渲染、终端课程、SM-2、按难度选择题目与逐题 tutor，几项指纹共同匹配。|读固定提交的课程构建、CLI 作答/判分、状态模型、配置、依赖与测试；没有生成真实书籍课程或验证模型回答。以下数值为源码规则或上游报告，不是本库的实测学习收益。|

只给名字不能证明这就是提问者心中的项目。[mentor98/StudyForge](https://github.com/mentor98/StudyForge) 自述为 IRT/SM-2 自适应引擎；[zeta-loop/studyforge](https://github.com/zeta-loop/studyforge) 是生成独立 HTML 的作者 Skill。它们不同于此处的 FSRS Web 平台；三者的功能、许可证、证据不可互借。Quizzer 的选择依据是上述完整功能组合，而非任一同名问答小工具。

## 1. StudyForge：最有价值的设计是“哪些数不更新”

|环节|路径、实际机制与约束|对作者的启发|
|---|---|---|
|材料→课程|[摄取](https://github.com/Akhilvallala1/studyforge/blob/d6fc95751e308b0dea7f45c1f666d52e95657901/backend/app/ingest.py)抽取文本并按来源组块；[生成器](https://github.com/Akhilvallala1/studyforge/blob/d6fc95751e308b0dea7f45c1f666d52e95657901/backend/app/generation.py)先要模块/课时提纲，再为每课写正文、概念和选择/短答；有分段路由与回退。提示约束先教后考、答案可回到材料、干扰项不能靠文风排除。|建“目标→支撑位置→原创新例→错因→独答题”对照，而非把页数当课时。文本抽取得到内容不代表保住矩阵行列、负号或图形；缺图先留待验。分段 ID 不替代人工核实出处。|
|作答→证据|[数据模型](https://github.com/Akhilvallala1/studyforge/blob/d6fc95751e308b0dea7f45c1f666d52e95657901/backend/app/models.py)把题、提交、复习卡、复习日志、补学笔记、辅导消息分表；[作答](https://github.com/Akhilvallala1/studyforge/blob/d6fc95751e308b0dea7f45c1f666d52e95657901/backend/app/attempts.py#L20-L75)保留来源和判分版本，课内首答与跨来源“曾答对”分开。短答是去首尾空白后忽略大小写精确匹配，不是数学语义判分。|要借的是首答不变及可追溯，而非数据库。等价反例 ½、0.5 可以同解，两个不同参数解也可能表示同一条线。优先核对数学对象；无法可靠自动判，就标“待人工按量规核对”。|
|概念→下一次|[概念键](https://github.com/Akhilvallala1/studyforge/blob/d6fc95751e308b0dea7f45c1f666d52e95657901/backend/app/concepts.py)规范大小写/空白等；[排程](https://github.com/Akhilvallala1/studyforge/blob/d6fc95751e308b0dea7f45c1f666d52e95657901/backend/app/fsrs.py)固定 FSRS-6 参数、显式传入时刻；[评级](https://github.com/Akhilvallala1/studyforge/blob/d6fc95751e308b0dea7f45c1f666d52e95657901/backend/app/rating.py#L98-L155)不凭答得快自动给 Easy。[统计](https://github.com/Akhilvallala1/studyforge/blob/d6fc95751e308b0dea7f45c1f666d52e95657901/backend/app/review.py#L578-L603)的 30 日回忆指标排除学习/重学阶段与同日重复，少于 10 条合资格日志显示样本不足。|“何时再试”是建议，不是“掌握概率”。即使指标有分母，它仍是复习评级的汇总，不是独立盲卷迁移。中文“秩”“rank(A)”不会自动按课程边界或语义消歧；将来由作者给概念 ID，不以显示字串跨科并账。|
|失误→补学|[再教学](https://github.com/Akhilvallala1/studyforge/blob/d6fc95751e308b0dea7f45c1f666d52e95657901/backend/app/remediation.py)在反复失误后提供换说法和一步步范例，再从已有题短练；目标 2 题正确，上限 3 次，题池不足另有结束原因。**练习写 attempt，但不写复习日志，不改变卡的到期时间、稳定性与历史。** [上游回归](https://github.com/Akhilvallala1/studyforge/blob/d6fc95751e308b0dea7f45c1f666d52e95657901/backend/tests/test_remedial_practice.py)专门检查这种分离。|这不是要照抄“2/3”。要借的是“辅助不是评测”：学生可以安心看懂例题，不因学习而被降分，也不因重做同题而涨考试分。|
|问答与界面|[Tutor](https://github.com/Akhilvallala1/studyforge/blob/d6fc95751e308b0dea7f45c1f666d52e95657901/backend/app/tutor.py)按概念和近期作答组织上下文，区分课程所支持的说明与课外补充；用户可直接取解释，引导连续两轮后不会无限反问。[复习视图](https://github.com/Akhilvallala1/studyforge/blob/d6fc95751e308b0dea7f45c1f666d52e95657901/frontend/src/components/ReviewSession.tsx)分答题与反馈/评级，用题组及动态播报，并在评级前展示下次间隔；[概念图](https://github.com/Akhilvallala1/studyforge/blob/d6fc95751e308b0dea7f45c1f666d52e95657901/frontend/src/components/ConceptMap.tsx)按课组织概念节点。|保留“不会就教、想练再问”。在题旁放导致判定的算式或见证，不上一个总仪表盘。课程分组不是先修边；有文字/ARIA 标记不是已通过读屏器实测。|

**值得借的试验纪律**：[上游多次提示试验](https://github.com/Akhilvallala1/studyforge/blob/d6fc95751e308b0dea7f45c1f666d52e95657901/backend/evals/output/trials-report.md)中，两个提示各生成四次，来源支持指标均值约 16.8%→50.4%，但“从选项外观可猜”的警报也从每课程序列平均 0.5 增至 3.5 项。[评分实现](https://github.com/Akhilvallala1/studyforge/blob/d6fc95751e308b0dea7f45c1f666d52e95657901/backend/evals/metrics.py)使用词面支持度等代理指标。多次生成可以暴露波动；数字不表示模型答题正确率、教师评分或学生提分。我们应查双向退化：改生成规则后，抽查“题可作答”“选项不泄底”“换条件仍成立”，不只盯一项漂亮的数字。

## 2. Quizzer：练习流水线扎实，证据推断很弱

|路径|代码实际做了什么|采纳与否|
|---|---|---|
|[从页到课](https://github.com/suncloudsmoon/quizzer/blob/81714d8191e3c8eebc3ff65965233fcee3bc4749/src/quizzer/quiz_creator.py#L642-L801)|开头把整份 PDF 各页渲染到内存，并发送页图给视觉模型分类；跳过无关页、两页内组成续页组，合并建议题量，再生成分类型题目/摘要，按序切小课。图片另存本地，课含页号和图片路径。|赞成来源定位与分批；不搬整本光栅化/上传，不按相邻页猜先修。三页才完成的证明或跨页图例要由作者指定范围；一课产出必须有一个独立动作，而非固定页数。|
|[会话](https://github.com/suncloudsmoon/quizzer/blob/81714d8191e3c8eebc3ff65965233fcee3bc4749/src/quizzer/quiz_handler.py#L28-L100)|看该课到期/未见题；候选超过上限（默认 8）才按难度选择，再按题型从辨认到产出排序。跨课复习只选已完成课的到期题，默认最多 12；供大于求时未补对的旧错题权重为 2，无放回抽取后打乱。|借“小回合、错误优先、跨题型”；权重 2 不等于每两题必一错题；七种题型不是七种认知能力。物理单位辨认和画出约束图不是只差一个“难度”。|
|[学习模型](https://github.com/suncloudsmoon/quizzer/blob/81714d8191e3c8eebc3ff65965233fcee3bc4749/src/quizzer/learner_state.py#L31-L128)|每题有简化 SM-2，用初始难度设置易度；正确度×自报确定性映射质量，后续间隔随质量调整。全局能力 theta 本质是对二值正误的指数平滑；当前题难度虽然记进历史，**没有进入 theta 更新公式**。以 theta 附近区间选题不是实测成功概率。|保留“猜对后请补一个理由”的交互；否决把这个 theta 叫知识诊断或用作跨章节能力。把算法推荐、学习者自评、可复核表现分列。|
|[判分](https://github.com/suncloudsmoon/quizzer/blob/81714d8191e3c8eebc3ff65965233fcee3bc4749/src/quizzer/quiz_handler.py#L266-L305)|选择、排序、配对等有确定比较；填空另接收认可写法；自由回忆只数关键词是否为输入子串，阈值向下取整并至少为一。当有三个关键词时命中一个就可能通过。|开放证明不可照抄。反例：题要求区分“行列式为零”与“无解”，回答“行列式为零就一定无解”可能含预期词却是错的。默认收理由或见证，分开判“结论/论据”，不造机器总分。|
|[回合收尾](https://github.com/suncloudsmoon/quizzer/blob/81714d8191e3c8eebc3ff65965233fcee3bc4749/src/quizzer/quiz_handler.py#L564-L652)及[通关状态](https://github.com/suncloudsmoon/quizzer/blob/81714d8191e3c8eebc3ff65965233fcee3bc4749/src/quizzer/learner_state.py#L289-L383)|当局错题揭示反馈后在结尾再出；同题订正可加入已答对集合。全题均尝试过且“曾答对去重题数/已尝试去重题数”≥70% 解锁下一课；不是首次作答正确率。|例如十题首答四对，再把原来错的三道改对，去重口径是七成，首次独答仍是四成。同题订正与隔周异题不能走同一条成绩线。|
|[终端辅导](https://github.com/suncloudsmoon/quizzer/blob/81714d8191e3c8eebc3ff65965233fcee3bc4749/src/quizzer/quiz_handler.py#L414-L505)与[存储](https://github.com/suncloudsmoon/quizzer/blob/81714d8191e3c8eebc3ff65965233fcee3bc4749/src/quizzer/app.py)|作答后可转入围绕当前题、原答案、课摘要和页图的简短对话；生成的课程 JSON 与个人进度分开，集中在本地数据目录。命令行、XP、连续天数、线性解锁是产品选择，不是离线课件必需组件。|借“一次只有一个问题、随时可离开”而非终端美学；隔开课包和个人答卷。页图在本地不代表没发给远程模型，配置文件也不能作为分享物。|

[上游测试](https://github.com/suncloudsmoon/quizzer/blob/81714d8191e3c8eebc3ff65965233fcee3bc4749/tests/test_regressions.py)包含续页题量合并、判断题非法输入重问、复习抽取不重题、模型失败时赞语回退；它们没有验证开放回答判得正确，或学习者的迁移/保持。上表的十题例是根据代码构造的反例，不是某位学生的数据。

## 3. 把研究放回我们的三个作品

本库的[作者方法](../../v4.3-methodology.md)已经要求撤提示、算正反例；[见证对话](../../../skills/socratic-tutor-practice/references/witness-case.md)已经区分猜对结论/举证/辅助/新题；[应试卷](../../../skills/exam-prep-coach/references/evidence-paper.md)已经分开限时入口、教学和步骤自核；[规划规则](../../../skills/curriculum-designer/references/validation-and-boundaries.md)已有硬先修与预算。**上述已具备能力不再作为这次“新功能”。** 真正的新机会，是给作者能复制的错因分支与判分快照，而不是再发明一个课程框架。

|优先级 / 放置位置|建议做的具体切片|故意打坏它，应看到什么|
|---|---|---|
|P0 · v4.3 单个作品内，先应试|选一个参数方程题，写“只看秩就断解数”“把特解充当齐次方向”两种可能误读。同分但不同缺步的答卷，提供**不同的一步练习**，不锁学习者；新变式在原卷外。示例只用原创数据。|给一份常量错/方向对、一份常量对/方向零的解答。两处导航必须不同；无理由的选择题不能被强扣某种错因。查看讲解、补做正确、退出重入均不能修改已交首卷；自核项不得悄悄成为机器判分。|
|P0 · v4.3 单个作品内，先辅导|用“矩阵同秩 ⇒ 列空间相同？”延展为题型族，而非固定问答：辨认独立方向→验证一个具体见证→去掉图解，要求解释为什么该见证在本题足够。只露出本步；无法分流时先问是哪一个量看不懂，允许直接讲。|看示范后在同题改对，显示辅助；在**新条件**下判断对、见证错，分栏保留，不计通过。秩一时共同非零向量可证两直线同向；换成两平面共一条线，原理由失效，须得到拒收或人工审阅，不能靠“共同非零”四字判对。|
|P1 · v4.3 作者验证，不是新平台|选一个误区做两张构图：A 把分数栏放最前；B 同屏保留“你交的依据／能推翻它的一处”再给下一小题。优先 B，前提是读者按一下能看到哪里变、纸面也能指出变化。一次只要求一项操作；给窄屏/键盘/去色替代。|使用 320px 和键盘从空白→填见证→查看反馈，焦点不能跳去页首；去掉颜色仍可辨“原答/提示后/新题”；禁止因选择内容或替代文本泄露答案。默认不留资料、不外发。截图只证明画面，不宣称学员看懂。|
|P1 · v4.3 作者练习与题源|对一项课时目标记录“原理可查位置，作者的新题，题型/第一步，判定器/量规，接受的等价答案，故意改坏的负例”。审核不足，可少出题或退回。|仅有思考题而无教材结论不得当事实；正解选项若显著复用讲义措辞，改写或下架；故意交换条件或负号，判据/计算与反馈必须一起变化。只验证目标覆盖，不称全书已核验。|
|P2 · v4.4 接口后置|通一条本地“考试→补学→异题→复盘”最短链；导入仅按版本、稳定概念/题 ID、来源及事件类别，不通用合并同名概念。允许不导出、不接入。|同一包重复导入不多得一次；弃题/提示/原题重试不升级为新题独答；不合版可退回单件使用。先修不等于浏览顺序。真实延迟实验仍归 v4.6。|
|暂不采用|FSRS/SM-2 完整引擎、运行中的模型、全局难度分、强制打卡、70% 锁课、大量页图、云端学生画像。若将来确有长期题库，可单独试排程。|无服务、无密钥、无网络时，八种代表作各自能教/练/验。若只有题目到期没有真实答题，展示“可复习、未测”，不能生成保持率。|

**一个不靠答案字符串的原创测试件**：原题「某方程的两行左端相同，右端不同」，先让学生给出消元后的矛盾行，而不只选“无解”。补讲时板书哪两式相减；退出卡换成右端也相同并给三未知数，让学生回答“仅凭这两行，能否断言精确自由度？”还需看其余约束。若原意是求确切自由度，必须给齐其余行，不能让生成器补想。接受等价行（例如两边同乘非零数）；没有足够证据时让学生指出缺什么，比硬猜更有价值。正式限时卷不能预先显示以上教学卡。

### 怎么知道“做对了”，又有哪些不能说

1. **作者检查**：每种分支至少一份有区分力的正、负手工样例；独立复算后回放页面，把输入、首答、提示、同题修正、新题证据分别列出来。与同分不同错因者走一遍。以未知取代不能裁决的自由回答。  
2. **素材和许可**：两项目根目录 [StudyForge MIT](https://github.com/Akhilvallala1/studyforge/blob/d6fc95751e308b0dea7f45c1f666d52e95657901/LICENSE)、[Quizzer MIT](https://github.com/suncloudsmoon/quizzer/blob/81714d8191e3c8eebc3ff65965233fcee3bc4749/LICENSE)仅说明各自代码许可；StudyForge 的 FSRS 文件另列上游声明。Quizzer 要 Python 3.14+、LlamaIndex、视觉端点和 [PyMuPDF](https://github.com/suncloudsmoon/quizzer/blob/81714d8191e3c8eebc3ff65965233fcee3bc4749/pyproject.toml)；[PyMuPDF 的官方双许可说明](https://pymupdf.readthedocs.io/en/latest/about.html#license-and-copyright)与 Quizzer 的 MIT 不同。StudyForge 另需 [Python API/SQLite 等服务依赖](https://github.com/Akhilvallala1/studyforge/blob/d6fc95751e308b0dea7f45c1f666d52e95657901/backend/pyproject.toml)及前端；远程模型会接收生成所需材料。本次不安装、不搬代码/界面/题目/模型提示，不提交教材页图、提取文本、私有答案、个人学习轨迹或密钥；后续若改为实际引入单个组件，按其准确版本另审依赖与版权告示。  
3. **真人证据**：软件能确定“某次、某题、无提示、判定器接受”，不能证明掌握整章。若未来获同意，再独立盲审题/量规，分别记录初答、换条件即时题、约七天后另一道同目标题；报告人数、失访、提示与不确定评分。配对题避免只换数字保留答题线索；教师盲评结构等价的解法；无有效对照不归因为学习增益。以上均为评测建议，没有招募、执行或取得效果数据。

