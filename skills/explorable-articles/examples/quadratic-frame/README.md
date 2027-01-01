# 坐标札记：同一枚见证钉

[打开独立 HTML](../../../../examples/quadratic-frame-essay.html) · [实屏对照与错配读数](screen-review.jpg)

```text
A　眼睛跟着椭圆转                 B　眼睛盯住一枚钉（采用）
转纸 + 转点 → 新画面              固定纸上的实线椭圆与黑钉
误读风险：把换坐标读成主动转物体   同一位置叠新尺的虚线与两段坐标，旁列新读数
```

一张尺的角度由拖柄、滑块、键盘、预设和正文触发共享。证明与错误代入在图外，以免“故障模式”污染真实状态。读者不能拖走 P，原因正是实验要控制住它。另设不看图的新见证点。多图能提供不同证据时，请回到通用 article builder，此处不引入额外依赖或生产一个新的默认模板。

**构建与复查**（从仓库根目录）：

- `python skills/explorable-articles/examples/quadratic-frame/build.py`：由模板、SVG 几何和 JS 输出离线 HTML。静态 0° / 45° 由 Python 预绘，实时图由 JS 按轴向量和同一角度更新。
- `python skills/explorable-articles/tests/test_quadratic_frame.py`：另一套二倍角公式在 271 个半度角检验 q 与坐标回代，45° 的两类错配得 12 和 4，另查不在原钉位置的新例与导出一致性。
- `python skills/explorable-articles/tests/check_quadratic_frame_browser.py [截图目录]`：需要本机 Chromium 与 Playwright；断网读取页面实际读数，在 0°、22.5°、45°、−45° 检查椭圆及黑点的屏幕边界框不动；另测正文预设、键盘、打印与无 JS。浏览网页不需要这些工具。

三视宽 1366 / 390 / 320 走查时修了窄屏题名断行与新轴标签位置；实屏和 A4 双静态帧均已检查。未做真人理解测验或屏幕阅读器认证。

二次走查增加可直接拖动的尺端，而非可移动的钉子。图版 02 从同一状态计算 Au 在新轴上的分量，图版 03 在旧纸上定位两种错配；它们不是三个各自计时的模拟器。图 02 的横纵显示比例不同，读投影而非屏幕角度。文章没有自动动画。
