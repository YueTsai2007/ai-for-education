# v5 技术候选验收台账 / Candidate readiness

范围：[唯一迭代分支 astra/v4.2](https://github.com/YueTsai2007/ai-for-education/tree/astra/v4.2)。本页不是正式发行说明，不代表打标、合并或视觉验收。不同提交、平台和参与者的证据不能互相替代。

| 阶段 | 已有证据 | 适用边界 |
|---|---|---|
| [v4.2 封存](../evals/v4.2/comparison/README.md) | 六份 AI 首稿的封存字节可复验；固定历史 Skill 基线为 `7457c7150bbfe5ef9bdded9c1fc7d2d13c717b36`。 | AI 对照不是教师评分或学习效果。 |
| [v4.3 八种作品](v4.3-verification.md) | 八种教学形式各有可运行代表作。 | 有成品不等于八种作品都好读。 |
| [v4.4 手动联动](v4.4-learning-linkage.md) | 在 `0fa5138`，考试错题经规划、辅导返回原卷，首次答案保持锁定。 | 仅这三部交换记录，其余五部独立使用。 |
| [v4.5 离线交付](v4.5-installation.md) | 在 `e2611ae`，八个 Linux 独立 Skill 断网构建；公开 ZIP 有八部作品、两种语言的书架和路径页，共十二项。 | 未据此验证原生 Windows/macOS 安装。 |
| [v4.6 检查范围](v4.6-status.md) | 浏览器键盘、可访问性树、重排与静态回退；原创地形案例已有已知答案。试测题和记录校验器已备。 | 没有真人读屏或原生菜单缩放认证。地形不是未知题盲测。实际教师、学习者试点均为零。 |

**CI / 固定历史快照**：较早的 v4.4 工作流 [53112584842](https://github.com/YueTsai2007/ai-for-education/actions/runs/53112584842) 中教学形式任务通过，整次运行取消；v4.5 工作流 [53112888846](https://github.com/YueTsai2007/ai-for-education/actions/runs/53112888846) 的旧离线 Chromium 任务通过，但往返测试未通过，整次失败。v4.6 候选 [668d3ef](https://github.com/YueTsai2007/ai-for-education/commit/668d3ef2ca14ad3b71c6697943e0d6d95da2aaea) 的 [CI 53114159481](https://github.com/YueTsai2007/ai-for-education/actions/runs/53114159481) 中旧离线浏览器任务通过，新的 3D 键盘跳读测试在远端失败；后续候选需核对同步焦点修复和自己的 CI。v5 技术候选 [ddc20ee](https://github.com/YueTsai2007/ai-for-education/commit/ddc20ee64c269ea33209e5a7c1ae580f866f7f4b) 的 [CI 53115258412](https://github.com/YueTsai2007/ai-for-education/actions/runs/53115258412) 中旧离线任务通过、教育形式任务因后续改稿取消；长文改稿 [a3f589d](https://github.com/YueTsai2007/ai-for-education/commit/a3f589da3588777f035368f862883cc64d73da5d) 的 [CI 53115823641](https://github.com/YueTsai2007/ai-for-education/actions/runs/53115823641) 中旧离线任务通过，独立构建和可访问性新门禁失败，原因是测试仍固定旧长文标题及旧滑杆初始角。后续候选将标题及键盘前后读数的断言按新的可验证合同修订；必须再看该候选 CI。后续修复不改变历史结论；本表不以旧结果代替新候选精确 SHA 的远端通过记录。

### 复核入口 / Reproduce

从对应版本的仓库根目录运行；这里只给已有检查，不将列出命令视为已运行。
```sh
python evals/v4.2/comparison/verify.py --sealed
python scripts/build_v43_flagships.py --check
python scripts/build_v43_flagships.py --test
python interop/v1/pack.py --check --sync-skills
node interop/v1/test.cjs
python interop/v1/test_browser.py
python interop/v1/test_roundtrip.py
python scripts/test_v45_standalone.py --offline
python scripts/test_v45_reader_bundle.py
python docs/research/v4.6/check_learning.py
python skills/research-paper-repro/tests/test_v46_sample_access.py
python evals/v4.6-quality/verify_terrain.py
```

### 尚未通过 / Open gates

**书页设计：未通过。** 最初两种修订构图均被用户否决，不选其一作为全库模板。另行做章节内页试稿后，用户明确要求以 Bartosz Ciechanowski 的真实文章风格作为视觉基准；最新采用 Bartosz 文章叙事和图文语言的长文样稿已获本次设计方向认可，因此保留其为长文参考方向；翻页课件正在独立适配，其他七种形态不能据此宣称已验收。用同一知识点重排一段完整教学：问题引入、一幅能检验预测的插图、从观察回到结论、一道改变条件的迁移题。先并排复看相同内容的新旧桌面首屏、连续页与窄屏；再让初读者指出从哪句开始、图中哪处支持结论、关掉交互是否仍能读懂。读者可选新方向，也可继续否决；未通过前不批量套用。八种形式分别保留最难一页的图文、练习和静态替代证据。不宣称达到任何作者的艺术水准。

**教学与工程：独立判定。** 取得同意后，分别安排教师审误区、编辑审图文、学习者做前测及延迟异题；未知主题泛化和真实读屏另测。工程候选需登记同一完整 SHA 的远端 CI、离线重建、实际解包与三作品往返结果。视觉和教学门槛不得以测试数量抵销。详见[技术测试计划](research/v5/integration-test-plan.md)及[证据计划](research/v5/release-evidence-plan.md)。
