---
name: virtual-lab-workbench
description: 构建面向物理与电子工程教学的虚拟仿真实验台（Virtual Laboratory）：遵循「先做预习预测→单变量控制扫频与测量→实验记录本→先画实测散点再叠理论曲线→控制变量合规审计」，内置可点击切换表笔的电路原理图、双踪示波器、可选仪表示值噪声与 CSV 导出，产出严格离线 CSP 单文件 HTML。适用于 RLC 谐振、RC/滤波等定量实验教学；不把理想集总参数模型冒充含寄生参数的实测电路。
---

# 虚拟仿真实验台（Virtual Laboratory）

## 教学流程与实验纪律

虚拟实验不是“点一下直接看完整理论曲线”，而是训练学生**提出预测、控制变量、记录数据、识别混淆与审视模型边界**：

1. **先预测再开测**：在开始扫频前锁定谐振频率、峰值电流与感抗压降相对电源电压的定性预测。
2. **可操作仪器与表笔**：在原理图上点击切换表笔节点（电流 `I`、`V_R`、`V_L`、`V_C`、`V_LC`），同步更新双踪示波器波形与相位差。
3. **实验记录本与先散点后理论**：手动记录多个频率点的数据（可切理想表或带固定种子 `1.5%` 示值噪声表），理论曲线开关默认关闭且至少记录 3 个点后才解锁对照。
4. **控制变量审计**：`lab_verifier.py` 与前端审计器会自动检查学生在扫频途中是否意外改动了应保持恒定的参数（例如中途改变了电阻 `R`），若存在混淆则发出警告而非误判通过。

详规见 [实验设计与控制变量协议](references/lab-design-protocol.md) 与 [仪器近似与边界声明](references/instrumentation-boundaries.md)。

## 工作流程

1. 编写实验台配置 JSON（含 `variables`、`model_assumptions`、`model_boundaries`、`prelab_prediction`、`tasks`）。
2. 运行配置校验与工作台构建：
   ```bash
   python3 skills/virtual-lab-workbench/scripts/lab_verifier.py validate path/to/lab.json
   python3 skills/virtual-lab-workbench/scripts/build_virtual_lab.py path/to/lab.json out/lab.html
   ```
   `build_virtual_lab.py` 会强制先运行 `validate_lab()`；缺少边界声明、任务或控制变量定义时拒绝构建。
