# 项目架构、里程碑门控与 ADR 规范

## 1. 工程项目四要素

- **硬约束（Constraints）**：明确因果性（不得偷看未来采样）、延迟预算、边界数值稳定性（如零方差平直线不能除零）与零外部依赖限制。
- **里程碑 DAG（Milestones）**：按「基线管道 → 抗异常与延迟权衡 → 边界鲁棒性 → 报告与复盘」组织无环依赖。
- **架构决策记录（ADR）**：每个决策至少给出 2 个可行方案，写明优点、代价与为何当前场景做出某项取舍。
- **非平凡 Starter vs Reference 对拍**：
  - `starter.py` 必须可运行且通过基础检查（避免环境/签名噪音），同时在核心需求上明确失败；
  - `reference_solution.py` 必须通过全部自动检查并绑定 SHA-256。

## 2. 安全边界

`validate_project.py` 仅允许执行 `project.json` 所在目录（或其子目录）内的相对路径 `.py` 脚本，拒绝绝对路径和 `..` 穿越，并限制单次运行 15 秒超时；可选前端沙盒插件 `sandbox.widget_script` 同样强制校验安全相对路径。

### 把不可见的失败变成一份可复查的收据
对工程夹具先锁定输入指纹、事件定义、预算与顺序，再看任何实现的结果。失败报告需回答「哪个合同」「比哪条界线差多少」「在何处重看」；首个未过的指标不是时间轴第一个错点。给窗口统计标出样本量、排除项及最大贡献点；不可逐点判分的设计不强造唯一波形。保留原版与单改版，指出改好一项时失去什么。设计理由可以否决自动建议，前提是提出可复核证据。
借鉴 [Nand2Tetris Project 2 的分层合同](https://www.nand2tetris.org/project02)、[JPL 乘员舱的试验与修订](https://www.jpl.nasa.gov/edu/resources/lesson-plan/design-a-crew-exploration-vehicle/) 与 [PBLWorks 的选择、反馈、修订](https://www.pblworks.org/blog/gold-standard-pbl-essential-project-design-elements)。只借方法，非学习成效证据。
