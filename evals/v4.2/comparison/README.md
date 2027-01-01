# 陌生教材首稿对照 · 操作手册
本轮六份首稿已完成独立 AI 代理盲评：[逐稿结果、两组差异与局限](reviews/README.md)。

问题：面对**同一个**教材目录、受众和交付任务，显式使用指定版本的 Skill 是否改变这一次交付的质量？比较单位是一个独立会话的**未修订首稿**，不是学生或章节。设计是 3 + 3 的小样本描述性对照，不是学习成效试验。[母协议](../protocol.md) 的历史作品不是任何一组的样本。

## 1 · 冻结输入与分组

|文件|给谁|用途|
|---|---|---|
|[task.md](task.md)、[source.md](source.md)|两组完全相同|原任务与出版社 19 节目录定位；无教材正文、历年卷、题目答案或旧成品|
|[treatment.md](treatment.md) + 指定 Skill 文件|仅 T1–T3|显式调用；C1–C3 不接触 Skill、脚本或示例|
|[cohort.json](cohort.json)、[schema.json](schema.json)|操作员|固定模型、推理档、基线提交、两个组各三个槽、输入和 Skill 白名单的 SHA-256；结构与字段类型|
|[arm-map.json](arm-map.json)|仅操作员|组别槽与事先随机分配的匿名码；不随评分包分发|
|[rubric.md](rubric.md)|独立评审|按冻结量规做证据核验，不给两组生成者|

从 **7457c7150bbfe5ef9bdded9c1fc7d2d13c717b36** 取 treatment 的 `skills/exam-prep-coach`，仅交付 `SKILL.md`、两份 `references`、两份 `scripts` 与 `assets/icon.svg`。以 cohort 中的逐文件白名单为准；**不要传整个仓库**，尤其不要给 examples/tests、旧卷、评测/评审结果、其他样本或本目录。即使工作树的新版说明已变更，也不能替换冻结输入。要提取历史版本并核验：

```sh
# 从仓库根目录，在全新临时目录中物化，仅交付下面指定的路径
skill_tmp=$(mktemp -d)
git archive 7457c7150bbfe5ef9bdded9c1fc7d2d13c717b36 \
  skills/exam-prep-coach/SKILL.md skills/exam-prep-coach/references \
  skills/exam-prep-coach/scripts skills/exam-prep-coach/assets | tar -x -C "$skill_tmp"
python evals/v4.2/comparison/verify.py --check-skill "$skill_tmp/skills/exam-prep-coach"
```

## 2 · 六个全新会话，登记首稿

1. 两组均用 **gpt-6.2-astra / medium**，全新上下文、不继承亲代对话，不展示量规或现有作品。两组使用相同生成工具、时间/输出预算、交付路径约定，唯一计划差异是 treatment 增加上述 instruction 与允许的 Skill 文件。在独立、空白工作目录生成，不交叉读稿、网络搜索或使用题库；如环境只做到独立会话/目录而非系统级隔离，按此报告局限。
2. 记录真实会话的唯一公开代号、实际观察的 UTC 开始/完成区间及其来源。计时若含分派、排队或回传，用 `timing_source` 明说；不得把批次观测窗说成每份模型净耗时。代号只对应一次实际调用，不公开私人会话标识。供独立核查需另保留受控的真实回执。不要以六个副本、重试挑选或旧稿填满六槽。
3. 每个槽只顺序登记一次。取会话直接产生的原始 HTML 文件；若只返回文本，照原字节/原文本保存（含围栏或截断，不修 HTML），并在研究说明中报告采集媒介。工具产生的文件优先于助手对它的描述。拿不到原稿就保留 pending，列明原因，不补写、不换更好稿。
4. 将下列占位符替换为**实测数据**，对 `C1 C2 C3 T1 T2 T3` 分别执行。登记先校验再原子追加，写 `runs/<slot>/{draft.html,receipt.json}`；校验时重新读字节。该机制和版本记录能发现一般篡改，不是第三方签名、精确计时认证或隔离证明。

```sh
python evals/v4.2/comparison/verify.py --register C1 /path/to/original.html \
  --session-id '<unique-public-receipt-alias>' --model gpt-6.2-astra \
  --reasoning-effort medium \
  --started-at '<actual-UTC-start-or-lower-bound>' --ended-at '<actual-UTC-end-or-upper-bound>' \
  --timing-source '<who observed which event(s); any queue/dispatch included>'

python evals/v4.2/comparison/verify.py --allow-incomplete
python -m unittest discover -s evals/v4.2/comparison -p 'test_verify.py'
```

已封存的六份首稿由 CI 运行 `python evals/v4.2/comparison/verify.py --sealed`：按固定槽顺序核对六份原回执的聚合指纹，再按各自回执核对 HTML、输入与匿名表；丢失整槽、连同回执替换首稿，均不通过。该检查只验证登记材料，不是评分或身份认证。生成模型及推理档是操作员从六次启动调用观测到的设置，不是验证器自动探测；复现登记须分别显式传入。

`--allow-incomplete` 仅允许**尚无记录**的槽；坏哈希、半个记录、重复会话、逆序时点、非固定模型仍失败。默认验证必须 6/6。登记的是产出，不是过关。六个观测回执不等于六份可用 HTML。验证单列具有完整 HTML 文档外壳的数量与相同 SHA-256 的槽；这不是执行测试。缺完整外壳（含原始围栏/截断/失败消息）或重复原稿字节都保留，不另抽样，不导出可评分盲包或计算对照分数；如确为独立但相同的输出也应如实报告。即使完整也不自动产生分数。测试中的临时样例不进入正式数据。冻结脚本不会自动启动或付费调用任何模型。

## 3 · 匿名分发、封存评分、揭盲

```sh
# 目的地必须在比较目录之外、不存在、且父目录已存在
python evals/v4.2/comparison/verify.py --blind-out /tmp/linear-algebra-blind
# 评分者填写独立副本，在查看 arm-map 前封存；操作员在六稿齐备后揭盲
python evals/v4.2/comparison/verify.py --review /path/to/locked-review.json
```

匿名包只含按无意义随机码命名的六份原稿、共同输入、量规与**空白**评分模板；不含分组、生成回执、运行顺序或 Skill。仅给评分人此包，而非仓库地址。按匿名文件名顺序评，先自行重算题，再对照稿内答案。不要告知身份、向模型追问或修订。若检测到草稿直接写有已知生成者/Skill 标识或显式组别标签，导出与直接评分入口均拒绝，**不改首稿**；模板和文风仍可能泄露身份，记录猜组情况，不宣称完全双盲。导出的 HTML 是待测资料，须在无账号、断网、隔离的浏览器环境查看。

每份独立评分单包含评审角色（`teacher` 或 `ai_proxy`）、标识、盲态声明、六个匿名码、对应稿件 SHA-256、八项量规的分数/证据、致命错误与盲态备注。各维 0–2；未测写 `null` 并说明原因。教师亲审、独立 AI 代理、学习者前后测是**三种不同证据**；工具不认证身份，不把自动测试或同会话自评冒充教师。实际评分前，各组均无分数。只由操作员对已封存文件运行 `--review`；不合并多个评审类别。报告列出所提交评分单的 SHA-256；指纹能检查之后的改动，不证明提交前已盲审。若缺测，不输出两组合计；全部实测才输出原始描述分，并始终同时显示各项与致命错误。报告分组每一稿与错误出处，不外推“稳定提升”、显著性、真实校考成绩或学习增益。
