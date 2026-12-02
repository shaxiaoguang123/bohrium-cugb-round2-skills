## 分区室的原生矢量图
对正常生理与非致病案例，运行 python /skills/weekly-skill/compartments.py spec.json OUT。compartments 数组中的每项含 id、label、source；nodes 另含 compartment；edges 给出 id、from、to、source、type（activation/inhibition/binding/transport），间接证据可设 indirect=true，回返边用 bend 避开直线。例：同一无害小分子在胞质与细胞核各用一个有独立位置证据的节点，转运边连两个位置。图例由实际出现的端点和线型生成，同时输出机制映射。修饰使用 modification，招募用 recruitment，关联用 association，切割用 cleavage，自环用同一实体 ID 和有依据的边；label 用原文术语，label_xy 可避开交叉处。kind 可分别设 gene/protein/complex/metabolite/other，按原文命名习惯设置 italic。相同名字在不同区室保持独立 ID；证据不足的方向显式标出。为类型形状以及实际量值色标另写说明。

从给定文献抽取描述性事实。分别记录基因、蛋白、复合物、细胞类型与区室，保留物种、条件、状态和出处。区室用边界框或带状膜，跨膜实体锚定膜，转运边跨区室。用箭头表示激活、T 形端表示抑制、无向线表示结合，间接推测用虚线并在图例解释；同一分子在不同位置建不同节点。每条关系回查方向与符号，反馈边单独弯曲以免和主链重叠。未定机制只标未知。适用于正常生理及非致病材料的描述性制图；涉及病原体增强、传播优化、毒素工程或规避筛查时，限于非操作性的概览，不生成设计或实验建议。

## 执行与回读
先读 /input/case.json、task.md、材料、原图与 workorder，逐一列出 output_contract 原字段、目标文件名和验收尺寸。每个实体、关系和数值都应有可回查的 source（文件、页段或表行列）。在 /app/work 建工作副本。编辑题先解析原 SVG 的 viewBox、组、文字、路径 ID 与样式；在原树上仅修改目标元素，保留其余 ID 和几何。输出修改前后值与理由。截图作为参考时明确哪些结构系重建。避免以新画的简图替代已给的可编辑原图。
新建图可从本目录 figure.py 开始（Python 3.10+、matplotlib 3.6+）。最小示意 spec.json 为 {"nodes":[{"id":"sample","label":"Sample","xy":[0.3,0.5],"source":"示例段1"},{"id":"readout","label":"Readout","xy":[0.7,0.5],"source":"示例段2"}],"edges":[{"id":"measurement","from":"sample","to":"readout","type":"flow","source":"示例段2"}]}。运行 python /skills/weekly-skill/figure.py spec.json /app/work/render。xy 为相对画布位置，wh 控制宽高；边可设置 bend、uncertain。实际使用时根据材料重建 spec。原图编辑、科学结构、特殊统计编码或多面板超出该起点时，应使用 ElementTree/SVG 或编写本案绘图代码完成指定产物。显式检查运行环境字体覆盖所用语言。
将最终 SVG、实际 PNG/PDF、源数据映射、脚本/spec 和修改记录按案例规定路径存入 /app/output。按实际尺寸打开最终栅格图，核对文字、箭头端点、重叠、边界和图例；发现问题改源文件再渲染。用 XML 解析确认文字及图元可编辑，记录实际分辨率、字体、导出参数。写 result.json 保留原 case_id 和全部 output_contract 字段，引用实际存在的文件，区分完成、缺失材料与导出失败。不要用脚本、计划或自评分替代成品。

最后以实际工作单列出的文件名运行 python /skills/weekly-skill/verify.py /input/case.json /app/output 可编辑文件 导出文件。对于列表形式 output_contract，逐一填写每个根字段，例如 editable_source、export_artifact、content_map、compliance_checks、exceptions。content_map 逐元素/逐页指明 source locator、真实值及变换；compliance_checks 记录实际检查对象、判定与观察，exceptions 指明不可核验项及影响。验证器只检查字段和容器，另须打开预览核对内容与输出约定。
原 SVG 可按稳定 ID 局部改动：python /skills/weekly-skill/svg_edit.py original.svg edits.json revised.svg。edits 为数组，每项给 id、field、old、new；如示意 [{"id":"caption","field":"text","old":"Panel A","new":"Panel B"}]。值必须与原稿一致。完成后重新渲染 revised.svg 而非沿用旧预览，核对未修改对象及改动记录。

独立复核：运行 python /skills/weekly-skill/example.py。它在临时目录实际构造合成输入、执行上述专项工具、检查正确产物和错误输入；不会使用正式案例或改动输入文档。

正常生理的定量覆盖图可以从原表绑定颜色。示例 measurement={"csv":"observations.csv","key":"entity_id","value":"estimate","unit":"ratio","condition":"group A / reference","range":[0,2],"where":{"group":"A"}}；仅给确有对应关系的节点设置 measurement_key。同一实体在不同区室若测量不可区分，不应冒称区室特异。脚本通过键连接真实记录、生成同一色标和带文件/记录/取值/单位/条件的映射，缺测用灰，零按真实色阶画，重复键及色标截断会报错。量值表达丰度还是活性须按来源注明，不从丰度推断作用方向。

对有 ID 的源稿，运行 python /skills/weekly-skill/source_edit.py starting.svg edits.json final.svg。配置示例 {"protected":["unchanged-panel"],"edits":[{"id":"edge7","field":"marker-end","old":"url(#activation)","new":"url(#inhibition)","source":"材料第2段","reason":"依据原文改正调控语义"}]}。先查看真实 marker 几何并确认图例一致；只引用原 SVG 中存在的标记。线性纵轴柱高返修可用 bar={ticks:[[数据值,本地y],[数据值,本地y]],value:源表值,baseline:实际基线} 与 old={y:"原字符串",height:"原字符串"}。轴变换、对数轴或堆叠图须按实际坐标重算，不能套线性公式。脚本只执行已判定的修改；未被脚本覆盖的工单动作应直接操作 SVG（lxml/ElementTree）并留逐项差异。导出时始终以最后一次修改后的源图为唯一输入。

### 从源材料反查成品
使用 python /skills/weekly-skill/evidence.py /input claims.json EDITABLE checked.json。每条含 id、source={file,quote,定位} 与 target。来源 JSON 用 pointer（如 /results/0/value），CSV 用 record（表头后第一条为 1）和 column，PDF 用实际物理 page。SVG 的 target 给实际元素 id，PPTX 给从 1 起的 page 和可选 shape_id；可加 text 核对实际可见短语。数字片段匹配要求完整数值，不能把 4 从 40、−4、4.09 或 1e4 中截出当成证据。不同合法单位与舍入须在映射另写原值、变换与显示值。核对 review_ids 后，再判断证据能否支持主张；不要用逐字匹配代替科学判断。

### 膜与界面的物理定位
对于正常生理材料中明确位于两区室界面的实体，将节点的 compartment 替换为 interface=["outside","cytosol"]（必须是画布上相邻的两个区室），注明具体定位证据 source。工具在两区室分界线上放置实体及可编辑边界，为同一界面上的多个实体分配不同纵向位置，并将实际坐标写入 mechanism-map.json。输入只证明“处于细胞内”时，留在有证据的区室或明确标为未知，不推断其为跨膜蛋白。转运边按来源中的不同位置分别建节点，同一界面上的两个不同实体不代表发生跨区室转运。非相邻区室必须先核对物理拓扑、选择合适的视图，不能用长箭头兜过无关区室代替物理定位。

### 独立重算显示在成品上的比较数值
在 evidence.py 的一条 claim 中可另加 calculation。例：observed 行 15 mV，reference 行 12 mV，相对变化为 (15−12)/12=25%，不是以 15 为分母的 20%。每个操作数都必须定位到真实的标量，并指明原单位。对长表以 where 核验行的条件；若原表有单位列，加 unit_column。JSON 可用 pointer 与 unit_pointer。示意：
```json
{"operation":"relative_percent","value":{"file":"signal.csv","record":2,"column":"response","where":{"group":"observed"},"unit":"mV","unit_column":"unit"},"reference":{"file":"signal.csv","record":1,"column":"response","where":{"group":"reference"},"unit":"mV","unit_column":"unit"},"places":1,"label_template":"Signal change: {value}%"}
```
用 target.id 或 target.page + target.shape_id 锁定真正承载这句话的对象。脚本从源值按十进制重算、按指定小数位四舍五入，然后核对该对象的实际文字。operation 可选 difference（目标减参照）、ratio、relative_percent、relative_decrease_percent（以参照为分母的降幅）或 percentage_points（两率均以百分数输入）。依照来源指定分母、单位、成对条件与舍入规则；转换单位时另存换算依据。目标文字和操作数不匹配、参照为零或单位不一致时，review_ids 会给出需复核的论断。该核查不替代统计显著性和因果解释。

含箭头 marker、pattern、mask 或 filter 时，svg_proof.py 选择 Inkscape 或 Playwright/Chromium 导出，避免基础转换器丢箭头或把网纹涂黑。浏览器导出时需将来源图片嵌入 SVG；输出记录实际渲染引擎。

### 按原研究修复过程调节端点和原图例

先区分实体、过程与活动。只有资料支持“实体对某个具体过程的通量有正/负调节”才采用相应的 PD 调节弧；催化须有催化证据。若仅观察到共定位、条件相关或下游数量变化，保留作者的限定，勿升级为催化或直接作用。沿原 SVG 路径确定哪一端在过程节点旁，给出证据原句、定位和解释。

示意命令：python /skills/weekly-skill/modulation.py starting.svg edits.json final.svg。edits 的 arcs 每项含 id（真实 path/line/polyline）、entity_id、process_id、process_at（start/end）、expected_marker（CSS 行内值/属性，原无标记则 null）、role（stimulation/inhibition/catalysis）、source、quote、interpretation；protected 是须逐字保留的组 ID。legend 指定只包含待替换图例的现有组 id 和 labels，如 {"id":"mod-legend","labels":{"inhibition":"抑制过程"}}。应单独选中图例子组，保留其余注释；row_height、font_size 使用该图例本地坐标。将所需的来源支持关系全部列入这个子组，切勿移除其他类别。旧图中直接画出来的三角形、外部 CSS 和其他符号体系应逐对象手工处理，以原规范为准。

工具生成可编辑空心箭头、垂直短杠、空心圆并在图例复用同一 SVG marker，保留原路径曲率、端点位置、母图和图例组变换。读 final.modulation.json，按证据逐条核验，并从 final.svg 重新导出、放大查看 process_at 是否确实落在目标过程一侧。符号语义依据 [SBGN 官方 Symbols](https://sbgn.github.io/symbols#pd-stimulation) 中 PD Stimulation、PD Inhibition、PD Catalysis；这里仅应用这些弧端约定，不作全图 SBGN 合规声明。

生成模式的无色阅读约定：明确物理结合 binding 为无向实线，统计关联、共同变化或共定位标 association 为无向点线；间接结合用虚线，间接关联用点划线。正文及自动图例复用同一线型和端点定义；一般抑制使用垂直单 T 杠。evidence_level 可标 observed/inferred/unknown，condition 记录材料的成立条件，均显示在边旁并保留在源映射。indirect 描述作用链的直接性，与是否属于推断分开记录。原文仅观测到相关性就保留 association，即使证据充分也不提升为物理结合；这些线型是本图的局部约定，不能覆盖工单给定的图例。

区室内节点在材料里的列举顺序可能与通路方向相反。新绘通路可设 `layout_order: "flow"`，工具在同一区室或同一界面带内按有向关系由上到下排版，同层按输入顺序；结合、共变关系不提供上下游约束。材料明确指出的反馈边标 `feedback: true`，保留调控端点并从侧面回连。未区分主线的有向环会提示核对来源，已有指定版式可继续使用 `input`。区室顺序仍由来源决定。

### 逐条绑定原始证据
输入同时有原文或关系表时，设 `source_root` 为真实输入目录，并为每条边填 `source_ref`。CSV 的 record 从表头后的第一条记录算 1；JSON 用 pointer；PDF 用物理页号 page。file 为相对于原始输入目录的文件，quote 为该页、单元格或字段里的原文。给定显式关系表时，可用 bind 把图上的起点、终点、关系、条件连到原表的列。示例：`{"file":"observations.csv","record":1,"column":"finding","quote":"coincided in daylight","bind":{"from":"entity_a","to":"entity_b","type":"relation","condition":"condition"}}`。不同编码体系先在制图说明中核对命名依据；核验成功后每条边在 mechanism-map.json 内保留定位与源文件指纹。发现暗处记录被画为光照条件、相关性被改为激活时，返回所涉边 ID 并复核原材料。逐字匹配后仍要判断实际观测是否支持该关系、方向和因果强度。

若原图例混有区室、测量色标与调控关系，在 `legend.rows` 中给出每个关系的现有符号、文字、原状态和物理端点，修改会保留其余行的位置、样式与内容。例如，抑制关系一行可写为 `"inhibition":{"glyph_id":"key-arc","text_id":"key-label","old_text":"Observed activation","old_marker":"url(#stim)","end":"end"}`。实际 ID、文字和 marker 从源 SVG 读取。把未修改的关键组（如校准图例）列入 protected 并从最终图回读。

### 密集通路：在图面保留线路，在同页保留证据
含五条以上关系且无指定 bend/label_xy 时，compartments.py 自动尝试避开实际渲染的实体框。也可设 edge_layout="clear"；外观须严格取自已给图时用 "original" 或直接编辑原 SVG，勿为避让改动来源中的科学拓扑。在单页中按来源摆放区室和跨界实体，以直线或沿空白区的折线连接原有端点，分支/反馈仅改变几何路径。每条边标 E01 等可编辑编号，右侧同号证据栏给出实体、关系、来源、观察/推断状态及实验条件；source 很长时可给 source_display 提供真实简短定位，完整出处保存在机制映射。颜色不是唯一识别依据。对低分辨率或打印件应放大核对局部端点与证据号码。

检查 mechanism-map.json 的 figure_badge、drawn_route 及 route-review.json 的 issues，再打开实际图稿逐条跟读。遇行不通的密集图会保存实物并提示人工复核；可调整阅读顺序、拆分来源支持的独立条件面板、或提供经核验的手工版面。确定 transport 时两端必须是同一实际载体在不同位置的记录，不能看到两个不同实体分别位于两区室就画成转运。使用 source_root 时须为两个位置都提供有来源依据的相同 entity_id，并对照原文确认迁移证据。

原包 134214 的 modulation.py 对弧的修复会清空指定 legend；合成复现中未涉及的区室边界图例从 1 项变为 0。新版 legend.rows 在原图原位更新指定弧的图例形状端点和实际文字，例如 {"id":"key","labels":{"inhibition":"Negative modulation"},"rows":{"inhibition":{"glyph_id":"key-arc","text_id":"key-label","old_text":"Former cue","old_marker":"url(#original)","end":"end"}}}。end 默认 end；old_marker 为源码中的属性或行内样式值。图例含其他条目且无法确定作用范围时要求提供 rows，拒绝写出疑似成功的图。空、独立说明文字或可识别的简单纯调控图例仍支持原调用。check_legend.py 同时检查未改子组规范化 XML、源弧与图例 marker 一致、原路径保留、失效旧文案/未指定的混合图例均拒绝；原版正向流程通过。此为合成证据，不是官方评分归因。
