# 离线课件的构建与复验

在本技能目录运行。Python 3.10+ 即可构建，读者只需浏览器。只处理可信的本地源，构建器直接嵌入 HTML、CSS 和脚本，不承担输入清洗或沙箱隔离。

## 最短路径

```bash
python examples/course.py out
python scripts/build.py out/rc.json out/my-rc.html
```

打开 out/all.html 体验六个章节。复制输出中的 rc.json 和 rc.js 为同名新文件，编辑后运行 build.py。不要把手动修改的源留在下一次会被 course.py 覆盖的输出目录中。

### 编写自己的页面

```json
{
  "title": "从证据作判断",
  "pages": [
    {"id":"intro","title":"两位目击者的说法为何不同？","body":"<p>先列出可以核对的事实。</p><a href='#test'>去练习</a>"},
    {"id":"test","title":"如何复核？","body":"<details><summary>提示</summary>区分成文时间、位置与观察角度。</details>"}
  ]
}
```

每个 id 用小写英文字母开头，只含小写字母、数字、短横线。不要与引擎 id 重复。body 是可信 HTML，放入文章内部，不再嵌套 section。构建器不会自动下载资源、转换图片或打包任意 npm 模块。原生 MathML 保留；有 `data-tex` 的课程需要显式传入本地 KaTeX 发行包做构建期渲染（见下文）。含外部字体、脚本或图片的页面要先本地化。正文和页 ID 不得重复；已有失效内部锚点的输入需要修复才能构建。

### 组件接口

- 目录由 pages 顺序生成，#page-id 直达页；正文 `#eq-id` 等锚点定位到所属页与具体对象，展开上层 details；SVG 内部的图形引用不翻页。可选 `chapter` 字段会在 `#toc` 中自动生成章节分组标题。左右键翻页，表单保留按键。连续阅读和分页共用一份 DOM；`beforeprint` 会自动展开所有 `<details>`，`afterprint` 恢复原状。
- 分步推导和提示用 `details`、`summary`。预测题将带 `data-feedback` 的按钮与一个 `role=status` 的反馈段放在同一父元素内；可附 `data-correct="true|false"` 切换语义状态色，并给父容器加 `data-topic="<slug>"` 配合实验页的 `[data-echo="<slug>"]` 实现跨页预测留痕。正确选项位置应打散，不能固定在 A。
- 数值题用 `form[data-answer]`，配置 `data-tolerance` 绝对误差、`data-hint` 兜底提示，并可选配置 `data-ok`、`data-sign`（符号反转）、`data-low`/`data-high`（偏小/偏大方向）与 `data-hint2`（二次及以上错答进阶提示）。包含必填 number 输入、提交按钮和 `role=status`。单位置于题干。当前组件适合数值练习，不作代数等价判定。
- 对“先作判断，再观察证据、修正理由”这样的任务，使用可选 `data-inquiry`；迁移题 `form[data-transfer]` 区分独立提交、看过提示和看过解法。[学习活动](activities.md)有完整约定。不要将这两个接口与旧组件嵌套。
- 两步线性连带误差表单 `form[data-follow]` 处理 `y = kx`，`data-follow` 为 `x` 真值，`data-factor` 为 `k`。可通过 `data-msg-both`、`data-msg-first`、`data-msg-follow`、`data-msg-neither` 自定义反馈文案，不依赖硬编码学科术语。只判断答案是否相容，不能证明解题过程。
- 同名 JS 置于运行时后执行。`lab({target,controls,frame,render})` 的 `target` 是唯一选择器，默认 `[data-lab]`。`controls` 每项为 `[量名与单位,最小值,最大值,步长,初值]`，`frame` 为播放时推进的控件下标，默认 0。`render` 按参数顺序接收数值，**末位额外接收 `baselineState` 数组（未保存对照时为 `null`）**，返回 `{scene,readout,values}`。`scene` 为可信 SVG 内容，`readout` 为文字，`values` 是供回归测试读取的有限数值数组。
- `plot(fn,xmax,ymin,ymax,label,marker,second,opts)` 在 `500×260` 视区绘制横轴从零开始的曲线，自动生成 5 档纵/横轴刻度并将 `label` 中 `·` 两侧拆分为纵轴与横轴标题；仅在区间覆盖 0 时绘制零轴线。可选 `opts` 支持 `ghost`（虚灰对照曲线函数）、`ghostMarker`（对照空心圆点）和 `refY`（`{y,text,color}` 水平参考线）。高频、尖峰或不连续数据需另写自适应采样，不能依赖固定 401 点。
- 容器结构见 `examples/course.py` 的 `lesson` 函数。领域计算独立放在 `examples/*.js`。题面、图和读数使用同一模型；参考答案另行复算。切页会暂停播放。对照组仅在本次页面存活期间保留。

### 可选 LaTeX 渲染与语义连接

```bash
npm install --prefix vendor --ignore-scripts katex@0.16.22
python scripts/build.py lesson.json lesson.html --katex vendor/node_modules/katex
```

仅对实际采用 `span[data-tex]` / `div[data-tex]` 的页面需要 Node 与 KaTeX；HTML、CSS、MathML 辅助层以及 WOFF2 字体在构建期内联，读者无须安装 Node 或访问 CDN。严格渲染失败会指向页 ID，不生成错误占位式。可与下文的 `--reveal` 合用。对于短式、式号、公式热点与页内链接，见[数学排版与页内定位](math-and-links.md)。

### Reveal.js

```bash
npm install --prefix vendor --ignore-scripts reveal.js@5.2.1
python examples/course.py deck --reveal vendor/node_modules/reveal.js
python scripts/build.py out/rc.json deck/rc.html --reveal vendor/node_modules/reveal.js
```

指定目录须含 LICENSE、dist/reveal.js、dist/reveal.css。打包后保留上游许可。使用 Reveal 驱动幻灯片状态，自定义工具栏、导航和流式布局，关闭重复快捷键、背景层和默认缩放。适用扁平章节，无原生纵向堆栈或插件打包承诺。需要原生高级功能时沿用原课件项目。

## 验收

```bash
python -m pip install playwright
python -m playwright install chromium
python scripts/audit.py out/all.html --shots out/shots
python tests/check_models.py out/all.html
python tests/stress.py
```

浏览器脚本优先使用 PATH 中可用的 `chromium` 或 `google-chrome`，均未找到时调用 Playwright 内置 Chromium。不要使用 `python -O`，测试包含断言。`audit` 针对本站模板，检查常见错链、重复 ID、图形异常、SVG 退化尺寸、SVG 文本越界与互重叠、数学错误标记、横向溢出、打印自动展开 `<details>`、分页、答题、播放和断网行为。交互断言依赖示例约定，新增组件请同步更新测试。需要检查内容实际可读性时滚动查看长页，截图无法替代人工检查。

测试四种 Chromium 视口，不代表真机或其他浏览器。`check_models` 只应用于六主题合辑，含独立算例、两步题、题序打散、跨页预测回显、对照叠图、方向/分级提示和故障注入。`stress` 仅测轻量 704 页跳转和刷新，不测复杂场景性能。在真实交付物上复测，记录源码版本和未覆盖情况。需要对初始、展开、错答、端值、重进、减少动效、打印等真实状态保存截图和断言时，可选[命名状态与几何回归](review-release.md)，按课件实际内容写状态，不强制覆盖不适用的互动。

## 独立场景

`examples/rc-studio.html` 是自包含原生 HTML。直接打开，单独编辑；不经过四页生成器。用 `python tests/rc_studio.py` 测试真实浏览器中的开关、分支对照、换件、斜率、预测、相对时间、延时判分和导航。极板采用中性金属灰配合独立电荷语义色，按旋转角度做动态前后深度排序，并由三维坐标正交投影到 SVG；只定性演示极性与场方向，并非场求解器。适用范围为理想元件和高阻检测器。

## 单击推进、状态和动效

- 构建器自动嵌入 `assets/runtime/motion.js`。独立模板保留同一实现，公共文件修改后执行 `python scripts/embed_motion.py` 刷新 RC 文件中的内嵌副本。使用 `Presentation.bind({area,enabled,move})` 绑定一次，`move` 接收 +1 或 −1。`enabled` 检查阅读模式、目录和弹层。`Presentation.ease(element,direction,distance,ms)` 为可中断的方向过渡，遵循系统减少动效设置。
- 仅对需要单击依次揭示的步骤添加 `details[data-build]`。先在当前页按顺序展开，回退时倒序折叠。普通提示和答案不要打这个标记。合辑的右下角按钮直接按页移动，正文、空格和方向键按步移动。RC 的箭头和正文都按步推进，第二幕可直接点某一行跳步。
- 不拦截浏览器右键菜单。拖动、长按、双击第二下、选字、输入框、**从文本/数字输入框失焦点击空白处**、按钮、链接、图和目录都不应冒泡翻页。自定义交互容器加 `data-no-advance`。连续阅读时使用普通滚动，滚动容器应位于 Reveal 实例之外。
- `lab` 可选 `mount({box,svg,set,read,drag})`。`set(控件下标,数值)` 通过同一状态更新视图；`drag` 接收 SVG 坐标回调，以逆屏幕矩阵换算坐标。保留原生输入作为不拖动的操作入口。适合连续模型时传 `continuous:true`，播放跟随帧时间，停下后恢复刻度精度。离散状态不插值。场景变化、页面失焦隐藏和手动操作要停止已有播放。
- 若常驻图形的节点需要保留身份、焦点或手势，选用 `lab({controls,scene:{mount}})`；状态快照、归并更新、暂停/单步和销毁接口见[动态科学图解](scientific-illustration.md)。旧 `render/mount` 仍可使用，两种渲染接口不要混用。
- 切换坐标轴时先明确锚点。RC 合辑外的专题以橙线为固定参考，蓝线相对水平变化，切换中隐藏移动游标。不要让读者把动效过程当作新增测量数据。

在前文两种合辑都构建完成后再执行以下命令，分别覆盖普通和减少动效设置、选字不翻页、输入框失焦不翻页、控件优先、直接操作 SVG、分步回退、章节状态和长停留阅读。

```bash
python tests/teaching_interactions.py out/all.html deck/all.html
python tests/rc_studio.py
```

若只有默认合辑，可只传 `out/all.html`。浏览器测试验证行为，不能推算人眼流畅度或真实掌握率。

## 版式与标题

页面的 `title` 用于目录，`heading` 可单独写屏幕上的问题，`phase` 可写短小的阶段提示，`chapter` 可选用于目录分组。省略后三项时保留原有行为。可选的[16 种构图](composition-recipes.md) 是可扩展的 CSS 工具，不生成图片、实验和评分。原生页面可以沿用旧骨架或自创样式。参考 [排版方法](layout.md) 和 `examples/course.py`。内置的 `opening`、`proof`、`rhythm practice`、`[data-lab]` 及 `.layout-*` 骨架只服务于对应任务，窄屏实验页依靠真实 DOM 顺序保证阅读与键盘焦点一致。

运行 `python tests/layout.py out/all.html` 验证示例首屏与窄屏 DOM 顺序，也可以同时传入多个构建版本。

## 新接口的独立复验

不需要安装真实浏览器即可检查结构。前四条命令运行基础检查（像素差单测需要 Pillow）；后续 DOM 检查使用 Node、本地 KaTeX、可选 Reveal.js 和 jsdom。若 Node 环境已经提供这些依赖，可直接指定本地路径。

```bash
python tests/compositions.py
python tests/math_navigation.py
python -m pip install Pillow
python tests/visual_audit.py

npm install --prefix vendor --ignore-scripts katex@0.16.22 reveal.js@5.2.1 jsdom
export NODE_PATH="$PWD/vendor/node_modules"
python tests/math_navigation.py --katex vendor/node_modules/katex --reveal vendor/node_modules/reveal.js --dom
python tests/scene_runtime.py --dom
python scripts/build.py tests/fixtures/inquiry.json out/inquiry-test.html
node tests/inquiry_dom.cjs out/inquiry-test.html
```

jsdom 需与本机 Node 版本兼容。它核验 DOM 状态，不执行真实视觉布局。若有可用 Chromium，才运行下列命令的浏览器分支（未安装时先按“验收”一节安装 Playwright 与 Chromium）。

```bash
python tests/compositions.py --browser
python tests/scene_runtime.py
python tests/inquiry.py
python tests/visual_audit.py --browser
```

逐页检查和命名状态的截图/PDF 应针对真正交付的课件执行；这些开发夹具不属于读者的课程，也不证明学得会。
