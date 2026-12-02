## 无坐标的分支与汇合流程
从原文录入有向关系后运行 python /skills/weekly-skill/layers.py graph.json OUT。graph 与下方 nodes/edges 示例相同，可省 xy；每个对象及每条边均有 source。因果回路只在文中有依据时标 feedback=true；遗漏的环会触发 CycleError，回查原文再继续。脚本按最长前驱路径分层，把同层支路分行，自动扩大画布，交付 placed.json 和可编辑 SVG、PDF、PNG。编辑给定源图时仍走局部编辑流程。

先判定流程、空间结构或概念关系。流程图以真实先后和分支条件定方向；结构图以截面/尺度和层级定位；概念图把归属、相关与因果用不同连线和图例表示。先列节点及边清单，分别记录对象、源定位、方向、数量、必要尺寸、单位和不确定性。无比例依据时标非按比例。把标签放在独立文本层，连接线在节点后方；由末端反查每条箭头的起点、终点及来源。局部修改只调整点名的节点、关系或样式，对比前后文本与连线拓扑。

## 执行与回读
先读 /input/case.json、task.md、材料、原图与 workorder，逐一列出 output_contract 原字段、目标文件名和验收尺寸。每个实体、关系和数值都应有可回查的 source（文件、页段或表行列）。在 /app/work 建工作副本。编辑题先解析原 SVG 的 viewBox、组、文字、路径 ID 与样式；在原树上仅修改目标元素，保留其余 ID 和几何。输出修改前后值与理由。截图作为参考时明确哪些结构系重建。避免以新画的简图替代已给的可编辑原图。
新建图可从本目录 figure.py 开始（Python 3.10+、matplotlib 3.6+）。最小示意 spec.json 为 {"nodes":[{"id":"sample","label":"Sample","xy":[0.3,0.5],"source":"示例段1"},{"id":"readout","label":"Readout","xy":[0.7,0.5],"source":"示例段2"}],"edges":[{"id":"measurement","from":"sample","to":"readout","type":"flow","source":"示例段2"}]}。运行 python /skills/weekly-skill/figure.py spec.json /app/work/render。xy 为相对画布位置，wh 控制宽高；边可设置 bend、uncertain。实际使用时根据材料重建 spec。原图编辑、科学结构、特殊统计编码或多面板超出该起点时，应使用 ElementTree/SVG 或编写本案绘图代码完成指定产物。显式检查运行环境字体覆盖所用语言。
将最终 SVG、实际 PNG/PDF、源数据映射、脚本/spec 和修改记录按案例规定路径存入 /app/output。按实际尺寸打开最终栅格图，核对文字、箭头端点、重叠、边界和图例；发现问题改源文件再渲染。用 XML 解析确认文字及图元可编辑，记录实际分辨率、字体、导出参数。写 result.json 保留原 case_id 和全部 output_contract 字段，引用实际存在的文件，区分完成、缺失材料与导出失败。不要用脚本、计划或自评分替代成品。

最后以实际工作单列出的文件名运行 python /skills/weekly-skill/verify.py /input/case.json /app/output 可编辑文件 导出文件。对于列表形式 output_contract，逐一填写每个根字段，例如 editable_source、export_artifact、content_map、compliance_checks、exceptions。content_map 逐元素/逐页指明 source locator、真实值及变换；compliance_checks 记录实际检查对象、判定与观察，exceptions 指明不可核验项及影响。验证器只检查字段和容器，另须打开预览核对内容与输出约定。
原 SVG 可按稳定 ID 局部改动：python /skills/weekly-skill/svg_edit.py original.svg edits.json revised.svg。edits 为数组，每项给 id、field、old、new；如示意 [{"id":"caption","field":"text","old":"Panel A","new":"Panel B"}]。值必须与原稿一致。完成后重新渲染 revised.svg 而非沿用旧预览，核对未修改对象及改动记录。

独立复核：运行 python /skills/weekly-skill/example.py。它在临时目录实际构造合成输入、执行上述专项工具、检查正确产物和错误输入；不会使用正式案例或改动输入文档。

已有示意图优先保留原始画布、分层和连接器。以真实 ID 建 objects=[{id,label,source}]（label 仅用于包含该文字的组），edges=[{id,from,to,type,source}]，运行 python /skills/weekly-skill/relations.py final.svg topology.json topology-check.json。逐边比较源材料的关系方向与成品箭头位置；observed_markers 为空时可能为路径绘制的箭头，须查看端点，不能据此断定无箭头。编辑时对锁定组做前后逐 ID 核对并保存局部变更区域。

多支路时 layers.py 按前驱重排，反馈边单列在顶部回路带；用 feedback=true 指明有证据的反馈。对自环、回路和长跨层边，在渲染页检查竖段是否穿过中间节点，需要时调整节点位置或在源图直接修线。edge.label 和可选 label_xy 保留条件/关系。生成图中节点形状 ID 与 “节点ID-label” 可单独定位，relations.py 自动反查对应标签，原图使用 label_id 指向实际文本组。

对有 ID 的源稿，运行 python /skills/weekly-skill/source_edit.py starting.svg edits.json final.svg。配置示例 {"protected":["unchanged-panel"],"edits":[{"id":"edge7","field":"marker-end","old":"url(#activation)","new":"url(#inhibition)","source":"材料第2段","reason":"依据原文改正调控语义"}]}。先查看真实 marker 几何并确认图例一致；只引用原 SVG 中存在的标记。线性纵轴柱高返修可用 bar={ticks:[[数据值,本地y],[数据值,本地y]],value:源表值,baseline:实际基线} 与 old={y:"原字符串",height:"原字符串"}。轴变换、对数轴或堆叠图须按实际坐标重算，不能套线性公式。脚本只执行已判定的修改；未被脚本覆盖的工单动作应直接操作 SVG（lxml/ElementTree）并留逐项差异。导出时始终以最后一次修改后的源图为唯一输入。

### 从源材料反查成品
使用 python /skills/weekly-skill/evidence.py /input claims.json EDITABLE checked.json。每条含 id、source={file,quote,定位} 与 target。来源 JSON 用 pointer（如 /results/0/value），CSV 用 record（表头后第一条为 1）和 column，PDF 用实际物理 page。SVG 的 target 给实际元素 id，PPTX 给从 1 起的 page 和可选 shape_id；可加 text 核对实际可见短语。数字片段匹配要求完整数值，不能把 4 从 40、−4、4.09 或 1e4 中截出当成证据。不同合法单位与舍入须在映射另写原值、变换与显示值。核对 review_ids 后，再判断证据能否支持主张；不要用逐字匹配代替科学判断。

### 验证已有 SVG 的箭头是否真的落在正确端口

对具有单向 marker 的真实 line/path/polyline，依原图或工单给出独立的挂接预期。运行 python /skills/weekly-skill/ports_audit.py final.svg expectation.json ports.json。例如一条边可写成 [{"id":"signal","from":{"id":"input-box","anchor":[1,0.5]},"to":{"id":"output-box","anchor":[0,0.5]},"marker":"arrow-forward","tolerance":2,"source":"原文图2和图例"}]。anchor 是本对象局部几何包围框内的比例，端口对象选实际边框，不选含长题注的整个组。脚本在无文档脚本、无网络的 Chromium 内解析 SVG，应用祖先变换和 CSS，按 marker-start 或 marker-end 还原实际方向并测量两端距离。tolerance 是根 viewBox 单位，按标注留白/线宽定，勿扩大来掩盖反接。marker ID 必须事先对照图例确认意义。路径轮廓直接画出的箭头、外部样式表或复杂沿曲线的边界端口，改用原图对照和人工核验。依赖 Playwright Python 和可用的 Chromium/Chrome；不能打开浏览器时如实记未验证。

### 独立重算显示在成品上的比较数值
在 evidence.py 的一条 claim 中可另加 calculation。例：observed 行 15 mV，reference 行 12 mV，相对变化为 (15−12)/12=25%，不是以 15 为分母的 20%。每个操作数都必须定位到真实的标量，并指明原单位。对长表以 where 核验行的条件；若原表有单位列，加 unit_column。JSON 可用 pointer 与 unit_pointer。示意：
```json
{"operation":"relative_percent","value":{"file":"signal.csv","record":2,"column":"response","where":{"group":"observed"},"unit":"mV","unit_column":"unit"},"reference":{"file":"signal.csv","record":1,"column":"response","where":{"group":"reference"},"unit":"mV","unit_column":"unit"},"places":1,"label_template":"Signal change: {value}%"}
```
用 target.id 或 target.page + target.shape_id 锁定真正承载这句话的对象。脚本从源值按十进制重算、按指定小数位四舍五入，然后核对该对象的实际文字。operation 可选 difference（目标减参照）、ratio、relative_percent、relative_decrease_percent（以参照为分母的降幅）或 percentage_points（两率均以百分数输入）。依照来源指定分母、单位、成对条件与舍入规则；转换单位时另存换算依据。目标文字和操作数不匹配、参照为零或单位不一致时，review_ids 会给出需复核的论断。该核查不替代统计显著性和因果解释。

含箭头 marker、pattern、mask 或 filter 时，svg_proof.py 选择 Inkscape 或 Playwright/Chromium 导出，避免基础转换器丢箭头或把网纹涂黑。浏览器导出时需将来源图片嵌入 SVG；输出记录实际渲染引擎。

### 以几何包含表达结构和层级
仅当来源明确给出“整体—组成部分”或“类别—成员”时使用：python /skills/weekly-skill/hierarchy.py structure.json OUT。输入 root 为完整树，各项含 id、label、source；每个非根节点另给 membership_source，指向它**属于该父节点**的证据。组还可设 members（子对象列表）和 columns（每行几个子对象）；长标题可用明确换行。font 选本机覆盖任务文字的字体，dpi 依工单。例如一个仪器的“读出组件”包含“探头”和“信号表”，而测量先后或信号流向应单独用连接图表达。
成品 hierarchy.svg 的嵌套 g、文本和边框可独立选择，叶节点及组有稳定 ID，按真实文字宽度与子分组尺寸自动排版。hierarchy-map.json 保存父 ID、成员依据及根 viewBox 的实际边界；工具从最终 SVG 导出 PDF/PNG。排版按最终 SVG 导出后端的字形墨迹实测。可从 hierarchy-map.json 的 label_measurement 与逐行基线复核。遇到缺字，请选择覆盖对应文字的本机字体；若交付要求转曲，请在最终稿目视核对字形。若同一对象参与多个关系，不可为了凑树虚构成员，可按原材料绘概念网络并复用实体标识。规范依据：[W3C SVG 2，g 分组](https://www.w3.org/TR/SVG2/struct.html#Groups)；对象层次由案例来源决定。

### 移动或改变尺寸时同步返修源连接器与独立标签
在原 SVG 上审核实际变换、连接器几何和 marker，再用同一个 edits.json 增加 attachments。edges 复用 ports_audit.py 字段：id（原生线/折线/单一开放路径）、from/to（节点 ID 和局部包围框内的比例 anchor）、marker、tolerance（根 viewBox 单位）与 source。labels 的每项含文本/组 ID、expected_text、port={id,anchor} 和 source。例如节点扩大后仍居中放置文本，port 可设 {"id":"stage-box","anchor":[0.5,0.5]}。不应随节点移动的图例、页脚和锁定区域列入 protected。运行 python /skills/weekly-skill/source_edit.py starting.svg edits.json final.svg。输入未对齐预期端口或与原文字不匹配时，请重新确认 ID 和科学关系。
程序在离线渲染器中分别读取修改前、改节点后和全部修改后的 SVG，包含嵌套 translate/scale/rotate 等原变换。marker-start 的方向与路径绘制方向相反，需要按逻辑的来源/目标填写 from/to。以根画布求出目标端口、映射到连接器局部坐标来重绑两端，折线保持原正交靠近方向；单个三次曲线保留前后切线控制向量。独立标签保留原中心到节点参考点的根坐标偏移、字号和旋转。原先已随节点同步移动的对象无需重复移动。检查 .edit-log.json 的 before、target、after、max_gap，并从最终 SVG 实际导出 PDF/PNG、查看箭头可见性、路径是否穿过其他对象、文字是否重叠。此模式不处理闭合轮廓、椭圆弧、复合子路径或双端箭头；手工依据原图编辑这些情况。纯二次曲线共用一个控制点，两端位移不同时取两者平均并复核形状。遇 CSS 几何覆盖、外部资源或无法可信度量的节点时，嵌入可信资源并重新测量；不要用放宽容差掩盖错接。
