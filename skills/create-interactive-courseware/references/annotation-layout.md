# 图中标注：先画对，再给文字找位置（v2.7 可选）

这不是强制的插图风格或学科模板。先问读者需要辨认的物件、箭头、轴、单位或条件是什么。简单的手工标注往往最好。拥挤的图、随参数变化的标签和同一图在手机/电脑上的不同尺寸，可考虑这一辅助工具。

## 从现成作品得到的做法

- [Penrose 的分阶段布局](https://penrose.cs.cmu.edu/blog/staged-layout)：在作者的[内心图绘制原始动画](https://github.com/penrose/penrose/blob/d46d92b7b39c6ef6539a38e8a8f7472ebb5d0502/packages/docs-site/blog/assets/figma-incenter.gif)中，先画三角形、再确定圆心及垂足，最后才安排 J/K/L、P、m。内心图的几何一定要先成立；不能为了标签漂亮而移动垂足。自动 Penrose 求解器也可冻结某阶段的变量，避免标签和形状相互牵制。这里不引入该优化器。
- [Vega 的散点图原例](https://vega.github.io/vega/examples/labeled-scatter-plot/)及 [label transform](https://vega.github.io/vega/docs/transforms/label/)：原图中数据密集区域优先保留蓝色散点与红趋势线，较长的片名出现在较空的区域。它以有限的锚点方向检测可用空间；不必在中心强行挤入文字。科学教材不能照搬省略标注的做法：必要的极性、正负号、单位、对象名必须仍可辨认。过密时使用编号、可打印的完整图键或诚实报告未解决。
- [Observable Plot 的坐标轴](https://observablehq.com/plot/marks/axis)允许按像素距离选刻度、长分类名换行并预留边距。对于科学图，轴名及单位与刻度标签分开。若两图需要读同一个值，保证物理映射仍可直接比较；对数轴不出现零刻度，单位的缩放应显式说明。这里不是 Plot 包，更不自动生成坐标轴。
- [IBM Technical Diagrams](https://www.ibm.com/design/language/infographics/technical-diagrams/design/)使用有语义的线型/端点、图例和可选直线或肘形；较长的说明移出图。它处理的是通用技术关系图，而非电气接线规范。不得照搬为电路节点的物理定义。
- [Red Blob Games 从 BFS 讲到 A*](https://www.redblobgames.com/pathfinding/a-star/introduction.html#early-exit)：保持同一张图，在相同的空间里比较两个停止条件，图形与代码执行步骤互证。注释如发生移动，所指节点必须不变。算法的状态、边权和队列不由图形布局反推。

参考这些做法的具体例子，是为了帮助决定什么几何必须固定、什么标注可以重新排放，不是要求模仿它们的布局、字体、颜色或课件题材。

## 采用前先建立科学图层

1. 先由作者确定对象 ID、物理坐标、拓扑、计算量、边和方向。位置关乎数据时，不能把数据坐标当作可动变量。文字与引线仅属于注释层，图中几何、模型和科学连接不属于它。
2. 选择需要保护的区域（如文字、绘图物件、坐标轴名、波形区）和线段（如导线、光线、算法边）。SVG 的曲线不是直线；按真实曲线在显示像素中采样成保守线段、给出采样误差的额外厚度，或将难以判断的区域作为矩形禁入区。
3. 为每条标注写完整、有单位、有符号的文字，并给它一个真实锚点。优先级由教学任务决定，不按文字长短或颜色推断。多条标注同一锚点须显式共享同一 ID。

## 运行接口

把可信本地 [figure-label-layout.js](../assets/runtime/figure-label-layout.js) 内联在单文件中、先于作者绘图逻辑；不会自动加载 CDN、不要求新增编译依赖，也不改旧场景生命周期。CommonJS 测试可直接 `require`，下面是浏览器接口。

```js
const result = CourseLabels.placeLabels({
  bounds: {x:0,y:0,width:480,height:260},
  gap: 3,  // CSS 像素，按本图调整而非通用排版标准
  leaderWidth: 1, // 引线实际笔画宽度（CSS px）
  rects: [{id:"chip",rect:{x:75,y:100,width:150,height:60},anchorId:"port-1"}],
  segments: [{id:"wire",a:{x:225,y:130},b:{x:360,y:130},
              anchorA:"port-1",strokeWidth:2}],
  labels: [
    {
      id:"output",anchorId:"port-1",anchor:{x:225,y:130},
      text:"输出电流 −2.5 mA",width:125,height:22,
      required:true,priority:10,
      candidates:[
        {key:"up-right",dx:18,dy:-45,route:"straight"},
        {key:"down-right",dx:18,dy:20,route:"vh"}
      ],
      legend:{number:1,width:20,height:20}
    }
  ]
});
```

| 字段 | 含义 |
| --- | --- |
| `bounds` | 允许安放标注的屏幕矩形；可事先留出一条图键或边注带。 |
| `rects` | 要避开的轴对齐屏幕矩形，ID 唯一；只有作者显式指定与标注同一 `anchorId` 时，第一段引线可从该物体内部离开。 |
| `segments` | 受保护线段。文字盒会避开半个线宽和额外间距；可给 `anchorA`、`anchorB` 指定实际端点 ID。引线会检测交叉和按两线的半宽之和再加 gap 的安全间距。真实线宽值必须由作者提供；不能替代逐图视觉审查。 |
| `labels` | ID、完整文字、实际屏幕像素宽高、锚点、锚点 ID、优先级（数值越高越先放）；默认必需。必须提供完整文字，即使不是必需标注。 |
| `candidates` | 以锚点为原点、相对文字盒左上角的偏移 `dx,dy`；每个候选有唯一 key，可选 `straight`（默认）、`hv`、`vh`、显式无引线 `none`。默认尝试八个方向，适用于小锚点；大节点应依据实际边界提供偏移。最多 128 个候选。 |
| `previousKey` | 下一次布局时优先尝试上次可行候选；失效时继续尝试，避免在轻微拖动时无意义跳跃。 |
| `legend` | 可选；唯一正整数编号、该编号真实测量宽高及候选列表。文字放不下时尝试安放小标记；编号引线不可省略。作者要同时渲染返回的完整图键。 |

上述例子坐标假设为当前 CSS 视口像素，实际工程不要写死字体宽度。键盘、打印、横竖屏、系统字号变化后重新测量。工具输出：

- `result.placements`：每条源标注均有结果。 `status:"label"` 有实际文字盒、候选 key 和引线段列表； `status:"legend"` 有编号及安放结果、原完整文字和为何不能放入正文的原因； `status:"unresolved"` 有完整文字、原锚点、失败类别，没有伪造的成功位置。
- `result.legend`：所有成功编号的 `{id,number,text}`（按编号排序）。在图旁用原生列表/表格把它完整呈现，打印和无彩色时也能找到，不能只在 hover 时出现。编号可以不连续，却必须与图中一致。
- `result.unresolved` / `result.complete`：未解决条目及是否每条至少有一种可行呈现。失败时应明确显示未解决的完整文字和 ID，或换宽图、局部视图、对齐分组，再复算，不要将其冒充已经配对的图例。`complete` 是在作者声明的约束内找到可行位置，不是质量评分。

选择策略：先必需、再优先级、后按 ID 稳定排序；根据作者的候选顺序选择第一个满足约束的选项。文本盒避开指定矩形、线（含线宽）、其他标注和锚点。引线不能穿过别人的文字盒、指定区域、锚点或指定线段，也不能与先前引线相交；未相交的线仍要满足半笔画宽度之和再加 gap 的距离。只有在两条线的**端点相触且声明相同的锚点 ID**时，才允许相触；明显共线重合不算单点相触。共享端点的角度处重叠是允许的局部连接例外；若两条引线从该点以非常小的夹角离开，仍需人工判断是否能辨认。引线是说明线，电气导线、物理线、算法边本身不被重新布置或改写。贪心策略不是通用最优解，不会全局回溯；没有可行候选只是这次选项没找到位置。

## 用真实字体和变换，而不是字符串长度

SVG 在缩小后，图内文字也会缩小；CSS 像素和 viewBox 坐标经常不相等。先挂载，等字体可用，再运行排版。元素暂时用 `visibility:hidden` 参与布局，不要 `display:none` 后测量零宽。

```js
const screenAnchor = CourseLabels.mapSvgPoint(svgGroup,{x:40,y:120});
const actualTextRect = await CourseLabels.measureBox(spanOrSvgText);
// actualTextRect.width/height 与 bounds、其它点和矩形都在同一 CSS 屏幕坐标系。
const backInSvg = CourseLabels.mapSvgPoint(svgGroup,screenAnchor,true);
```

`mapSvgPoint` 用挂载 SVG 对象的 `getScreenCTM()` 正向或逆向映射；`measureBox` 等待 `ownerDocument.fonts.ready` 后测量实际渲染矩形。此实现使用轴对齐外包框，不精确到字符笔划；旋转标注易得到偏保守的判断，复杂透视、裁切、外层非仿射变换须逐图复验。非 SVG 的公式 HTML 也可以测实际文字盒，但先完成 KaTeX 等渲染。避免在每一帧重建所有文字；输入和 resize 合并后再测量，确保页面离开时注销自己创建的观察器。重新布局时作者必须自己保持相同对象 ID。

## 怎样检验

```sh
node tests/annotation_layout.cjs
python tests/annotation_browser.py --screenshots /path/to/screenshots
```

第一项包括两千个独立随机几何对照和指定反例：异物线穿过文字、两引线相交、共线重合、合法共端点、矩形精确间距、编号回退、无合法回退、对象 ID 错配、乱序重复、平移、轻微移动保持候选。另有 `segmentIntersection`、`lineHitsBox`、`leaderConflict` 可用于作者补充几何检查。

浏览器夹具是一个原创小图，边权 S→A 为 5，S→B 为 1，B→A 为 2。先看到 A 入队时的 5，再从 B 发现可更新为 3，最后 A 合法出队才确认。检验的是同一几何、权值、ID 在三步中没有改变，图边不会为长汉字或等式让位。桌面、窄屏、CSS 200% 缩放、真实 DOM 像素与打印模式都应看图，确认编号确实能对应完整文字。截图选项还产生同一张图的固定偏移消融基线，刻意展示传统随意偏移造成的遮挡，用来比较布局机制；它不是既有课程的截图，也不是要求未来课程采用 Dijkstra。

这些几何测试不组成科学真实性、全局视觉最优、无障碍认证或学生理解率的证明。图中原本应相连与不相连的线、合法交叉、透明重叠、曲线近似和密集标注分组仍需作者与截图审阅者确认。
