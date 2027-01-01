---
name: project-based-learning
description: 构建面向大学工程与编程实践的项目驱动学习（Project-based Learning）工作台：定义真实约束与里程碑 DAG、记录架构权衡（ADR）、内置可执行验收脚本强制对比 Starter（基线可过但核心失败）与 Reference（全部通过）确保题目非平凡，并严格分离「自动测试核验分」与「文档自评分」，输出严格离线 CSP 单文件 HTML。不把合成基准测试通过冒充真实产线部署验证。
---

# 项目驱动学习：从一条失败收据到可验收修订

**适用**：要在真实约束下比较设计、修订作品并提交可检验产物。只有概念问答、没有可重复的合同与实现时，不把它包装成工程项目。合成夹具通过不是学生亲自交付、产线部署或真实硬件认证；不默认向课堂外发布。

## 定义合同，而非指定解法

1. **立项**：写约束、里程碑无环依赖、冻结的输入与可复查的验收条件。每项架构决策记录（ADR）写至少两种方案及代价。允许多种实现通过；不要把参考解的内部细节当合同。见[项目架构与失败收据模板](references/pbl-architecture.md)。
2. **证明题目非平凡**：实际执行 `acceptance.py`。Starter 至少过一项基线检查且至少一项核心要求失败，Reference 全过。评分权重合计 100，自动分绑定真实 check ID，文档自评另列，不得混成客观分。见[评分量规与边界](references/rubric-and-boundaries.md)。
3. **用一个见证开场**：先看一张图、一项失败要求。窗口统计给窗口、排除项和最大贡献样本，事件给输入、真值、输出和时刻。学生先预测代价，再改一项、复验、解释接受或否决反馈的理由；选方案和其他收据按需展开。
4. **封存修订**：便签动笔时固定条款、实现与输入指纹。修改便签不授予通过；新代码即使只改注释也须新验收。学生包和评阅包分别发放，展开／折叠不是保密；标出看的是构建时结果还是当下运行。

## 构建与示例

以下在仓库根目录运行。配置、交付文件与沙盒扩展见[架构指南](references/pbl-architecture.md)。

```sh
python3 skills/project-based-learning/scripts/validate_project.py skills/project-based-learning/examples/lru_cache_project/project.json
python3 skills/project-based-learning/scripts/build_pbl_studio.py skills/project-based-learning/examples/lru_cache_project/project.json /tmp/pbl.html
```

[传感器工作簿源文件](examples/sensor_filter_project/)用留出夹具核验锁定的提交；不同算法可过同一合同。独立构建：

```sh
python3 skills/project-based-learning/examples/sensor_filter_project/build_receipt.py /tmp/sensor-receipt.html
```

## 工具选择与验收

图表、评阅组件或浏览器计算环境能改善特定任务时才引入，锁定版本。说明导出与联网的数据边界；服务失败不能发通过记录。不要为简洁隐藏真实的分发边界。

跑[通用项目测试](tests/test_pbl.py)、[失败收据测试](tests/test_failure_receipt.py)和[独立复算](tests/test_receipt_oracle.py)。里程碑成环、越界路径、不合格基线须拒绝。试在 B 条款写便签再切到 A 导出，仍须引用 B；换实现或夹具，旧收据不能证明新通过。

选图前先比较两种不同的证据组织方式，写明弃案的教学代价；正文先提出要观察的问题，再把交互当作带图注的教材插图。见 [证据构图约定](references/pbl-architecture.md)。

**当前视觉方向：** 用同一图和正文追问最先失败的指标来自何处，再让读者修改一个方案并核对。输入/输出/真值用线型和文字标记；换条件时阅读问题随图变，设计和验收版本不藏在视觉堆栈。
