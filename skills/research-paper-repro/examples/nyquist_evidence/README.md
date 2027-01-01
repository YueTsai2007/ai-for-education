# 同一组采样点，能画出几条波？

[打开离线实验刊](../../../../examples/nyquist-evidence.html)。先切换同样穿过八个离散点的连续曲线，再选择「只改窗宽」或「只改采样率」，移动探针对照误差和数表。共同残差轴便于比较；放大镜只改显示比例。全部 606 行来自已发布的实际运行快照，构建时逐项重算并与封存数值逐字段核对，不需要网络、浏览器内核计算服务或安装数值库。

**证据归属。** [Shannon (1949), §II, Theorem 1, Eq. 7, pp. 11–12](https://fab.cba.mit.edu/classes/S62.12/docs/Shannon_noise.pdf#page=2) 描述理想采样与无限项插值。本文在仓库原 `nyquist_sampling` 的有限和基础上新增双干预和逐点导出。5 Hz、7/16 Hz、窗宽、评价点与验收阈值均是教学设定。未使用作者原始数据，未运行作者代码，未证明一般定理或测量硬件。

从仓库根目录：
```sh
python3 skills/research-paper-repro/scripts/verify_repro.py skills/research-paper-repro/examples/nyquist_evidence/study.json
python3 skills/research-paper-repro/scripts/build_reading_brief.py skills/research-paper-repro/examples/nyquist_evidence/study.json examples/nyquist-evidence.html
cd skills/research-paper-repro/examples/nyquist_evidence
python3 repro.py --csv > rows.csv
python3 repro.py --manifest > manifest.json  # 本次实际运行的解释器
```

- 输入为无限延伸、单位振幅、无噪声余弦。仅**评价**在 [0,1] s；插值时可取区间外的合成样本。K 是离最近采样索引一侧保留的点数，每次共 2K+1 项。改变采样率且固定 K 是固定项数，不是固定物理窗时长。
- `index` 为 0 至 100；`time_s` 是评价时刻，不是采集时刻。按 (fs_Hz, half_span_samples) 分组，每组 101 行。由 `reconstruction - input_5Hz` 得有符号残差，平方、取组内平均后开根号得 RMSE；单位均为归一化幅度。对 2 Hz 候选的 RMSE 则替换参考列。CSV 保留 Python 浮点往返精度，不从 SVG 回读。
- 7 Hz 组的有限窗误差随 K 并不单调；同一列数字既不能证明“加窗总能修复”，也不能证明任意信号、窗函数或硬件的性能。临界采样率端点、量化、抖动与噪声均未检验。

### 如何反驳这份数值报告

| K（每侧项数） | 16 Hz 对 5 Hz 的 RMSE | 7 Hz 对 5 Hz 的 RMSE | 7 Hz 对 2 Hz 的 RMSE |
|---:|---:|---:|---:|
| 40 | 0.005920 | 0.997509 | 0.002786 |
| 80 | 0.002962 | 0.995009 | 0.000028 |
| 160 | 0.001481 | 0.996111 | 0.001224 |

1. 每个面板的「核查本行」直接进入该采样率、半窗的封存摘要行。看表不是重跑。在「证据归属」下，同一 7 Hz 组分别链接到对 2 Hz 候选的 K=80 / 160 两行。固定 K=160，只改采样率。7 Hz 的重建虽然远离 5 Hz，却贴近 2 Hz。再固定 7 Hz，把 K 从 80 增至 160：对 2 Hz 的 RMSE 也未单调改善。不要把“逼近带内候选”误读为“每次加窗都使误差下降”。
2. 重算下面的回归：它用归一化坐标和独立的补偿求和逐点对照 606 个重建值，检查两种参考下的全部 12 个 RMSE。将候选错写为 3 Hz、对调摘要列、翻转一条绘图残差但保留正确的 CSV、或只改运行清单的行数，都会触发检查。
3. 浏览器验收检查的是交互是否如实呈现证据，不是对真实学习者的效果评估。A/B 共轴时可直接比幅度；只放大 16 Hz 残差后必须读各自纵轴或数表。小屏两组纵向排列，用同一个探针时刻和下方两行数表对照。

从仓库根目录，已安装 Playwright 及 Chromium 时：
```sh
EVIDENCE_ARTIFACT=examples/nyquist-evidence.html python3 skills/research-paper-repro/tests/test_nyquist_evidence.py
python3 skills/research-paper-repro/tests/test_paper_repro.py
```
可设置 `CHROMIUM_PATH` 指定证据刊测试用的浏览器，设置 `EVIDENCE_SCREENSHOTS` 保存 320 / 390 / 1366 像素宽度下的实际截图。主验收脚本、CSV 导出和 HTML 构建本身不依赖 Playwright。

### 发布记录与当前重算分开

`published_run.json` 是实际运行 `python3 repro.py --publication` 捕获的原始清单与规范 JSON 全输出 SHA-256；`published_output.json` 是该版本由 `python3 repro.py` 导出的完整原精度结果。这一版记录 CPython 3.12.16，两个文件的原字节 SHA-256 均固定于 `study.json`。公开页面只读封存的实际运行数据，并附两份原文件供核对。普通页面重建不会更新封存。

`verify_repro.py` 每次仍真实运行脚本并核对阈值、数据、脚本散列，分别校验本次和发布版 CSV 与对应 JSON 的逐格一致性。两个完整输出所有结构、整数、参数及非浮点字段必须完全一样；仅实际解释器、CSV 散列及受舍入影响的浮点值可不同。归一化幅度的本例取绝对误差上限 5×10⁻¹³：用于容纳 321 项双精度 sinc 求和及三角函数的舍入差异，比报告的最小 RMSE（约 2.8×10⁻⁵）小七个数量级以上。所有浮点字段逐一核查，绝不把真实差异舍入或自动覆盖封存。验收输出显示实际解释器、精确/容差结果、变化个数、最大差值、实际 CSV 散列。

```sh
python3 skills/research-paper-repro/scripts/verify_repro.py skills/research-paper-repro/examples/nyquist_evidence/study.json
python3 skills/research-paper-repro/scripts/verify_repro.py skills/research-paper-repro/examples/nyquist_evidence/study.json --exact-publication
```

第二种要求数值完全重放（原始输出及 CSV 字节一致，解释器标签可以不同），依赖 Python、操作系统数学库与 CPU 浮点实现。关闭当前机器 glibc 的向量数学指令后，即便数值差异小到 10⁻¹⁶ 量级，精确模式也会拒绝；容差模式仍须确认全量结果符合阈值，无论如何都不能用新的数值替换原发布数据或把新环境标签写成旧环境。

如果明确要发布新运行结果，应从本目录另存 `python3 repro.py --publication > new_published_run.json` 和 `python3 repro.py > new_published_output.json`，人工审阅全量输出与验证，确认后替换对应封存记录、更新 `study.json` 的两个文件 SHA-256、再重建公开 HTML。散列用于完整性检查，不是作者签名或对恶意同时修改原文件和散列的第三方证明。
