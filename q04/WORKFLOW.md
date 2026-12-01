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
