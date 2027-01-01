# v4.3 开源选型：用六个可迁移机制，而不是新增六个依赖

**结论**：保留 v4.2 的单文件离线交付。采用两条创作指令与一个质评分工；在原生 SVG/HTML 里实现最小交互。暂不安装全局 Skill、外部 CLI 或绘图库，不加载 CDN、第三方字体或账号服务。下面的版本是读取的**上游提交或包文件声明**，不是声称最新发行或已在本项目跑通。调查读取了实际提示、示例声明与 API；没有执行上游脚本，没有进行用户实验。

**与现状的差额**：本库基线 `a196300`，`visual-design.md` 已经要求同一难点画两种解释而不是换色；`visual-research.md` 已用 Observable Plot Marks、IBM、Distill 等解释视觉层级；`annotation-layout.md` 已引用 Penrose 分阶段防碰撞；`visual-editorial-review.md` 已规定同状态截图复核。`socratic-tutor-practice` 更已有六个证据状态及提示后不算掌握的规则。不要把这些伪装成 v4.3 创新。**新任务是让陌生作者在旗舰课件留下可复查的决策，并跑出错例。**

### 1. Jane Street · Socratic Tutor｜教学 Skill，提示策略借鉴

固定提交 `45a7e47`：[实际 SKILL.md](https://github.com/janestreet/agent_skills/blob/45a7e47ad18b692e0df94df5619bc38b482f3d51/socratic-tutor/SKILL.md) · [MIT](https://github.com/janestreet/agent_skills/blob/45a7e47ad18b692e0df94df5619bc38b482f3d51/LICENSE.md)。上游区分一次性问答与持续辅导；追问后停下等答；连续卡住后示解并换角度重测，升等级需不止一次独立证据，其中至少一次不紧跟提示。
- **迁移**：同一错题给「直接看解释」与「问我一个问题」两路。辅导第一次只显示能区分两种错误的一问；模拟直接讲解后，保持 `guided_only` 或相应未独证状态，转向新条件。上游面向对话模型；离线页用作者编好的有限分支，不假装能判懂任何文字。不移植 0–5 分和无限问下去的行为。
- **最小验收**：分别演练“只想查定义”“提示后对”“隔一题无提示变式对”。第一条不被拦去考试；第二条不升迁移；第三条按本库原有前置条件记录且可还原题号/是否使用提示。一个回答未交前不堆两问。

### 2. Anthropic · frontend-design｜美术指导 Skill，采纳创作机制

固定提交 `719bc4d`：[实际 SKILL.md](https://github.com/anthropics/skills/blob/719bc4d770751e89b8937629f83a2f87bcdef070/skills/frontend-design/SKILL.md) · [该子目录 Apache-2.0](https://github.com/anthropics/skills/blob/719bc4d770751e89b8937629f83a2f87bcdef070/skills/frontend-design/LICENSE.txt)。这版提示从受众、主要任务、对象本身确定首屏；章节号、边框、标签须真有结构含义，并要求检查实际画面。不是“用某款字体即可去 AI 味”的色板。
- **迁移**：在现有双草图后加一道删减追问：“遮住书名与章名，第一眼还能指到本题要比较的对象吗？删掉哪个元素完全不影响这个判断？”消元课第一眼见同一行的系数和右端、行列式课第一眼见变形前后顶点顺序；不是把同张仪表盘染两种颜色。书名、微弱文字纹理、重点色不是证据。
- **最小验收**：给盲审者无章名的两张初态图；让其分别指出哪个量变、哪个对象须保留、下一步能做什么。只答“专业/高级”没有完成任务。保留系统中文字体与印刷可读性；不执行上游对设计工作室风格与字体的偏好，不转载其案例或字库。

### 3. Paul Bakaus · Impeccable｜AI 设计工具，采纳分工，不接入 CLI

提交 `e614994`（[包文件 4.13.22](https://github.com/pbakaus/impeccable/blob/e61499416c2ba80859b505233b423997b538ab8e/package.json) · [Apache-2.0](https://github.com/pbakaus/impeccable/blob/e61499416c2ba80859b505233b423997b538ab8e/LICENSE)）。[源提示](https://github.com/pbakaus/impeccable/blob/e61499416c2ba80859b505233b423997b538ab8e/skill/SKILL.src.md) 区分阅读/操作与宣传/体验界面的设计力度；[实际 critique 流程](https://github.com/pbakaus/impeccable/blob/e61499416c2ba80859b505233b423997b538ab8e/skill/reference/critique.md) 将视觉判断与检测/浏览器取证隔离，避免检测结果事先给视觉判断定调，并让审查目标固定。
- **迁移**：复用现成截图包，视觉读者不先读检测日志，只写“我认为哪个量等于谁，依据在哪”；另一位只核数据、遮挡、键盘、打印和答前泄露。最后按同一状态/区域合并。冲突例：直角标注没遮字，却画在错误落点，几何可读性失败，不能拿布局测试通过推翻。操作页删冗余，重要反例允许一幅大图。
- **最小验收**：在无害测试副本造“脚点外但仍有直角”与“窄屏单位被切”各一例，分别能被对应路径发现；同版本截图，修复后实际复读。若只完成单人单流程标出来，不称盲审/双评。不要视上游美感分、反 AI 检测、遥测、安装流程或“具备用户学习增益”为本课要求。

### 4. JSXGraph｜受约束的数学绘图，原生等价实现优先

提交 `b9e4ea3`：[包文件 1.14.4](https://github.com/jsxgraph/jsxgraph/blob/b9e4ea3ccdea20f3b2433ccbd8258f7e603e7c5b/package.json) · [README 的 MIT / LGPL-3.0-or-later 双许可说明](https://github.com/jsxgraph/jsxgraph/blob/b9e4ea3ccdea20f3b2433ccbd8258f7e603e7c5b/README.md) · [MIT 正文](https://github.com/jsxgraph/jsxgraph/blob/b9e4ea3ccdea20f3b2433ccbd8258f7e603e7c5b/LICENSE.MIT)。[glider 的原始示例和类型说明](https://github.com/jsxgraph/jsxgraph/blob/b9e4ea3ccdea20f3b2433ccbd8258f7e603e7c5b/src/base/point.js) 将可动点投到所属几何对象，不是任意拖一张点状贴图。[API](https://jsxgraph.org/docs/Glider.html)
- **迁移**：学生在投影课拖的是“任意候选脚点”而不是正确答案。唯一状态为 c，键盘步进或拖动映成同一 c，图、坐标和残差同算；真垂足是另一个派生事实，揭晓时才标。原生 range + SVG 已足够；只有未来反复遇多对象依赖且有离线体积预算才试封装库。
- **最小验收**：u=(2,1), b=(1,3)，c=0/1/2 时 q=(0,0)/(2,1)/(4,2)，误差平方为 10/5/10；仅 c=1 标直角，且残差为零时不画直角。拖到线外再松手也只能落在线上；关闭鼠标、打开 390px 页面仍能键盘到达上述三态。不用控件/标签位置作为真值。

### 5. Observable Plot｜按同一条数据联动，别只显示漂亮 tooltip

提交 `fddb8ce`：[包文件声明 0.6.19](https://github.com/observablehq/plot/blob/fddb8ce10b4a7dc459038321178d02ffa53dc2e8/package.json) · [ISC](https://github.com/observablehq/plot/blob/fddb8ce10b4a7dc459038321178d02ffa53dc2e8/LICENSE)。[实际 pointer 文档及多曲线示例](https://github.com/observablehq/plot/blob/fddb8ce10b4a7dc459038321178d02ffa53dc2e8/docs/interactions/pointer.md) 中 pointerX 优先沿横轴找最近样本，纵向可用于区分并列点，焦点变化发 input 并将该数据赋给 plot.value。这比本库此前只引 Marks / Legends 更具体。
- **迁移**：行列式变式把“指到哪里”转成原始样本 ID，图形、表格和式子订阅同一条数据；悬停只预览，提交才记录作答；键盘三键/行按钮与点击同路。不是在各窗按像素分别估一个值。样本稀疏时写清“就近选取”而非声称连续观测。
- **最小验收**：在 det=−1 和 +1 绝对值相同的两行来回切，几何方向、行高亮、带符号数与该 ID 始终同切；键盘与鼠标同结果，打印不会留下仅在 hover 才出现的必要信息。实现仅三态无需接入 Plot 和 D3；未来如引入须核每个依赖、离线包与许可。

### 6. Penrose｜关系先于画法，借规范不引优化器

提交 `d46d92b`：[core 包文件 3.3.1](https://github.com/penrose/penrose/blob/d46d92b7b39c6ef6539a38e8a8f7472ebb5d0502/packages/core/package.json) · [MIT](https://github.com/penrose/penrose/blob/d46d92b7b39c6ef6539a38e8a8f7472ebb5d0502/LICENSE)。[原始三语言集合示例](https://github.com/penrose/penrose/blob/d46d92b7b39c6ef6539a38e8a8f7472ebb5d0502/README.md) 把有哪些关系、这个实例有哪些对象/断言、如何画开；Style 中包含/不交与标签尽量居中是不同要求。[原作者约束教程](https://penrose.cs.cmu.edu/docs/tutorial/predicates)
- **迁移**：比原有的分阶段挪标签再多一步，把三件事写在图作者用的测试夹具里：“模型事实：当 t=0 三点共线”“不可违背：不得显示顺/逆方向”“可让步：标签移到右侧/改放图下”。同一事实在桌面、手机与打印用不同排版，不改变点和秩。无需创建三种 DSL；求解器给出漂亮布局也不是数学证明。
- **最小验收**：对 t=–1、0、+1 改字号、视口与模式，独立代数真值和标志都不变；t=0 时图上不会存在假面积或方向箭头。若小屏放不下先挪标签/加注释，不能移动顶点“让图好看”。

## 首个投入试验（建议，不是已完成结果）

在一章而非八个 Skill 全铺：取第 4 章投影的相同目标，做 A「候选脚点尺」与 B「误差平方随系数变化」两张原创静态草图，选 A 做离线可运行样片。生成前给作者一句实际提示：“先列唯一自由量、正确答案何时可见、哪种状态必须禁止；再给两种不同编码、各自会误导谁。只实现一种。”用 3 数值 + 零残差变式、390px 键盘、灰阶打印、独立盲读/技术核验和无提示迁移题做小门槛。通过后把**确实帮到作者的动作**回写对应 Skill 的现有参考页；没有改进就保留现状。上游各自许可适用于相应文件，不能一并视为示例媒体、外链字体或教材授权；本备忘只引用一手链接、构造原创教例。
