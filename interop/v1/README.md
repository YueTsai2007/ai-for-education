# 一张学习书签

一份文件只带一个学习事件，明确申请、选站和作答的区别。此协议不认证学生身份、来源真实性、学习效果或长期掌握，不与 xAPI、Caliper 或 LMS 声称兼容。不要求服务器、账号、跨页共享存储或运行时依赖。

## 打包和核验

```sh
python interop/v1/pack.py --sync-skills
python interop/v1/pack.py --check --sync-skills
node interop/v1/test.cjs
python interop/v1/test_browser.py
python interop/v1/test_roundtrip.py
```

规范源为同目录的 `catalog.json` 与 `core.js.in`。打包生成同目录 JS 和应试、规划、辅导三个 Skill 各自的 `assets/edu-receipt-v1.js`；各作品构建时把自己的本地 JS 内联，不读仓库根目录，不请求 CDN。浏览器烟测需 Python Playwright、Chromium（可指定环境变量 CHROMIUM）；其中 test_browser 只检验核心。test_roundtrip 从已构建的三个公开 HTML 出发：分开的断网上下文、键盘提交、从磁盘选入真实下载文件、原题提示后订正与异题验证分别回卷；检查原分不变、取消、冲突、未知字段、重复键和错卷归属。复跑时先运行 python scripts/build_v43_flagships.py --check。fixtures 中三份固定书签均为合成数据，非学生行为。

## 发出什么，明确不发什么

- `schema` 固定 edu-receipt/1，`revision` 本版同时固定任务、概念、作品的注册修订。词义或题族实质改变须换修订，不按名字猜。八种作品的不同语义见 catalog；五个未接入作品只有角色说明，无导入按钮或通过宣称。
- 来源工作 `source`、任务 `task`、概念 `concept`、类型 `kind`、有限枚举 `help/verdict/basis` 全部要符合本地注册表。没有题文、学生原话、分数、原始答案、文件路径、外部网址、设备／人标识或默认时间戳。ID 只用于本次事件和尝试去重，不是身份凭证。字节、字段、枚举、修订、父子关系等均有上限／白名单。
- `exam.q3` 是主动转出的一道锁定题的结果请求，不带分数；`plan.rank` 是选站意向，必为未评分；`tutor.same` 是同题练习或订正；`tutor.different` 是来源页面报告的关键条件变化的新题作答。`none-reported` 只说明该次来源页面未记提示，未证明学生没有在别处得到帮助；即使来源说 accepted，也不能径直写为本地首答或成绩。
- 根请求的 event ID 记作 `origin`；直接父 ID 和父任务为 `parent/via`。规划建议可作为独立辅导页的**待本人确认的意向**，不要求导入整条历史。辅导经规划返回原卷时须匹配本页记下的根请求；若中间选站未在原卷出现，其个人历史仍完全是来源声明，并未核验父链。已知父链矛盾一律拒收。回到另一个空白或已刷新的原卷找不到根，就标未关联，不在新卷旁注，也不授权改分。
- 老应试／辅导汇总只会被辨认为 legacy，默认既不回显携带的数据也不生成题级事件。未知 schema、格式多余字段、错误类型、键名重复（含等价 JSON 转义）、过大／深嵌套文件会拒收。最大 8192 UTF-8 字节，最多八层嵌套；UI 应在读取文件内容前先查 File.size。所有消息可用固定文案或 textContent 展示，不执行导入内容。

## 页面如何使用

各页使用独立 `const ledger=[]`。在真正的锁卷、选站或作答动作之后，创建 `r=EduReceiptV1.make(task,{parent,help,verdict})`（根请求省略 parent）；缓存 r，同一次事件重下不得换 ID。让学习者看预览、显式选下载，然后调用 `remember(ledger,r)`；关联缺失或冲突则不发。用 `text(r)` 得到该事件的 JSON，绝不导出整个 ledger。用户拒绝或取消时保持原学习路径和原记录不动。

导入调用 `preview(raw,{target,ledger})`，只在 `status === "ready"` 时展示可确认的本地说明；需要稳定保留选中的 raw，禁止预览 A 却应用 B。用户确认后调用 `apply(raw,{target,ledger})` 再核一遍。ready 才追加一条冻结收据。duplicate（同事件语义一样）、conflict（同事件/尝试 ID 改值）、unlinked、legacy、rejected 均不变更账本。拒绝与撤回采纳只作用于本页；不能从对方电脑删除曾下载的副本。受控页面而非算法保证“首次提交”“未曝光”“本题与上一题关键条件不同”，不声称能甄别故意改写的文件。每种辅助与结果都应按原意报告，不凭一次新题结论写入“已掌握”。
