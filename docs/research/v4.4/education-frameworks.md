# v4.4 技术框架研究｜选更好的工具，不为零依赖牺牲学习体验

核对：2027-01-01。范围：八个既有 Skill 与公开原创作品。阅读公开官方文档、版本清单及许可证；没有安装、运行新框架或完成下列对拍。下列评分是选型判断，不是性能或教学实证。

## 选型原则与交付策略

让数学图更准确、更易操作、PPT 更清楚、实验能复算的成熟依赖，应主动采用。原生 SVG/HTML/CSS 已能做好简单场景，不应为了减少依赖而重写成熟公式解析器、导航或科学图表系统。每项技术选择以具体学习障碍和可验收收益为依据；同一场景只设一个导航引擎、一个模型状态源。

- **离线单文件**：构建期可以使用任何有价值的工具；优先产出无需读者安装的 HTML。现有 [runtime 文档](../../../skills/create-interactive-courseware/references/runtime.md)已有 KaTeX 与 Reveal.js 的本地嵌入。
- **离线增强包**：确需 Python 内核、大型模型时，允许版本锁定的资源目录/压缩包、本地运行服务和清楚的启动方式。必须说明它不是双击单文件，也不等于先联网缓存后的 PWA；附无服务的核心讲解、数据与静态结果，同时不冒称运行过。
- **联网增强**：允许网站、在线大型组件、协作或 AI 辅导；明确联网功能、数据目的地、失败状态与离线替代。保留相同题 ID、语义、首答、证据边界。不因有联网版就上传学习资料；固定资源版本与散列，优先自托管、可靠本地副本（CDN 可用固定 SRI 时加完整性核验）。禁止 latest 静默升级。

## 选型矩阵

针对列出的任务，各项 1–5；益＝体验收益潜力（5 高），负＝依赖/构建/资源维护负担（5 重），A＝能以较少额外工作实现等价无障碍作答的潜力（5 易，不是 WCAG 认证），L＝离线单文件适配潜力（5 易），O＝联网增强价值（5 高）。不机械加总。重型工具在高价值场景获益再使用。许可均为所列**核心软件**，字体、模型、内容、插件、传递依赖另查。

|框架（核对版本）|任务|益|负|A|L|O|决定/许可|
|---|---|---:|---:|---:|---:|---:|---|
|Reveal.js 6.0.2 源码，2026-09-30|课堂讲课、分步推导、稳定入口|5|2|3|5|3|保留现适配器，按需升级；MIT|
|Slidev v54.0.0，2026-12-29|编写演示、课堂 PPT/PDF 多格式|5|3|3|4|5|可选独立构建线，与 Reveal 二选一；MIT|
|KaTeX v0.19.6，官网文档版本|专业行间公式、矩阵公式与引用|5|2|4|5|2|已有支持，优先构建期渲染；MIT|
|JSXGraph 1.14.4，2026-12-30 源码|真正几何约束与构造依赖|5|3|3|4|3|直接操纵数学对象的试点；MIT OR LGPL-3.0-or-later|
|D3 7.9.2，2026-12-12 源码|量测图表、证据轨迹、路线|4|2|3|5|4|按需用模块；ISC|
|Three.js r180，既有取证版|遮挡、剖面、世界与观察区别|5|4|2|3|4|空间判断需要时用；MIT|
|H5P MultiChoice 1.16.27，2026-10-13 源码|结构化测验、反馈、LMS 互操作|4|4|3|2|4|离线借题型合同，在线可选互操作；该组件 MIT|
|JupyterLite 0.9.0 稳定文档|学习者实际改/运行 Python 实验|5|5|2|1|5|可选高级计算包；BSD-3-Clause|

A 低意味着需要额外键盘、非视觉读数、焦点等工作；L 低不是不能离线，而是不能把一般部署冒称单文件。下面的验收都尚未执行。

## 八张采用卡：官方机制 → 原创实例 → 抓错方法

### 1｜Reveal.js：导航与分步推进是课件节奏，不是教学内容

核对 [版本清单](https://github.com/hakimel/reveal.js/blob/e240e175232fa2de660a02bc0d7bf5f655b159bb/package.json)、[MIT 许可](https://github.com/hakimel/reveal.js/blob/e240e175232fa2de660a02bc0d7bf5f655b159bb/LICENSE)、[分步揭示](https://revealjs.com/fragments/)、[导航配置](https://revealjs.com/config/)、[键盘](https://revealjs.com/keyboard/)、[保存状态](https://revealjs.com/presentation-state/)、[打印](https://revealjs.com/pdf-export/)及[本地安装](https://revealjs.com/installation/)。普通 HTML 不需构建服务器，外部 Markdown 另有服务需求。分步索引可将推导分为揭示层，幻灯片状态可保存恢复；它不会自动保存任意自定义答题状态。

- **采用**：已有 Reveal 5.2.1 适配器保留；上述 6.0.2 快照不代表本站已支持。讲课时用独立的页面/步骤索引；一击揭示消元动作、相应行及读出的等式，下一幕才请学生判断有解条件。长文仍优先正常纵向阅读。
- **舍弃**：自动翻页、纯装饰转场，让控件拖动或作答触发跨页；隐藏 fragment 不能泄露考试答案，PDF 分步重复页开关需单独选。
- **验收**：无解增广阵两行 (1,2|3)、(2,4|7)，揭示变换后读出 0=1；后退保留首答、锚点直达。键盘导航、文本选择/输入框与滑尺分别试，只有明确导航触发跨步；窄屏完整矩阵，减少动效直接切帧，打印区别答案/题本。冷断网打开最终 HTML 并查资源。

### 2｜Slidev：真正面向演讲与可编辑输出的创作线

[2026-12-29 的 v54.0.0 快照](https://github.com/slidevjs/slidev/commit/57995a7fab3b67df632154fa31133a716317d9ee)、[MIT](https://github.com/slidevjs/slidev/blob/57995a7fab3b67df632154fa31133a716317d9ee/LICENSE)、[动画步](https://sli.dev/guide/animations.html)、[v54 导出](https://sli.dev/guide/exporting.html)。Markdown/Vue 使用 click 状态同步播放、概览、预览与部分导出。**版本差异：**v54 文档有 slidev export --format html 单文件内联本地资源功能，不需要 Playwright。PDF/PPTX/PNG 等静态导出不保留交互。普通 PPTX 为图片；pptx-editable 将可重建项变成原生形状，SVG/Canvas/KaTeX/视频等仍可能变成图片，甚至整页回退。PDF 默认带结构标签，但逐页合并不保留标签；PPTX 字体不嵌入、实际换行可能变化。

- **采用**：如作者需要 Markdown 快速编排、成熟组件、极简演讲版及 PPT/PDF 多格式，单独选 Slidev，而不是套两层 Reveal。每页一个主问题，关键对象与符号保持可识别；v-click 只揭示新证据。给复习读者完整静态推导。
- **舍弃**：默认主题原样搬来，复杂 Vue 应用代替清楚版式；不能保证 PPTX 公式/矢量都是原生可编辑。避免导出产品遗留开发服务器、远程字体和不必要组件。
- **验收**：同内容做五幕 Reveal 与 Slidev 小样，对拍首屏、中间点击、终态、窄屏、投影与静态导出。PPTX 在实际收件端软件打开检查每页，注明栅格化元素、截图和字体环境。单 HTML 冷启动、hash 恢复、键盘与输入框互不冲突；记录构建时间、文件大小及读者是否能解释那一步，而非 Markdown 作者行数。

### 3｜KaTeX：专业、可靠且可读的公式

[官网 v0.19.6 选项](https://katex.org/docs/options.html)、[v0.19.6 软件 MIT](https://github.com/KaTeX/KaTeX/blob/v0.19.6/LICENSE)、[API](https://katex.org/docs/api)、[安全说明](https://katex.org/docs/security)、[字体项目](https://github.com/KaTeX/katex-fonts)。可构建期输出 HTML 与 MathML，解析错误可严格拒绝；默认不信任可能加载外部资源/产生原始 HTML 的命令。宏能影响后续渲染，不跨不可信用户共享宏表。字体项目代码许可与字体二进制的许可元数据分别核对，非 MIT 软件许可一言包揽。

- **采用**：既有 0.16.22 构建期渲染/WOFF2 内联路线延续，向课件、长文、论文、实验、试卷复用。编号、文字释义及图式对应比公式出现在更多页面重要。
- **舍弃**：异常命令悄悄变红留 TeX 文本、贴公式位图、未核对代数只凭渲染成功；除非实际动态公式才携带运行时渲染；不以 trust:true 输入任意学习者字符串。
- **验收**：矩阵竖线、分式负号、转置、上下标、行溢出、中文注释、打印；读屏核实矩阵次序和指数。破括号、不支持命令、恶意 HTML 必须被定位处理且不外拉资源；独立手算另验数学内容。升级前后同一稿，不自动称最新版更正确。

### 4｜JSXGraph：直接操纵数学对象，不是动画播放按钮

[package.json 1.14.4](https://github.com/jsxgraph/jsxgraph/blob/b9e4ea3ccdea20f3b2433ccbd8258f7e603e7c5b/package.json) 与官网[入门构造](https://jsxgraph.org/home/start/gettingstarted/)、[下载](https://www.jsxgraph.org/home/start/download/)、[无障碍](https://jsxgraph.org/home/documentation/accessibility/)一致。有依赖关系的可拖点、固定点、构造物可同场渲染；作者可对元素启用键控、可聚焦和动态 ARIA 标签。明确选择 MIT 或 LGPL-3.0-or-later 许可路线。

- **采用**：交互课件中的正交投影、explorable-articles 的二次型几何；有真正的对象依赖约束才需要 framework。投影足点 q 只能在 u 的直线上，拖 q 只改参数 c；同一模型更新残差、点积、数表。
- **舍弃**：整排通用工具栏，画板抢页面滚动/键盘，不把几何绘制当数学证明。不默认 MathJax/CDN 等可选请求全已消失；以本地 JS/CSS 测试真实方案。
- **验收**：u=(2,1), b=(1,3)，c=0,1,2 的残差平方 10,5,10，点积 5,0,−5。仅 c=1 垂直；换 2u 足点不变而参数减半，零方向报告无定义。拖动、键步进、输入应给同一结果；缩放不改变模型数值。读屏可读 q 和误差数表，无框架时仍据三个样本及公式作答。

### 5｜D3：数据有稳定身份，而非靠动画造科学结论

[7.9.2 清单](https://github.com/d3/d3/blob/04628441044a8259892ea722146872eb7c58a41e/package.json)、[ISC](https://github.com/d3/d3/blob/04628441044a8259892ea722146872eb7c58a41e/LICENSE)、[data join](https://d3js.org/d3-selection/joining)、[轴](https://d3js.org/d3-axis)、[本地 UMD](https://d3js.org/getting-started)。key join 可在更新时维持数据身份；尺度与路径模块可脱离 DOM 渲染。不必装整套，也不会自动产生恰当可视编码。

- **采用**：实验、论文、项目失败轨迹关联 stable sample ID、图点、数表及错误标记；比较条件时保留参考数据和单位，明确尺度是否固定。规划的真实 DAG 复杂才用节点布局；短路线清单往往更清楚。
- **舍弃**：自动调每条曲线的轴消灭差异，动画过渡当新增样本，必须 hover 才能读证据。Vue 等另一个框架管理 DOM 时只择一方渲染，另一方提供尺度或路径。
- **验收**：数据 (0,0),(1,1),(2,4) 打乱行序、删中点、恢复中点：用时间/ID 关联，同一标签不漂移。缺测断线或明确插值；不能偷补实验读数。表格键盘选中同样移动证据点；灰阶、固定比例、曲线数值独立对拍，断网验证当地模块不加载服务。

### 6｜Three.js：二维丢掉关键证据，三维才有位置

沿用[已做空间模型研究](../v4.3/v43-3d-learning-plan.md)中的 [r180 OrbitControls 示例源码](https://raw.githubusercontent.com/mrdoob/three.js/r180/examples/misc_controls_orbit.html)、[控件](https://threejs.org/docs/pages/OrbitControls.html)、[渲染器](https://threejs.org/docs/pages/WebGLRenderer)及 [MIT](https://raw.githubusercontent.com/mrdoob/three.js/r180/LICENSE)。镜头控制可限制轨道/距离/角度，WebGLRenderer 自 r163 不支持 WebGL1。它不负责物理正确或切面交线。

- **采用**：复杂遮挡、装配、剖切与空间关系必要时用真正 WebGL，命名正视、斜视、关键剖面，必要时允许自由转；世界模型、探针和观察相机各自状态。
- **舍弃**：既有俯视陷阱 SVG 已足够就不升级引擎。透明面片并非真实截面，旋镜头非变量变换；不自动转、常驻动画循环或大量外链纹理。同版核心/控件锁定，资产单独许可。
- **验收**：平面 b₃=b₁−b₂，目标 (2,1,2) 改镜头，Δ=1、无解、首答全不变；剖面分离重影。改变 b₃=1 才相容、镜头不动。GPU 不可用/上下文丢失保留同源文字、剖面、数值和首答。记录真实帧/内存耗用而非预称满帧。

### 7｜H5P：题型合同，不把整个 LMS 装进 HTML

[MultiChoice 1.16.27 清单](https://github.com/h5p/h5p-multi-choice/blob/d9c8cd3077a1728b65802ea037a085d1ec369b66/library.json)、[题型 schema](https://github.com/h5p/h5p-multi-choice/blob/d9c8cd3077a1728b65802ea037a085d1ec369b66/semantics.json)、[官方许可](https://h5p.org/licensing)。选项提示、选中与未选的反馈分别定义，组件要求核心 API、其他库与 iframe 嵌入。该组件 MIT；完整平台、依赖、内容与无障碍不可一概而论。

- **采用**：应试、辅导、课件微练习借合同：题 ID/版本、作答前帮助与提交后反馈分开，错选与漏选独立诊断。若平台确需互操作，可选择在线 H5P/LMS 输出，不影响本地独立 HTML。
- **舍弃**：移植整套 iframe UI、学习记录上报、整合外部题库或同意前持久化学习档案；现有导师六种证据状态足够，不把点击叫掌握。
- **验收**：同一多选题错误选择和遗漏正确项得到不同反馈，即使总分相同；未提交不在视觉/读屏泄题，选项次序不影响评分，提示后答对仍是辅助。若互操作，在实际 LMS 版本试导一个原创小题并检查事件语义、与本地状态一致。离线答案在 HTML 内，不做保密考试承诺。

### 8｜JupyterLite：实际运行代码，不是切预存图片

[JupyterLite 0.9.0 BSD-3-Clause](https://github.com/jupyterlite/jupyterlite/blob/v0.9.0/LICENSE)、[离线归档](https://jupyterlite.readthedocs.io/en/stable/howto/configure/advanced/offline.html)、[内核访问文件](https://jupyterlite.readthedocs.io/en/stable/howto/content/python.html)、[存储](https://jupyterlite.readthedocs.io/en/stable/howto/configure/storage.html)、[故障说明](https://jupyterlite.readthedocs.io/en/stable/troubleshooting.html)。Pyodide/Xeus 在客户端运行 Python 内核。Pyodide 默认资源/临时装包可能联网；离线归档预置指定版本包和 WASM，完整发行包可能数百 MB。文件同步依赖 SharedArrayBuffer 的正确 HTTP 响应头或 Service Worker；单 file:// 不保证工作。浏览器默认持久化设置/内容，不等同复验。

- **采用**：论文复现、虚拟实验、项目确有 Python/算法教学目标时，附最小可修改代码、真实重跑检查和可独立阅读的证据页。可选在线静态站、多文件离线包/服务或本地 Python 项目。
- **舍弃**：一行代数启动大内核；把 notebook 默认缓存输出作成功证据；在未知同意下运行远程数据/保存聊天。WASM 不支持包、真实硬件接口则说明改用本地环境。
- **验收**：理想正弦采样用零相位余弦，f=7 Hz、fs=10 Hz 样本等于 3 Hz 余弦；换 fs=20 可区分。改参数后预存旧输出标旧值，干净内核全重跑才更新；既有构建期 SHA 与数值复核继续执行。测试本地服务归档空缓存、存储拒绝、内核失败回退静表和源码；键盘能进/退编辑器并读输出。记录版本、参数、实际输入/输出、容差、运行来源；模拟不冒称量测。

## 八项技能，八种相称的体验

|Skill|组合与主任务|作者签收|
|---|---|---|
|create-interactive-courseware|Reveal/Slidev 二选一＋KaTeX；几何 JSXGraph，必要才 Three.js|每页一主判断，分步揭示因果证据，焦点和首答不因翻页丢失；数学/打印/导航分别核验。|
|curriculum-designer|DOM 时间表先用，复杂先修路线才 D3|预算、DAG 和选择由真实模型决定；短径与补基础径共同指向独立出口题，图的位置不决定先修。|
|exam-prep-coach|KaTeX/原生试卷与反馈；H5P 合同，需要时才平台适配|卷面留白，独立答后错因能定位；漏选、选错、等价答案、首次尝试分别核验，客观分不混自评。|
|explorable-articles|连续语义文章，JSXGraph/D3/KaTeX 在问题发生处解释|每一幕为前一表示不足提供新证据；静态/非视觉版仍能读完整论证。|
|project-based-learning|D3 失败轨迹，可选 JupyterLite/本地执行包|能追踪首个失败样本，学生方案修改后同标准复测；多个合规方案均可过。|
|research-paper-repro|KaTeX 明确假设，D3 对拍图，可选 JupyterLite 真重跑|同参数、单位、容差和日志；复现、反例、缺口分开，不能用图片遮误差。|
|socratic-tutor-practice|原生对话/证据状态＋H5P 式反馈，必要再局部小图|一次一问，提示不泄题，可退出或恢复；辅助与独立变式状态互斥。|
|virtual-lab-workbench|D3 观测，JSXGraph/Three.js 用于必要模型，JupyterLite 可选|一变量一观察一记录；模型、探针、镜头独立；当前计算、预存数据、真实测量分别验证。|

### 极简 PPT 的原创小样（两栈对照，待制）

不是一本书塞进小字目录，而是**一次注意力、一个动作、一个关键证据**。用同一 RC 例题比较已有 Reveal 与独立 Slidev，避免新技术和改稿内容同时变。理想零初值 RC 充电 V/Vs=1−exp(−t/τ)，τ=RC。

1. 一张电路与输出示意，问加倍 R，在原 τ 时刻电压升高还是降低；先留预测。
2. 固定 C 和源电压，两个预设改 R；同轴双曲线读出约 0.632 与 0.393，不因动态自动改轴。
3. 保留图，揭示参数和初值约束，将同一符号写回式子。下一击不改实验输入。
4. 关闭提示，初始电压换成非零，让学生识别旧式前提并写通式，而非只换数字。学生题和教师解答分开。

同一模型驱动图/式/读数，文字易扫、留白，移动端正常重排而不是小到看不见。若动画不改变判断、关键量仅靠颜色区分、题页未提交即泄露答案，拒收。用创意解决哪种表达不足，而非统一换皮。

## 实施与维护闸门

- **先做局部技术 spike**：已有 Reveal/KaTeX 与候选版本回归比较；Slidev 一个可编辑 PPT/PDF/HTML 小样；JSXGraph 一项约束几何；D3 一组数据增删重排；Three.js 仅出现新空间障碍再开；JupyterLite 一项真代码实验。保持题、模型、验收一致。记录冷启动/切换耗时、产物尺寸/包体积、依赖环境、截图、键盘、手算与失败日志；指标暂不填猜测值。
- **依赖资产表**：作者、来源、版本/锁文件/散列、许可、传递依赖、字体/资产、兼容性、构建及读者运行条件。避免安装脚本和运行期网络无意识扩大权限；独立回归后更新，不因本次核对了新版本自动升级。
- **按承诺测试**：单 HTML 冷断网空缓存从本地打开；离线目录包拆包后启动本地服务，清空 Service Worker 检查；联网增强模拟中断、登录超时及数据不能上传，必须能降级并保持题 ID 和首答。不上传私人学习材料、不把缓存截图称实时。
- **无障碍/审美皆实测**：键盘、触控、窄屏、200% 缩放、减弱动效、无色打印、真实读屏任务；检查焦点、数学符号、读数与反馈而非只查 aria 属性。若只测可访问树不能声称已读屏。功能正确不抵扣界面读不懂。
- **学习有效性另记**：框架提高表达、运行维护的潜力不证明学习增益；按[路线计划](../../roadmap-v4.3-v5.md)将数学物理核验、程序回归、人类可用性、即时/延迟学习测试分开。无真人参与则写未测。

本研究仅提供八种作品更有价值的备选工具和可执行决策，未新增技能；没有安装或复制任何外部模板、图表、题目和资产。
