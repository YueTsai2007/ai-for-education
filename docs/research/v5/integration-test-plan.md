# v5: 技术集成验收方案（研究提案，不是发布记录）

候选版本在现有迭代分支上验证。不建分支、不打标签、不改 main。以下 runner 和 manifest 是拟实现接口，尚不能作为发布证据。八个 skill 单独可用，和“三部作品能交换记录”，是两个独立的承诺。

## 一次运行，三份边界清楚的证据

拟提供 `python scripts/check_integration.py --rev <完整提交SHA> --out <仓库外新目录>`。拒绝未知/未提交输入；在临时目录导出指定提交，不 checkout、不清理用户工作区。从提交读取白名单；读取历史基线需保留原仓库只读 git 对象访问。预检 Python、Node、浏览器和已装依赖，不隐式联网安装。每个步骤记录命令、用时、退出码与证据；失败或缺历史对象标为 FAIL/BLOCKED，不计为通过。

1. **输入清单**（提交内）：显式列出八个 skill 的入口、构建输入和各自的一个公开 HTML，三个 adapter、共享 schema、两个目录页生成器及 ZIP 成员。每行标注用途和公开分发资格；非发布输入不能进入读者包。清单自身不嵌自己的提交 SHA。
2. **运行报告**（仓库外）：记录实际 git SHA、输入/输出逐项 SHA-256、Python/Node/浏览器/平台版本、检查结果。最新 CI 必须对应同一 SHA；旧 CI 或本机通过不能替代。记录 deterministic ZIP 的成员列表和哈希，把时间与平台信息留在外部报告。
3. **评审记录**（独立于技术报告）：技术结果仅证明对应行为。真实学生、教师/编辑、真实读屏器、视觉批准及各平台原生安装分别标记未测，直到各有证据。

## 从源码到读者手中的文件

下列命令在隔离副本根目录运行，除特别注明均只检查而不改原始文件。

| 范围 | 已有检查入口 | 集成门槛 |
|---|---|---|
| 八种教学形式 | `python scripts/build_v43_flagships.py --check`、`python scripts/build_v43_flagships.py --test`；历史七例另跑 `python scripts/build_v4_demos.py --check` | 分列课件、课程规划、应试、长文、项目、论文复现、辅导、实验。不可用老七例代替八个现行产物。 |
| 独立安装 | `python scripts/test_v45_standalone.py --offline` | 从空位置逐 skill 构建，对应公开文件逐字节一致；Linux 子进程断网不是 Windows/macOS 安装证明。 |
| 三作品互通 | `python interop/v1/pack.py --check --sync-skills`；`node interop/v1/test.cjs`；`python interop/v1/test_browser.py`；`python interop/v1/test_roundtrip.py` | 从原卷 Q3，经规划、辅导，再回到同一原卷；手动选择并确认，拒绝自动传递；锁定首次答案不变。快速开合提示不应丢失来源。其余五种不标为互通。 |
| 书架与读者包 | `python scripts/build_v45_shelf.py --check`；`python scripts/test_v45_shelf.py`；`python scripts/test_v45_reader_bundle.py` | 两个不同空目录分别运行 `python scripts/build_v45_reader_bundle.py --shelf --output <绝对ZIP路径>`，比对整包字节并逐成员比对。断网、解压后打开实际交付页，而非开发路径。 |
| 可访问性及试测协议 | `python docs/research/v4.6/check_learning.py`；`python skills/research-paper-repro/tests/test_v46_sample_access.py`；`python evals/v4.6-quality/verify_terrain.py`；在 evals/v4.6 运行 `python -B validate.py roster.csv responses.csv` 和 `python -B -m unittest -v test_validate` | 报告键盘和布局覆盖范围。CSS 等效宽度不能称为真浏览器菜单缩放。公开 terrain 样例不是盲测；空试测表只能证明协议可验证，不是学习成效。 |

包成员独立冻结为八部作品＋中英书架页＋中英路径页，共十二个；不从“实际生成了哪些文件”反推名单。对标准化路径、大小写碰撞、重复名、绝对路径、父目录穿越、符号链接及类型逐项拒绝。在纯净暂存目录按名单复制，不遍历打包仓库；不读或收集用户本地资料。新增文件须先人工确认其内容及分发资格，路径或哈希本身不证明无私有内容。禁止提交学习者记录、原始教材、非公开原型及整个 skill 安装包。负向测试在临时目录用无敏感内容的诱饵验证不被纳入。

## v4.2 原封历史验证

从原仓库读取固定对象，不把今天的 skill 冒充当年样例：
```sh
BASE=7457c7150bbfe5ef9bdded9c1fc7d2d13c717b36
SKILL=skills/exam-prep-coach
STAGE=$(mktemp -d)
git archive "$BASE" "$SKILL/SKILL.md" "$SKILL/references" "$SKILL/scripts" "$SKILL/assets" | tar -x -C "$STAGE"
python evals/v4.2/comparison/verify.py --check-skill "$STAGE/$SKILL"
python evals/v4.2/comparison/verify.py --sealed
python -m unittest discover -s evals/v4.2/comparison -p 'test_verify.py'
```
正式 runner 各子进程分别检查退出码。历史样例和 AI 评审仍只说明该轮设置下的比较，不升级为真实人为复核。

## 技术过关 ≠ 排版有进步

视觉状态保持 **未批准**。两种排版原型已交付比较，不是既定模板。改版后在同一作品、同一段落、同一窗口尺寸做新旧盲序对照；提交首屏和“正文→插图→结论”的连续画面，以及窄屏和幻灯展示页。请读者指出先读哪里、插图验证哪句话、操作后发现什么。记录原话与失败案例；如果仍然不知道该看哪里，回到版面与教学叙事，不靠 tests 数量、装饰变化或与名家相似的自评替代。经代表页确认后再迁移其余形式，各自留一份确切页面证据。
