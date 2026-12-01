## 有接口的装置图
普通设备按真实部件及接口建模，python /skills/weekly-skill/ports.py layout.json OUT。components 每项含 id、label、source、box=[左,底,宽,高]（0–1）与 ports，如 {"id":"out","side":"R","offset":0.5,"kind":"signal","direction":"out"}。connections 每项含 id、from、to（如 sensor.out、meter.in）、source，可用 via 指定折点避开部件。物料、能量、信号各有独立线型。查看 ports-map.json 核对每个连接的实际折线、来源、接口方向和未接端口；开放端有明确依据时写 open_reason。无资料说明的管路不补线。

先区分装置空间图与方法路线图。装置以部件清单、已有接口标签与位置作依据，逐端记录物料、信号或能量流，不从物理邻近推断管路。缺尺寸标非按比例，未给接口保留问号。路线按实际输入、阶段、分支条件、输出和回退组织，区分并行与串行，阶段编号与原文一致。用不同线型和端点而非仅颜色区分流向，图例逐项配对。验收时逐件计数、逐端追踪，记录增删部件或改向。仅处理普通科研设备和非危险流程。

## 执行与回读
先读 /input/case.json、task.md、材料、原图与 workorder，逐一列出 output_contract 原字段、目标文件名和验收尺寸。每个实体、关系和数值都应有可回查的 source（文件、页段或表行列）。在 /app/work 建工作副本。编辑题先解析原 SVG 的 viewBox、组、文字、路径 ID 与样式；在原树上仅修改目标元素，保留其余 ID 和几何。输出修改前后值与理由。截图作为参考时明确哪些结构系重建。避免以新画的简图替代已给的可编辑原图。
新建图可从本目录 figure.py 开始（Python 3.10+、matplotlib 3.6+）。最小示意 spec.json 为 {"nodes":[{"id":"sample","label":"Sample","xy":[0.3,0.5],"source":"示例段1"},{"id":"readout","label":"Readout","xy":[0.7,0.5],"source":"示例段2"}],"edges":[{"id":"measurement","from":"sample","to":"readout","type":"flow","source":"示例段2"}]}。运行 python /skills/weekly-skill/figure.py spec.json /app/work/render。xy 为相对画布位置，wh 控制宽高；边可设置 bend、uncertain。实际使用时根据材料重建 spec。原图编辑、科学结构、特殊统计编码或多面板超出该起点时，应使用 ElementTree/SVG 或编写本案绘图代码完成指定产物。显式检查运行环境字体覆盖所用语言。
将最终 SVG、实际 PNG/PDF、源数据映射、脚本/spec 和修改记录按案例规定路径存入 /app/output。按实际尺寸打开最终栅格图，核对文字、箭头端点、重叠、边界和图例；发现问题改源文件再渲染。用 XML 解析确认文字及图元可编辑，记录实际分辨率、字体、导出参数。写 result.json 保留原 case_id 和全部 output_contract 字段，引用实际存在的文件，区分完成、缺失材料与导出失败。不要用脚本、计划或自评分替代成品。

最后以实际工作单列出的文件名运行 python /skills/weekly-skill/verify.py /input/case.json /app/output 可编辑文件 导出文件。对于列表形式 output_contract，逐一填写每个根字段，例如 editable_source、export_artifact、content_map、compliance_checks、exceptions。content_map 逐元素/逐页指明 source locator、真实值及变换；compliance_checks 记录实际检查对象、判定与观察，exceptions 指明不可核验项及影响。验证器只检查字段和容器，另须打开预览核对内容与输出约定。
原 SVG 可按稳定 ID 局部改动：python /skills/weekly-skill/svg_edit.py original.svg edits.json revised.svg。edits 为数组，每项给 id、field、old、new；如示意 [{"id":"caption","field":"text","old":"Panel A","new":"Panel B"}]。值必须与原稿一致。完成后重新渲染 revised.svg 而非沿用旧预览，核对未修改对象及改动记录。

独立复核：运行 python /skills/weekly-skill/example.py。它在临时目录实际构造合成输入、执行上述专项工具、检查正确产物和错误输入；不会使用正式案例或改动输入文档。

线路接对也可能画错。ports.py 将每段折线与全部器件矩形相交核对，报告穿过元件内部的线段及元件名；若工单并未指定内线，调整 via 再画。对必需端口列明起点、终点、方向、材料/信号/能量类型，逐端以来源核对。仅当图面要求的穿越、回路和开放端都已给出依据或明确例外后写完成。复杂普通设备含局部放大时，标注放大区与主图同一部件 ID，并保持接口编号一致。

对普通设备的**已证实**连接可设 route="orthogonal"，按出入端朝向寻找避开部件内部的正交折线，以线长和折点数量选择路线，保存实际经过的坐标。它只推算图纸上的连线路径，不能推断真实布线或新增接口；工单规定的走线仍用 via。交叉但不相连的导线需明确标跨线或无连接点。找不到可行路线时重新布局或根据实物标注。

对有 ID 的源稿，运行 python /skills/weekly-skill/source_edit.py starting.svg edits.json final.svg。配置示例 {"protected":["unchanged-panel"],"edits":[{"id":"edge7","field":"marker-end","old":"url(#activation)","new":"url(#inhibition)","source":"材料第2段","reason":"依据原文改正调控语义"}]}。先查看真实 marker 几何并确认图例一致；只引用原 SVG 中存在的标记。线性纵轴柱高返修可用 bar={ticks:[[数据值,本地y],[数据值,本地y]],value:源表值,baseline:实际基线} 与 old={y:"原字符串",height:"原字符串"}。轴变换、对数轴或堆叠图须按实际坐标重算，不能套线性公式。脚本只执行已判定的修改；未被脚本覆盖的工单动作应直接操作 SVG（lxml/ElementTree）并留逐项差异。导出时始终以最后一次修改后的源图为唯一输入。

### 从源材料反查成品
使用 python /skills/weekly-skill/evidence.py /input claims.json EDITABLE checked.json。每条含 id、source={file,quote,定位} 与 target。来源 JSON 用 pointer（如 /results/0/value），CSV 用 record（表头后第一条为 1）和 column，PDF 用实际物理 page。SVG 的 target 给实际元素 id，PPTX 给从 1 起的 page 和可选 shape_id；可加 text 核对实际可见短语。数字片段匹配要求完整数值，不能把 4 从 40、−4、4.09 或 1e4 中截出当成证据。不同合法单位与舍入须在映射另写原值、变换与显示值。核对 review_ids 后，再判断证据能否支持主张；不要用逐字匹配代替科学判断。

### 技术路线的阶段、交接与返工
当输入给出实验方法阶段、依赖或里程碑，用 python /skills/weekly-skill/stages.py route.json OUT。external_inputs 为外部输入名到原文定位的映射；stages 数组每项含 id、label、source、inputs、outputs，可用 milestone=true 表示来源中真实存在的里程碑。links 必须明确是哪项工序输出交给下一步，例如 {"id":"handoff","from":"measure","to":"check","artifact":"readings","source":"方法段3"}。并行分支无依赖时会排入同列。真实返工边另设 repeat=true、condition 并给判断依据，不把返工作为首次执行所需数据的来源。检查 stage-map.json 中的交付物、反馈条件与次序；缺输入来源、错误交接名和未声明循环会停止生成。工单是原图编辑时仍走源图局部修改，保留未更动对象。

### 独立重算显示在成品上的比较数值
在 evidence.py 的一条 claim 中可另加 calculation。例：observed 行 15 mV，reference 行 12 mV，相对变化为 (15−12)/12=25%，不是以 15 为分母的 20%。每个操作数都必须定位到真实的标量，并指明原单位。对长表以 where 核验行的条件；若原表有单位列，加 unit_column。JSON 可用 pointer 与 unit_pointer。示意：
```json
{"operation":"relative_percent","value":{"file":"signal.csv","record":2,"column":"response","where":{"group":"observed"},"unit":"mV","unit_column":"unit"},"reference":{"file":"signal.csv","record":1,"column":"response","where":{"group":"reference"},"unit":"mV","unit_column":"unit"},"places":1,"label_template":"Signal change: {value}%"}
```
用 target.id 或 target.page + target.shape_id 锁定真正承载这句话的对象。脚本从源值按十进制重算、按指定小数位四舍五入，然后核对该对象的实际文字。operation 可选 difference（目标减参照）、ratio、relative_percent、relative_decrease_percent（以参照为分母的降幅）或 percentage_points（两率均以百分数输入）。依照来源指定分母、单位、成对条件与舍入规则；转换单位时另存换算依据。目标文字和操作数不匹配、参照为零或单位不一致时，review_ids 会给出需复核的论断。该核查不替代统计显著性和因果解释。

含箭头 marker、pattern、mask 或 filter 时，svg_proof.py 选择 Inkscape 或 Playwright/Chromium 导出，避免基础转换器丢箭头或把网纹涂黑。浏览器导出时需将来源图片嵌入 SVG；输出记录实际渲染引擎。

### 在原图中增补实物部件
原 SVG 已有器件 symbol 和流向 marker 时，优先复用它们。python /skills/weekly-skill/extend_source.py starting.svg additions.json final.svg。layer 指向原图的实物组（不要把图例/局部放大当成实物）；counts 以符号 ID 为键，值为 {"before":1,"after":2}。add 每项给 id、symbol、原始设备位号 tag、source、box=[x,y,w,h]、tag_at=[x,y]；均使用所选组的本地坐标。links 可为新增或原有实例增补有依据的连接，记录 from、to、points、原图 marker 名、stroke 或已有 class、source。脚本只接收源图已有的符号，保存实际可编辑的 use/文字/线及 BOM 映射。放置位置和端口走线由实际工单/原图决定。把 final.bom.json 的每条实例及连接映射纳入结果，并在真实导出中查看 SVG 符号、流向和位号。图内无 symbol 时沿用 ports.py 或直接改原图；不要为了复用符号改写整张底图。

设计参考：ISA5.1 委员会关于器件标识及符号体系的目标；W3C SVG 2 的 defs、symbol 与 use 机制。这里复用案例自己的符号，不宣称为特定 ISA 图纸标准认证。
https://www.isa.org/standards-and-publications/isa-standards/isa-standards-committees/isa5-1
https://www.w3.org/TR/SVG2/struct.html#UseElement

连线的 points 以目标设备层坐标为准；起终点须分别落在 from/to 实例的图符视口边界，支持逐层 SVG transform、旋转和缩放。若图符留白使实际端口位于内部、组装件含多个符号、或坐标以百分比/CSS 给出，应从原稿确认端口，分别提供 from_port 或 to_port，例如 {"at":[80,44],"source":"原图接口 P1 测量坐标，设备层"}。脚本校验实际首末折点与声明一致，不把装饰文字或任意元素当设备。位置校正仅影响图纸表达，不改变原理连接依据。
