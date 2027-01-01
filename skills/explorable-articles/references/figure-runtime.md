# 交互长文：舞台插件与数值校验

`build_article.py` 与 `validate_article.py` 不绑定任何特定学科：

- **内置模式（零自定义 JS）**：`stage_kind: "curve-series"` 直接按 JSON 里的声明式 `series` / `controls` 渲染多曲线 SVG 对比图与滑块。
- **自定义交互舞台（`figure_runtime`）**：在 JSON 顶层声明安全的相对路径（禁止绝对路径与 `..` 越界），该 JS 在离线构建时内联，通过 `window.EXPLORABLE_KIT`（通用 SVG/DOM 工具）注册 `window.EXPLORABLE_STAGES[fig.stage_kind]`。
- **独立数值校验器（可选 `oracle_script`）**：在 JSON 顶层声明安全的相对路径 Python 脚本；`validate_article.py` 会以子进程（15s 超时）调用它，并读取返回的 JSON `{"errors": [...]}`，确保示例预设与数值结论有真实脚本背书。

只为确有必要的可信本地学科实现开启自定义脚本。路径检查限制路径范围，不是执行任意第三方代码的沙箱。
