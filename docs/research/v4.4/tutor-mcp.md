# Tutor MCP 拆解｜记住学过什么，不等于证明学会了什么

**结论：不接服务器，先借它的“先作答、后评定”纪律。** 如果昨天的记录是「在提示下修正」，今天的第一步应当是给一道改变关键条件的新题，而不是点亮“已掌握”。这个改进在独立 HTML 里就能做；只有当一项证据需要从试卷带到辅导、再带回试卷时，才值得做 v4.4 的交换格式。

## 版本与研究范围

- [官方站](https://tutor-mcp.dev/)的自述与「AI 学习引擎、学习记忆和进度」三项线索相符，所指高度吻合 **ArnaudGuiovanna/tutor-mcp**，不是通用的 tutor 提示词、工具目录里的同名卡片，也不是同仓的 ACP 客户端。用户未指定 URL，以此作为可核对的识别依据。
- 本次核对日期：2027-01-01。按远端 Git 服务端版本标签排序读到 [v0.7.6](https://github.com/ArnaudGuiovanna/tutor-mcp/releases/tag/v0.7.6)，固定提交 **ba5e487a988ffc4d095088b58cca0f66da7df569**；该提交时间为 2026-11-13 UTC，不代指发布时刻。官网首页检索快照的 v0.7.0、仓库工作分支 HEAD 与桌面客户端号都不作为本次取证版本。[变更说明](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/docs/release-v0.7.6.md)；[项目许可证 MIT](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/LICENSE)，[第三方组件另有许可](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/docs/distribution-notices.md)。只提炼机制，不搬代码、课文、题库、截图、GIF 或学习者记录。
- 方法：阅读固定标签的工具参数与处理器、模型判据、部署配置、回归用例，实际运行**标准库合成评估分析器的四个单元测试**；未安装 MCP、未连接真实学习者、未调用 LLM、未跑上游 Go 服务或全部测试。下列运行时行为均为**源码读取**，不是本机端到端实测。

## 拆一轮学习，不拆成 57 个菜单

上游[工具清单](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/docs/mcp-tools.md)说明默认 local 配置暴露 41 个学习工具和 16 个训练工具；实际列表依模式和功能开关而异。MCP 是宿主调用学习状态的接口，不是一个教学模型。把学习者、客户端、出题者与判定程序的职责分清，比工具数更有用。

|操作|源码里实际发生的事|对我们有什么用|
|---|---|---|
|先读或开始一轮|[prepare_pedagogical_turn](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/tools/pedagogical_turn.go) 区分只读 context 与 activity；后者会固定决策并给 decision_id。它给出教学合同，**助手**仍负责编写具体内容。|打开复盘不是一次练习。先让读者选择看讲解或尝试，不能因为打开页面就写成功。|
|先冻结题与量规|[prepare_assessment_attempt](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/tools/assessment.go) 接收 concept、activity_type、observable、rubric，活动 ID/版本及决策关联有不同用途；可保存题干，也可给摘要。决策绑定时，量规的评分点、上限和通过规则受检查。不传 decision_id 会创建独立未绑定尝试，并非同等证据。|题版本用于找出当时测了什么，不用页面标题充当 ID。可公开题只存版本指针；自由作答内容无授权不附。|
|封存回答，再评分|同一[处理器](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/tools/assessment.go)提供 submit / cancel；[record_interaction](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/tools/interaction.go)才关联已提交尝试与评分；[量规回归](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/tools/assessment_rubric_test.go)检查缺少条目证据、非有限分数与前后矛盾。未关联的练习观察仍可帮助分诊，但不是示证。|看过答案再改，应得一个新事件而非改写旧回答。主观步骤自评与可执行验算分列；“我已理解”不能得客观分。|
|分开“教过”与“答过”|[record_learning_event](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/tools/learning_event.go)与回答记录不同；[applyInteraction](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/tools/interaction_apply.go)区分提示及同日练习影响。读取进度是另一类操作，不应反过来制造观测。|讲了反例不表示学生理解了。先问一个区分两种理由的问题；不答也可以退出。|
|下一次接上|[架构](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/docs/architecture.md)区分结构化证据与叙事笔记；[记忆接口](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/tools/learner_memory.go)便于承接提问或会话摘要；[判据](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/engine/mastery_status.go)由尝试等结构化资料推导，不读一句自然语言就颁证。|最简交接写「已看哪项提示、未解决的判断、下一道可用变式」，而不是复制完整对话、性格画像或“该生较弱”的标签。|

**可以借它的刹车，不能借它的信心。** [产品合同](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/docs/learning-integrity.md)区分路由估计、延迟提取、技能示证与迁移。以该版为例：BKT 达到路由阈值（文档给 0.85）不等于示证；[实际判定](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/engine/mastery_status.go)还检查估计及最近受信任总结性尝试。保持要求有关联尝试的延迟回忆、至少 24 小时间隔及保持门槛；用提交时间而非评分时间，所以隔天批改昨晚答卷不是延迟测。迁移还要求跨维度受信证据，近期可归属的失败不能被旧成功平均掉。其仪表盘百分比的分母是活动能力项，不是读过的页数。

**信任是部署政策，不是客观真理。** 该版通常允许「绑定决策、非高风险」的宿主 LLM 评分作为某类示证；严格模式及高风险场景另有限制。冻结量规能限制事后改题，却不能证明量规测对了、提问没有泄题或模型批得准。本站不复制 0.85、24 小时、三种迁移维度或信任开关作为通用教学标准；只说「这道换条件题首次无提示通过」，不说「已掌握整章」。本站辅导已有 `transfer_verified`，仅在其题库范围内成立，不能映射成 Tutor 的 `transferred` 或课程级认证。

## 数据、同意与离线的真实边界

- **状态放哪里：** [配置生成](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/profile_commands.go)与[架构](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/docs/architecture.md)显示，显式单人 local 使用 stdio/SQLite，hobby 可用 SQLite 的 HTTP 服务，institution 使用 PostgreSQL；显式配置为叙事记忆选择数据库后端。应区分它与[旧配置/可选 Markdown 后端](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/docs/narrative-memory-operations.md)，不能笼统说“本地笔记全是明文”或“整库/每个客户端均已加密”。多个客户端须对到同一实例和学习者，才有连续性；单机离线存状态不意味着云端模型离线生成。八份 HTML 的断网使用不能因此多一个运行条件。
- **幂等和并发：** [写入中间件](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/tools/idempotency.go)按学习者、工具和键区分一次写操作；规范化参数相同的重放复用旧结果，内容不同则冲突；不是所有普通调用都强制提供键。[实际测试源](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/tools/idempotency_test.go)还检查缓存回答过期后不能再执行。课程变更用上一版 revision 作前置条件；[课程修订测试](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/tools/curriculum_reconciliation_test.go)覆盖陈旧评价与先修修复。可迁移点是“同一事实只生效一次；冲突不得静默取最新”，不是移植服务器。
- **授权要分层：** [可用时间／通知同意](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/docs/learning-integrity.md)为主动提醒单独设限；已有 webhook 不意味着愿意接收通知。[账户/授权](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/docs/profiles.md)与[删除后的会话撤销测试](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/mcp_erasure_test.go)另有边界。归档、课程隐藏、抹除个人资料是不同动作。上游的通知 opt-in **不证明**本项目已得到跨作品分享、自适应画像或研究招募同意；为本站另设逐次查看、选择、导入/导出和清除。关闭导出或撤回本地授权不能追回已保存到别处的文件，要向学习者说明。
- **证据强度：** [项目 README 的演示](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/README.md#demo)描述 Python 学习者转学 Go 的一次路径，遇到门槛先练习，之后才能尝试新情境；这是作者演示，不是对照研究。[评估方案](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/docs/learning-policy-evaluation.md)明确需要预先约定延迟窗、留出题族、独立判分及保留失访分母；输入来自操作者，工具不证明输入真实。我们在固定标签的 scripts 目录跑 `python3 -B -m unittest -v test_evaluate_learning_policies`，结果 **4/4 OK**：[测试源](https://github.com/ArnaudGuiovanna/tutor-mcp/blob/ba5e487a988ffc4d095088b58cca0f66da7df569/scripts/test_evaluate_learning_policies.py)。覆盖缺失结果仍可见、事前预测而非事后预测、辅助/未受信任/窗外排除、去重与时间顺序；这是**分析程序对合成数据的行为**，不是 Go MCP 实测，更不代表学生进步。

## 与八个独立作品的差异：原有的别重复做

以本仓[八种方法及边界](../../v4.3-methodology.md)、[现有路线](../../roadmap-v4.3-v5.md)为底。下表是作者应检查或补强之处，不把建议写成已发布功能。

|作品|v4.3 作品内就能说明／拒收什么|
|---|---|
|课件、交互长文|改视角只改观察，翻页只改阅读位置；只有学生实际给出的预测或解释才有作答。视图再漂亮也不自动推演掌握。|
|应试、辅导|在评分前为本题封存首答、题版本、已用支架和评分来源；反馈后订正单列。若自由文字理由无法可靠核验，接受“待核”，不赠客观分。教学后新题可一次独答，不追认诊断前会做。|
|规划|「下一站为何选它」显示所依据的观察及缺的证据；看过微课或勾一站只说明自报。没有有效证据时开放保守入口，不拿弱估计封死所有路径。|
|实验|自动扫参、手动选点与仪器实测是不同来源。两个自动端点不能证明学生独立设计了实验；显示证据不足而不是清空已有模拟数据。|
|论文复现|读过预计算表、用户本次执行、原作者结果分别记录。复算与预期吻合只能支持写明的局部主张；不得给“读者已经复现整篇”打勾。|
|项目|记录学生提交的版本及各验收项；参考实现通过不代表学生通过。一项指标通过并不能代替解释取舍；曝光的留出样本不能再称盲测。|

## 先修 v4.3、再谈 v4.4

**不是从零重做。** 在本次检查的 [a53d9a3 版试卷](../../../examples/evidence-exam-30.html)中，`before_first_support` 与 `first` 区分首用支持前后，`state.objective` 与 `self_assessment.source=self_only` 已经分账；`score()` 把整份 `state` 序列化到本页日志，**因此将来不能把整份日志原封不动当跨作品信封**。在[同版辅导作品](../../../examples/vector-witness-dialogue.html)中，`log.witness` 已记辅助，`log.primers` 记先学，出口先锁判断再收向量按两边归属验算。下一步不是再添一个总进度，而是用一对可重放的相反路径检查：两个出口都正确，首答/支架及能下的结论仍可区分。

**v4.3 现在做：一张可读的作品内收据，不引入平台。** 优先选「试卷 + 辅导」共用的低成本反例：同样显示最后答对，一名学生一开始独答正确，另一名先错、看提示后订正。二者应显示不同的原始事实、不同的下一道题；盲读收据仍能指出哪些结论不可下。自由作答“说了理由”不等于理由经核验。无需版本迁移器、后台数据库、学习排名、自动提醒或一堆操作日志。先分清学生可见的“下一步是什么”，再决定需存什么。

**v4.4 只连一圈。** 从试卷一项错因进入相应讲解/辅导；学习者选择后，带着「新条件、独答/有提示、评分来源、面向哪一尝试」的最小事实返回；返回页面让学生看到新证据但不改原分。最小交流维度：协议版本、作品/题/概念及其版本、尝试与事件 ID、类型、提示暴露、结果与评分来源、所关联的先前尝试。只在保持研究实际需要时才收时间，区分作答和评分时间。以白名单控制导出；不夹带原题、逐字聊天、姓名、画像、分组、访问历史。默认不要求传输全局学习者 ID。**信封不是证明**：手工编辑的 JSON 即使格式合法，仍只能标为“导入声明”；有独立本地验证器才可在当前题版重算可验证部分，自评和外部结论不随字段变成客观分。禁止按一个总分兑换不同作品的能力。

### 提议的放行表（尚非已集成测试）

|故意给错的输入或操作|必须观察到的结果|
|---|---|
|只翻页、自报会了、看提示后答对、助教代写理由；随后贴一个 success=true|首次独答、客观得分、迁移计数均不增加；前两种可不记录，后两种能说明为何不算独立。|
|同一首答收到两次，第二次只改变 JSON 键序；再使用同一 ID 携带不同结论|第一次接收、第二次无额外计数；第三次明确冲突，原首答不动；导入失败不能半改状态。|
|先导入评分、后导入其尝试；再调换合法事件的文件顺序|悬空评分拒收或隔离，不得先点亮通过；显式补齐后按关联与逻辑顺序重放，得到一致的可接受状态。|
|文档中同名字段出现两次、评分条目缺失、提示计数为负、没有判定来源却标为“独立证明”|给出具体错误，不隐式补零、将字符串转真值或接受自我声明；仍可用不依赖导入的作品。|
|概念仅改名，随后将概念拆为两项；旧版与未知未来版各导入一次|改名按稳定标识留出处；拆分后保留旧版历史但不给两项等额授勋；未知版只读预览或拒收，原件和现有记录不动。|
|同日答完、七天后才评分；换个 ID 再导入同一道已经见过的题|前者不是延迟测，后者不是新题迁移；同一内容换 ID 也不能证明换了关键条件。|
|学生不同意保存或分享；想先看要导出哪些字段；导入后撤销；断网重开|始终可在本页完成教学；不传输、不自动追踪；明确展示字段与用途；能清除本地导入并说明外部副本边界。未授权不写长期档案。|
|实验自动端点、论文预计算、项目参考解放进主链；活动结果缺了退出者|前三者保留本来语义，均不生成个人掌握；未作答/退出保持缺失，不能消失于分母、也不能计成错误。|

**明确舍弃：** 57 个工具的整套 UI，模型估计进度条，未经校准的阈值、徽章、多租户、桌面客户端、后台提醒、自然语言自动造档和无差别逐动作采集。它们解决上游的长期服务运营，不解决当前离线作品「有没有诚实地教好、测清这一小步」的问题。有关真人效果的主张，仍留给 v4.6 的知情同意、基线、延迟异题及真实结果。
