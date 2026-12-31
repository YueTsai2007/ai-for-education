# 数学排版与页内定位（可选）

**先决定读者要看懂什么，再选记法。** 短式、长推导、图旁的数量关系、考题中的矩阵，不必长成同一个样子。原生 MathML 可以直接写，不依赖 Node；需要 LaTeX 排版时才开启 KaTeX。这里的小片段仅说明接口，不是必须模仿的课件。

## 写入可信课程 JSON 的 body

以下片段是 **HTML**。通过 Python 的 `json.dumps` 序列化它，不必自己计算 JSON 转义；若手写 JSON，LaTeX 的每个反斜杠都要写两遍。属性里的双引号、&、小于号应依 HTML 规则转义。

~~~html
<p>速度 <span data-tex="v"></span> 是斜率，不是高度。</p>
<div id="eq-speed" data-equation-number="1"
     data-tex="v=\frac{\Delta x}{\Delta t}"></div>
<a href="#eq-speed">回到式 (1)</a>
~~~

- `span[data-tex]` 是行内公式；`div[data-tex]` 是独立公式。占位元素必须为空，带显式闭合标签。标签外用正常语言写符号、单位、适用条件；原生 `<math>` 原样保留。
- 可选的 `data-equation-number="1"` 在公式旁渲染 **(1)**，与标题、式号和段落标题各自独立。编号由作者确定，不因页面重新排序而自动重排。不要使用同一条公式的重复 ID。
- 可用 KaTeX 支持的 `aligned`、`bmatrix`、`cases` 等；控制推导的一步用独立的 HTML 结构，不用空格、截图或超宽公式模拟列布局。打印与小屏均应实际查看。
- 对本地可读取的 KaTeX 发行包（以下验证用 v0.16.22）执行：
  ~~~sh
  python scripts/build.py lesson.json lesson.html --katex /path/to/node_modules/katex
  ~~~
  可与 `--reveal /path/to/node_modules/reveal.js` 合用。编译器不下载依赖，不向浏览器注入数学引擎。它把严格预渲染的 HTML、辅助 MathML、CSS 和完整发行版 WOFF2 字体内嵌进一个文件；无需 CDN，首次启用会增加文件体积。保持 KaTeX 的 MIT 程序许可和原封 WOFF2 字体字节。字体采用单独的 SIL OFL 1.1；构建时读取发行包匹配 TTF 的原始版权、保留字型名称及许可元数据，同时嵌入 [SIL 官方 OFL 1.1 全文](https://openfontlicense.org/documents/OFL.txt)。请使用包含 TTF 的完整 KaTeX 本地发行包，不要把截屏当可访问的公式。解析错误会带页 ID 中止生成，不生成假正确的红字公式。作者提供原生 MathML 时，语义正确性仍需另行审核。HTML、外部 URL 或任意宏写入样式不在信任范围内。

## 可选：让某一个公式项指向图上的对象

一个可辨识的项对应一项学习动作，才做联动。例如让读者区分“电容两端电压”和“电容左端的电势”，可以用一个按钮同时标记两个端子，并解释取向。仅需静态标签时不必写交互。使用同一范围 `data-math-links` 包裹公式、原生按钮和对象：

~~~html
<div data-math-links>
  <div data-tex="q=\courseTerm{cap}{C}u"></div>
  <button data-math-term="cap" aria-controls="capacitor"
          data-description="这个 C 指两片极板组成的电容，不是其中一个节点。">C 对应哪里？</button>
  <figure id="capacitor" data-math-object="cap">……已有的电容示意图……</figure>
  <p role="status" data-math-status></p>
</div>
~~~

该宏只接受小写短标识（英文字母开头，可跟数字或短横线，最多 64 字符）。对每个可见公式热点，作者必须同时提供有意义文本的原生按钮和对应对象，以支持键盘、触屏和屏幕阅读器。点击或键盘激活按钮，同范围匹配项与一个或多个对象会一起高亮；再次激活取消。原生 MathML 可不使用宏，仍用同一按钮映射图。相邻的范围可复用名称，不会点亮彼此；一个对象需要对应多个项时，以空格分隔。模型可在同一范围内生成或重绘带 `data-math-object` 的节点；检查器会对新节点恢复选中标识。外层范围与深链接 ID 应留在稳定容器上，而不是运行时才产生的内部节点。不要仅靠颜色表达选择，保留边框、文字反馈和按压状态。按键焦点不进入 KaTeX 对屏幕阅读器隐藏的视觉层。

## 导航区别与回归

`href="#page-id"` 翻页；`href="#eq-id"`、`href="#fig-id"` 等原生锚点定位到对象所在的页并展开其上层 details、滚动及聚焦。外部/本地调用者可分享同样的片段；浏览器前进和后退应恢复。SVG 的 `<use href="#shape-id">` / `xlink:href` 只引用图形，不翻页、不改历史。页与正文 ID 在整份课程中必须唯一。遇到缺失目标，构建报出出错页；在图片内部重复使用定义时，使用前缀区分 ID。

Reveal 的整页自动读屏公告含未打开的折叠答案，故这里改为只公告公开页标题和页码；正常阅读仍使用页面实际内容。

开发回归（均非推荐课件模板）：
~~~sh
python tests/math_navigation.py
python tests/math_navigation.py --katex /.../katex --dom
python tests/math_navigation.py --katex /.../katex --reveal /.../reveal.js --dom
python tests/math_navigation.py --katex /.../katex --browser
python tests/math_navigation.py --katex /.../katex --reveal /.../reveal.js --browser
~~~
`--dom` 用可选的 jsdom，`--browser` 用 Playwright/Chromium 对两种尺寸进行键盘、导航、联动及离线字体检查。程序检查不能替代在真实浏览器查看字体、上下标、边界、长式、读屏体验、窄屏和打印结果。
