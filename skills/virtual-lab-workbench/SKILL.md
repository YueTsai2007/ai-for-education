---
name: virtual-lab-workbench
description: 构建面向物理与工程教学的通用虚拟仿真实验台（Virtual Laboratory）：遵循「先做预习预测→单变量控制扫频/改参测量→实验记录本→先画实测散点再叠理论曲线→控制变量合规审计」，通过声明式 JSON 配置控件、仪表、图表与覆盖率规则，并通过安全本地 `bench_script` / 可选 `model_script` 插件挂载任意学科装置与求解器，产出严格离线 CSP 单文件 HTML。
---

# 虚拟实验台：先预测，后取证

**适用**：学习者需要自己改变条件、读取仪表、决定下一次测量。只解释原理、没有取样决定时，不必做实验台。交付为带模型边界、手动记录、覆盖审计与 CSV 的离线 HTML；模拟示值不是实体仪器实测。

## 选实验，不先选控件

| 目的 | 学生要做的决定 | 不可混淆 |
|---|---|---|
| 验证趋势、特征峰或拟合 | 锁定预测，只变一个自变量，先画本人散点，再叠理论。通用扫参台至少要有三个不同设置才开放叠图。 | 控制量中途变化应报 `confounded`；不得从附图或提示预泄理论曲线。 |
| 找容差边界 | 明示单位、误差分母、阈值等号和单调假设，由学生选下一点，用两侧相邻设置夹住边界。 | 非单调、有迟滞或不确定度跨线时，不用两点断言唯一边界；判阈值不用舍入显示值。 |

## 从模型到一页实验记录

1. **定义**自变量、控制量、示值、模型近似和可被推翻的预测。配置字段、求解器及覆盖规则见[实验设计协议](references/lab-design-protocol.md)，仪器限制见[边界说明](references/instrumentation-boundaries.md)。
2. **测量**：先锁预测，再开放装置。本人取样、自动扫描 `auto`、理论和真实仪器结果分开；事件时标不用动画帧时间。改接线时突出装置，选采样时让读数靠近记录。用有意义的图而非更多卡片。
3. **复核**：换条件立即清空未完成测量，保留已完成记录当时的条件；打开模型解释不增加证据。用独立物理关系或另一算法复算，翻译同一求解器不构成独立验证。

## 构建与示例

从仓库根目录运行；构建器会先校验配置，拒绝边界声明缺失、变量不合法或越界插件路径：

```sh
python3 skills/virtual-lab-workbench/scripts/lab_verifier.py validate skills/virtual-lab-workbench/examples/rlc_resonance_lab.json
python3 skills/virtual-lab-workbench/scripts/build_virtual_lab.py skills/virtual-lab-workbench/examples/rlc_resonance_lab.json /tmp/lab.html
```

[RLC 扫频](examples/rlc_resonance_lab.json)与[非线性单摆](examples/pendulum_lab.json)共享工作台。[摆角手记](examples/angle_boundary/README.md)是独立边界任务：旧台 `err_pct` 以 T₀ 为分母，手记 `relative_error_exact_pct` 以 T 为分母，不能并列拼接。

## 工具选择与验收

需要精确直接操控可选 D3、JSXGraph、Three.js；保持渲染、模型、数值判据分离。需要 Python 可用 JupyterLite 增强包，说明离线、本地服务或联网条件，无法执行时只展示明标的静态结果。

跑[通用实验台](tests/test_virtual_lab.py)和[边界手记](tests/test_angle_notebook.py)测试。在 A 下完成两次过线，键入 B 且不移焦：本轮不得记录旧时标，上轮应仍注明 A。另试重复同角、自动点、混控制量及键盘窄屏；拒绝用演示行补足本人覆盖。

先交代为何值得测，把装置、带单位的读数和解释其意义的图注排成一幅教材插图；再转入取样与结论，不把设置、说明和结果做成并列仪表。

先在纸上比较「仪表并排」和「问题、插图、操作、记录顺读」两种安排。若学生要核对同时变化的两个读数，把它们贴在同一图旁；若要先预测再量，就不要让结果抢先出现。关闭脚本后，读者仍应能凭初始姿态、条件和一组标为示例的数值读懂计量方法。

**当前视觉方向：** 读者先看到真实待测量及一幅可操作的仪器插图，正文给出观察任务。参数与读数紧邻图、颜色有明确含义，待测/旧读数/真值标记可区分；不把实验台做成复杂工具仪表盘。
