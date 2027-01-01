# DeepTutor 与 OpenMAIC：离线教材作品真正该借什么？

**结论：优先借两种记账方式，不借两个服务器。** DeepTutor 把“原来怎么答、老师帮过什么、后来在哪一道新题上独立答出”分开；OpenMAIC 把“本页现在是什么状态、上一次渲染显示什么、作品哪个版本过了哪条测试”分开。把这两种区分落到我们的图、追问和反馈上，比增加聊天窗、班级角色或技术栈更有价值。以下是研究与设计建议，不是 v4.4 已实现清单。

## 取证范围

截至 **2027-01-01 07:43 UTC**，查询官方仓库、release、默认分支提交、文件树、选定实现与上游测试源码，并对一处模型边界独立复算。没有安装/运行上游产品、请求推理服务、操控真实课堂或招募学生；这里的“实现”意为读到源码，不代表功能经动态复现。本文不分发上游代码、模板、媒体或教材。

| 项目身份 | 版本指纹与近期变化 | 许可与排除项 |
|---|---|---|
| 香港大学 HKUDS 的 [DeepTutor](https://github.com/HKUDS/DeepTutor)，不是同名的早期物理智能辅导项目 | [发布 v1.8.0，12-29](https://github.com/HKUDS/DeepTutor/releases/tag/v1.8.0)。读的是默认分支 [main@17cedeca](https://github.com/HKUDS/DeepTutor/commit/17cedeca45733c339b808819eb1f720ad6f00e72)，不是把 main 当 release：最新改动是 README 赞助商，先前也有 README 修改与 Windows 窗口锁测试修订。 | 根 [Apache-2.0][Dlic]；EduHub 各条目另查元数据。如研究的凸透镜条目标注 Apache-2.0；未纳入其源码、图片、图案，更不把某个条目许可推及所有第三方素材。 |
| 清华 THU-MAIC 的 [Open Multi-Agent Interactive Classroom](https://github.com/THU-MAIC/OpenMAIC)，不是复刻项目，也不是旧的 [MAIC-Core](https://github.com/THU-MAIC/MAIC-Core) | 当时最新为 [v1.8.1，01-01](https://github.com/THU-MAIC/OpenMAIC/releases/tag/v1.8.1)，与 [main@738fc83e](https://github.com/THU-MAIC/OpenMAIC/commit/738fc83e534c7f647a75f42f071107f0eae07f5d) 相同。v1.8.0 抽出服务端 Runtime，1.8.1 将工作台默认改为直接写页。紧邻发布的修订还包括浏览器兼容性与只读课堂不触发保存。不能拿旧版本的生成流程画当前架构图。 | 根 [MIT][Olic]；抽查 DSL、renderer、editor 包的 LICENSE 也是 MIT；[仓库许可段][Oread]要求另看捆绑组件，不能把根 MIT 当作对用户输入、模型生成媒体、字体的授权。 |

## 1. DeepTutor：最强之处不是“能聊”，而是可以回到原答

**一次学习行动如何走过系统。** 发布页描述工作区切换、Chat/Learning/Resources 等入口、聊天中嵌入互动页，这是界面设计，不是学习成效。[通用对话循环][Dloop]把工具结果放回同一轮上下文；需要问学生时暂停，收到回答才续，预算耗尽有收尾分支。进入掌握路径后，[专项 pipeline][Dmaster]准备与当前课相关的资料包、工具与知识库检索上下文；[只读记录工具][Drecord]按知识点及记录号回取题干、原答、结果、反馈和会话，翻页或展开详情要对齐路径修订号。缺字段是“未知”，不是“没答”。[可读记忆文件][Dmemory]用稳定条目标识及来源脚注联系较长时期的摘要；摘要不是评分依据的替身。

- **可借：同题补空不算新题。** [掌握路径回归用例][Dgate]检查已提示的答对不能挣得独立通过；已部分答对后补完原题，与另出一题后独答不是同一证据；撤销支撑证据应影响相应状态。在我们的应试课里，学生把自由变量方向写对却漏特解，下一问应问“哪个向量负责把右端从零移到给定值”，不该把两次回答拼成一次独立满分。已能直接查答案者仍可跳过，不伪造通关。
- **可借：资料与学生证据分开。** 概念解释指向材料和条件，针对性追问指向刚才的原答。这解决了“我知道教科书怎么说，但没听懂你为什么会错”。没确证的误解，只能作为要用一道辨别题排除的候选，不能写进永久标签。
- **不借：跨聊天画像、多个索引、模型供应商、技能市场作为默认依赖。** 独立 HTML 可用一个课内小记录完成同样的教学决策，未同意不跨课程收集；暂存、导出、清除分别标明。没有原答时显示“还没有证据”，不恢复人工想象的历史。

**生成图和验收图是两回事。** [入口实现][Dviz]有一个容易误读的分叉：一般互动可视化走共享聊天引擎，须提交有效画布载荷；选择 Manim 等指定渲染模式才走其专用子流程。[分段 pipeline][Dpipeline]提供分析、生成、修复；不要把“所有可视化固定三智能体流水线”当现状。[查看器][Dviewer]用仅允许脚本的沙盒 iframe；[表单规则][Dform]还专门检查依赖默认提交的交互。这样的结构验证能抓到“画出来却交不了”，不能抓到透镜算式或物理边界错。

**显微镜案例：同一件优秀交互也可能把近似画成定理。** [EduHub 凸透镜实物源码][Dlens]让物距、焦距、三条光线、像和读数在同一视野变化，有具名典型位置，优于只给一个抽象滑条。值得质疑的是约第 440–448 行：用 `|u−f| < 2.5` 判断在焦点，将像距设为无穷。取源码允许的 **f=80 cm，u=82 cm**，严格薄透镜关系给 **v=80×82/(82−80)=3280 cm**；这是有限实像，即使像远在当前画幅之外。源码判断却进入无穷分支。这是**源码推断与独立算例，不是浏览器复现**。设计应分开“理想模型的奇点”“这个窗口看不到”“接近到仪器也许分不出”；不要为让动画好看改写模型。这里只借视觉组织与反例，不借图形或界面皮肤。

## 2. OpenMAIC：把教案变成场景，但要让学生保持主语

**从作者到课堂。** [v1.8.1 工作台写页契约][Oauthor]把一页的类型、真实内容和接下来播放的动作一起写入，成功写入才形成检查点；中断先列出现有页，修错不重复插页。设计面与播放面分开：旁白指向显式的图元 ID；给新互动时要求在初始与改变后发布学习者可见状态；讲解不能用未来才出现的读数。以上是**作者提示/工具协议**，不是每份生成品遵循它的保证。播放时，[课堂导演][Odirector]从此刻场景取得只读证据，按次限制角色委派并可结束或交回学生；工具层不是把几位虚拟同学放在屏幕上同时说话。我们可把“教师、反例提出者、检查者”作为出稿/审稿职责，不增加学生端人物。

**读数不等于屏幕现状。** [互动状态取证][Ostate]区分当前控制状态和最后完成渲染的产物，识别过期或不存在的观察；拿不到状态时只能谈一般规则，不能拿初始值、过往值填空。[生命周期 E2E 源码][Olife]覆盖旧回复迟到、页面替换及没有观察接口等场景。移植到本地甚至不用协议：两个短字段“待运行的设置”与“这次读数的条件”就够。比如上次在 A 下采了峰，刚把旋钮拧到 B 但没重新运行，图注仍说 A，下一步得让学生决定是否重测；绝不能改图注而把旧峰冒充新峰。

**美术与学法：只把有教学意义的动作留下。**

| 可核查的上游做法 | 我们该做的取舍 |
|---|---|
| [预测—观察—解释的作者技能][Opoe]要求先留预测及理由，观察后才允许解释，防止题目反馈、旁白、缩略图把答案提前说穿。这是指引，不是所有课都自动执行的状态机。 | 把范围扩大到我们自己的首屏、旁注、打印层、替代文字和隐藏答案的焦点顺序；可直接查阅，但“查答案”不能同时登记为独立诊断。**不要为了不剧透而删除必要的无障碍信息**；应把等价材料放在同一教学时点。 |
| [深交互技能][Odeep]将操纵何物写进任务；[弹出纸书][Opaper]把旅程中的揭片、拉签、翻页绑定到不同地点/过程；[手帐风格][Ojournal]则将视觉处理与原本教案分开。 | 在必须发现遮挡/层间关系的地方试“翻开一层看证据”；若仅因页面太满而把定义塞在贴纸后就删。对一个主题画“剖开见证物”和“连续实验台”两张原创草图，比较哪个让第一次读的人能直接指出理由，不复制其纸型、图集或模板。 |
| [互动库清单][Olibs]把 Three.js、KaTeX 等具体版本集中声明并约束加载路径。服务部署能提供库不等于保存一页就可离线。 | 先用两幅正交图证明歧义；只有附加视角真的改变可辨别性才用 3D。几何对象、相机、测量探针分状态；正文有键盘与静态双视图，去动效仍可作答。自包含作品默认不用三维引擎；真需要时单独核版权、大小及断网冷启动。 |
| [白板视觉评分器][Oboard]给截图看中文、公式、标签遮挡、布局和前后板书是否覆盖。 | 拿它当找毛病的清单，而不是阈值。给盲审者“请指出这一问由哪两处可见差异确定”，再遮住图或去色重做；若评分很高却无法完成此动作，作品仍退稿。 |

**离线能力必须分项说。** [服务端导出器][Oexport]确实会组装离线 HTML，并不是网上课的截图；会估算再按最终大小复核，体积超限可切换为 HTML 加资产 ZIP，缺失媒体记录为通知。[离线测验][Oquiz]能本地判选择题，开放回答不在离线评分；[PBL 播放页][Opbl]呈现项目静态简报，而非离线运行整个导师沙盒。因此不该断言它“不支持离线”，也不该断言“导出等价于在线”。本项目比它更窄的承诺反而应更硬：核心模型、独立题、记录回看在断网单文件完成；不能本地判的开放理由交给分项自核/教师，不放假按钮。

**项目从故事走向验收。** [PBL 状态转换][Otrans]中的实施版本被视为通过之前，要核对测试状态、代码产物 ID、工作区修订号。足以推翻“改了作品还能用旧测试成绩”的假完成。可借的是版本绑定，不是终端、实时导师、云沙盒或复杂角色组。项目可以做得很短：先预测改滤波参数会牺牲什么，提交一份修订，再拿同一条输入序列检验，不让助手代答。

## 3. 如何落到八个 Skill，而不是复制已有 v4.3

[本地 v4.3 基线](../../v4.3-methodology.md)已经有双草图、先修与独立出口、3D 投影歧义、首答/辅助答区分和各自的回归。下面每项是**可做的增量**，也有删去而不做的判据；各 Skill 自行采用，不加共用平台，不要求每个主题都有八种作品。

| Skill / 动工位置 | 最小可交付切片 | 正例验收 / 反例拦截 |
|---|---|---|
| create-interactive-courseware / 分镜与制图 | 每个必须换视角的结论关联一个“证据点 ID + 有效时点”；无图独答前先教最小符号。 | 相机转动应保留世界点、读数和键盘静态见证；侧视链接若仍指向旧场景只能说未知。给一个二维已足够的题，应主动不做 3D。 |
| socratic-tutor-practice / 学生回答后 | 一个答对但理由不明确的分叉；追问学生上次给出的那个证人，而非复述概念。初学不会可先看一步再回来。 | 不同理由触发可区分的下一问；同一道提示后答对只记修订。无证据不诊断，也不强迫学生纠正原本合理的解释。 |
| exam-prep-coach / 学习转考试 | 为原题补答 A 与独立新题 B 建交接条。题号、是否看过提示、独立步骤分分别记。 | A 补完可有学习反馈，B 不漏显示其答案；把 A 的辅助满分冒充 B 的首答或把未答零分写成能力结论，都应失败。 |
| curriculum-designer / 分流与回归 | 同一易错答案设置两种不同起因，先问一个区分问题再排下一站；允许赶时间跳过，标“跳过，未验证”。 | 原因未区分时列出不确定而非硬分流；关键站跳过不能给“已掌握”。两种路径都到一题相同标准的新独立出口。 |
| explorable-articles / 段落到见证 | 一段文字只点向一个此刻存在的图元，明确上一次绘成/下一次将绘；翻层、对照或笔记手法只有确实揭露关系时用。 | 关掉自动播放、窄屏、去色仍可定位；故意让正文引用上一次的数，即便整页对齐也退稿。去掉贴纸不损失推理就删贴纸。 |
| virtual-lab-workbench / 取数动作 | “待测参数”和“刚采读数”并列；加一处模型奇点对靠近但不等于奇点的对照。 | 对近焦例应报有限但在视野外，与恰在焦点不同；只改输入但未重测不得改旧记录，模拟数不标实测。 |
| research-paper-repro / 图与来源 | 选一处论断，列原文位置、当前复算条件、图中可见事实、仍不能推出什么；切条件后保留旧结果身份。 | 用同源数据重画应标重画，换参数给独立修订号；材料缺失只建空槽，不能填作者未报告的数、也不能把旧图当新实验。 |
| project-based-learning / 发布成果 | 只做“待提交修订→验收输入→结果收据”三步，以内容修订而非点击次序绑定结果。开放方案共用合同。 | 修订 A 通过；做不影响该指标也仍须重新核 B，旧收据留给 A。若拿两套不同输入作比较，不能归因给新算法；不自动替学生完成提交。 |

**排期建议。** 第一刀只做“同题补全 vs 新题”和“调整后还没运行”，各一个正向和一个故障注入；两项都能用几行状态表达而非新产品。第二刀才试一组能实测定位的叙事视觉与项目修订绑定。若现有流程已经留下同等证据，优先加针对错误实现的测试而不是再发明名词。需求若真的变成长期跨端导师，另立可选服务项目，不当作本体升级必需条件。

## 4. 研究证据能走多远？

- **DeepTutor**：[团队最新版技术报告，§7–8](https://arxiv.org/html/2604.26962v4)的 TutorBench 含 30 个知识库、90 个构造的学习者画像、270 个任务；模型扮演学生，依据资料绑定误解，另行评判教学与练习。适合把“同问不同错因”的产品回归跑在相同条件下，**不能**据此说真人理解更深或一个月后仍会，作者亦明确指出缺长期外部测量。不要引用同名旧项目的真人学习数据替它背书。
- **MAIC**：[作者在 JCST 的研究](https://jcst.ict.ac.cn/article/doi/10.1007/s11390-025-6000-0)报告 500 余名学生、10 万余条记录；[早期论文 §5](https://arxiv.org/html/2409.03512v1)区分模块测试、课后一周期末、技术接受度与自报高阶思维。聊天行为与成绩相关，不是把不同学生随机分配给“有无 AI 同学”的效应；高阶思维自评也不是独立能力测量。这是 MAIC 课程的经验材料，不是 OpenMAIC v1.8.1 导出作品、更不是我们的 HTML 的效果试验。
- **本仓库可分三步核实。** ①确定性回归：给东西、换条件，数值和状态是否诚实？②零基础可用性：给此前不会的一位学习者，不现场补充，记录第一处做不下去的位置和看错的证据；不把一人试用写成普遍增益。③若要比较学习效果，再预先设计同等时长的对照、不同表面的迁移题和延迟测量，区分流失、提前看提示与独立答案，取得同意。前两步再漂亮也没有替代第三步。

[Dlic]: https://github.com/HKUDS/DeepTutor/blob/17cedeca45733c339b808819eb1f720ad6f00e72/LICENSE
[Dloop]: https://github.com/HKUDS/DeepTutor/blob/17cedeca45733c339b808819eb1f720ad6f00e72/deeptutor/agents/loop/agent_loop.py
[Dmaster]: https://github.com/HKUDS/DeepTutor/blob/17cedeca45733c339b808819eb1f720ad6f00e72/deeptutor/capabilities/mastery/pipeline.py
[Drecord]: https://github.com/HKUDS/DeepTutor/blob/17cedeca45733c339b808819eb1f720ad6f00e72/deeptutor/capabilities/mastery/record_tool.py
[Dmemory]: https://github.com/HKUDS/DeepTutor/blob/17cedeca45733c339b808819eb1f720ad6f00e72/deeptutor/services/memory/document.py
[Dgate]: https://github.com/HKUDS/DeepTutor/blob/17cedeca45733c339b808819eb1f720ad6f00e72/deeptutor/learning/tests/test_mastery_pass_and_partial_completion.py
[Dviz]: https://github.com/HKUDS/DeepTutor/blob/17cedeca45733c339b808819eb1f720ad6f00e72/deeptutor/agents/visualize/capability.py#L113-L136
[Dpipeline]: https://github.com/HKUDS/DeepTutor/blob/17cedeca45733c339b808819eb1f720ad6f00e72/deeptutor/agents/visualize/pipeline.py
[Dviewer]: https://github.com/HKUDS/DeepTutor/blob/17cedeca45733c339b808819eb1f720ad6f00e72/web/components/visualize/VisualizationViewer.tsx
[Dform]: https://github.com/HKUDS/DeepTutor/blob/17cedeca45733c339b808819eb1f720ad6f00e72/deeptutor/agents/visualize/form_validation.py
[Dlens]: https://github.com/HKUDS/DeepTutor/blob/17cedeca45733c339b808819eb1f720ad6f00e72/eduhub/interactives/HKUDS/optics-lens-lab/index.html#L440-L469
[Olic]: https://github.com/THU-MAIC/OpenMAIC/blob/738fc83e534c7f647a75f42f071107f0eae07f5d/LICENSE
[Oread]: https://github.com/THU-MAIC/OpenMAIC/blob/738fc83e534c7f647a75f42f071107f0eae07f5d/README.md#license
[Oauthor]: https://github.com/THU-MAIC/OpenMAIC/blob/738fc83e534c7f647a75f42f071107f0eae07f5d/lib/server/agent-runtime/page-authoring.ts
[Odirector]: https://github.com/THU-MAIC/OpenMAIC/blob/738fc83e534c7f647a75f42f071107f0eae07f5d/lib/chat/pi/director-loop.ts
[Ostate]: https://github.com/THU-MAIC/OpenMAIC/blob/738fc83e534c7f647a75f42f071107f0eae07f5d/lib/chat/pi/interactive-state-evidence.ts
[Olife]: https://github.com/THU-MAIC/OpenMAIC/blob/738fc83e534c7f647a75f42f071107f0eae07f5d/e2e/tests/interactive-observation-lifecycle.spec.ts
[Opoe]: https://github.com/THU-MAIC/OpenMAIC/blob/738fc83e534c7f647a75f42f071107f0eae07f5d/skills/agent-runtime/predict-observe-explain/SKILL.md
[Odeep]: https://github.com/THU-MAIC/OpenMAIC/blob/738fc83e534c7f647a75f42f071107f0eae07f5d/skills/agent-runtime/deep-interactive/SKILL.md
[Opaper]: https://github.com/THU-MAIC/OpenMAIC/blob/738fc83e534c7f647a75f42f071107f0eae07f5d/skills/agent-runtime/papercraft-genui/SKILL.md
[Ojournal]: https://github.com/THU-MAIC/OpenMAIC/blob/738fc83e534c7f647a75f42f071107f0eae07f5d/skills/agent-runtime/journal-style/SKILL.md
[Olibs]: https://github.com/THU-MAIC/OpenMAIC/blob/738fc83e534c7f647a75f42f071107f0eae07f5d/packages/@openmaic/generation/src/interactive-libraries.ts
[Oboard]: https://github.com/THU-MAIC/OpenMAIC/blob/738fc83e534c7f647a75f42f071107f0eae07f5d/eval/whiteboard-layout/scorer.ts
[Oexport]: https://github.com/THU-MAIC/OpenMAIC/blob/738fc83e534c7f647a75f42f071107f0eae07f5d/lib/server/course-export/offline-page.ts#L282-L349
[Oquiz]: https://github.com/THU-MAIC/OpenMAIC/blob/738fc83e534c7f647a75f42f071107f0eae07f5d/lib/standalone-player/scenes/QuizScene.tsx#L105-L153
[Opbl]: https://github.com/THU-MAIC/OpenMAIC/blob/738fc83e534c7f647a75f42f071107f0eae07f5d/lib/standalone-player/scenes/PblScene.tsx
[Otrans]: https://github.com/THU-MAIC/OpenMAIC/blob/738fc83e534c7f647a75f42f071107f0eae07f5d/lib/pbl/v3/domain/orchestration/transition.ts#L867-L885
