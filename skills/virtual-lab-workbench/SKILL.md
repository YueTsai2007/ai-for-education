---
name: virtual-lab-workbench
description: 构建面向物理与工程教学的通用虚拟仿真实验台（Virtual Laboratory）：遵循「先做预习预测→单变量控制扫频/改参测量→实验记录本→先画实测散点再叠理论曲线→控制变量合规审计」，通过声明式 JSON 配置控件、仪表、图表与覆盖率规则，并通过安全本地 `bench_script` / 可选 `model_script` 插件挂载任意学科装置与求解器，产出严格离线 CSP 单文件 HTML。
---

# 虚拟仿真实验台（Virtual Laboratory）

## 教学流程与实验纪律

虚拟实验不是“点一下直接看完整理论曲线”，而是训练学生**提出预测、控制变量、记录数据、识别混淆与审视模型边界**：

1. **先预测再开测**：在开始实验前锁定对关键物理现象的定性/定量预测。
2. **可操作装置插件（`bench_script`）**：通用构建器负责控件、仪表栏、实验记录本、散点→理论叠加门控与 CSV 导出；学科装置（原理图探针/示波器、单摆动画与偏差曲线等）通过安全相对路径 JS 插件挂载到 `#apparatus-mount`。
3. **实验记录本与先散点后理论**：通用扫参台在记录至少 3 个不同设置前保持理论开关禁用；若任务是让学员独立夹住边界，图中只画学员的证据点，不必给整条理论曲线。支持确定性示值噪声开关模拟读数抖动；自动参考扫描行显式标注 `auto`。
4. **通用控制变量审计（`coverage_checks`）**：`lab_verifier.py` 与前端审计器按声明式规则检查控制变量是否中途变动（`confounded`），并验证 `straddle_value`、`span_at_least`、`any_gt` 等采样覆盖要求。

详规见 [实验设计与控制变量协议](references/lab-design-protocol.md) 与 [仪器近似与边界声明](references/instrumentation-boundaries.md)。

## 先决定用哪一种实验

- **验证关系**：要看趋势、特征峰、斜率或模型拟合时，使用声明式扫参台。图的叠加开关不是装置的装饰：同时检查附图、读数卡、选项措辞和移动页，不要从另一处提前泄露目标。
- **找容差边界**：若响应已知单调、模型和容差有明确语义，让学员先猜区间，再选择每个取样位置。同一仪器事件产生可核查的时标；不把动画帧时间当作实验时间。先容许宽区间，最后由学员用相邻实测设置主张边界。反例：有迟滞、响应非单调或不确定度跨线时，不用“两点定唯一区间”。
- **设计证据，不设计固定外观**：用一名读者的下一次决定选择布局。改接线需要大装置；选下一个条件需要读数与记录本更近。分开本人操作、自动示例、理论解与真实仪器实测；同一求解器换语言不是独立数值验证。见[可复用设计卡与反例](references/lab-design-protocol.md#边界实验设计卡)。

## 插件契约

- `bench_script`（必填，安全相对路径 `.js`）：导出 `window.VIRTUAL_LAB_BENCH = { solve(params), mountApparatus(container, api), formatSummary?(trials, refSol, task) }`。
- `model_script`（可选，安全相对路径 `.py`）：接收 JSON 参数 `argv[1]` 并向 stdout 打印求解结果 JSON，供 `lab_verifier.py` 独立复核参考解。

## 示例

- `examples/rlc_resonance_lab.json` + `rlc_bench.js` + `rlc_model.py`（RLC 串联谐振与相位探针）
- `examples/pendulum_lab.json` + `pendulum_bench.js` + `pendulum_model.py`（非线性单摆 AGM 椭圆积分周期与小角近似偏差）

## 工作流程

1. 编写实验台配置 JSON（含 `bench_script`、可选 `model_script`、`variables`、`meters`、`plots`、`notebook_columns`、`model_assumptions`、`model_boundaries`、`prelab_prediction`、`tasks`）。
2. 运行配置校验与工作台构建：
   ```bash
   python3 skills/virtual-lab-workbench/scripts/lab_verifier.py validate path/to/lab.json
   python3 skills/virtual-lab-workbench/scripts/build_virtual_lab.py path/to/lab.json out/lab.html
   ```
   `build_virtual_lab.py` 会强制先运行 `validate_lab(spec, base=...)`；缺少边界声明、存在越界插件路径或控制变量定义非法时拒绝构建。

### 独立代表作：摆角实验手记

[打开离线成品](../../examples/pendulum-boundary-notebook.html) · [源与复核说明](examples/angle_boundary/README.md)。这是独立、手工设计的阈值页，不覆盖旧台的改摆长任务。旧单摆台的 `err_pct` 分母是 T₀；手记的 `relative_error_exact_pct` 分母是 T。两列不能拼接。

**验收读数的归属**：在 A 下走完两次过线、先不入账；键入 B（不要先移开焦点）。本轮时标应归零、记录键不可用，但上次完整计时仍注明 A。打开模型解释不应添加本人点或改变预测。模型门槛的“恰等于”不能用四舍五入后的显示判定。 分镜与验收模板见[《可套用的三态手记》](references/lab-design-protocol.md)。

### 体验优先的工具选择

需要精确控制的科学图可按需采用 D3、JSXGraph 等，复杂可验证的空间关系可用 Three.js；框架渲染与独立模型／数值判据分开。需要 Python 内核可提供 JupyterLite 等可选增强包，清楚说明离线、本地服务或联网条件，保留无服务读数与静态结果，但不冒称实跑。
