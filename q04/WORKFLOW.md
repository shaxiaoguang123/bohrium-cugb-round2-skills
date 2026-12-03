## 修正原 SVG 的端口与箭头

先看原图与原始通道记录。对照设备编号及接口文字确认同名部件，区分物理接线、当前是否有读数、读数传递方向。证据不清时保留不确定项，不能按位置猜方向。对已有连线保留原对象和图层，在图纸坐标中指定新的折点。下例为合成的普通照度显示图，实际操作替换成工单原件。依赖 Python 3.10+、lxml、Playwright 和 Chromium，导出还需 Pillow、Poppler。PDF 取证用 pdftotext。

在空目录运行 `python /skills/weekly-skill/repair_example.py` 生成输入和成品。也可用生成的输入复跑：
```sh
S=/skills/weekly-skill
python "$S/source_edit.py" original.svg plan.json revised.svg
python "$S/svg_proof.py" revised.svg proof2 --before original.svg --protect legend --dpi 300
```
plan.json 示意如下。OUT、A、B 是实际接口图元的 ID。材料说明 OUT 到 B，原图误接 A 且起点有箭头。目标为 B 处单箭头。
```json
{"protected":["probe","display","legend"],"routes":[
 {"id":"reading","old":{"d":"M196 154H480V100H746"},"old_markers":["arrow",null,null],
  "from":{"id":"OUT"},"to":{"id":"B"},"via":[[340,137],[340,176]],"arrow":"arrow",
  "citation":{"file":"order.json","pointer":"/reading","quote":"Reading goes from OUT to B.","check_ports":true}}
]}
```
- old 填原属性字符串。line 用 x1、y1、x2、y2，polyline 用 points，单条开放折线路径用 d。脚本重画这条线，需保留的折点也要写入 via，按根 viewBox 坐标从起点到终点依序列出。line 只能是直线。曲线、多段独立路径、动画或复杂样式应单独处理。没有独立端口图元时，只有图纸明确位置才可用部件的局部包围框比例，如 `{"id":"display","anchor":[0,0.75]}`。默认居中。
- old_markers 是原图生效的起、中、终标记 ID，空值用 null。arrow 填原图已核准的**终点箭头** ID，方向未报告则填 null。此模式将整条线改为单向或无方向，双向线、内嵌中点符号需另做。同步检查图例和文字，不能把没有箭头解释为已断开。
- citation.file 相对计划文件或为绝对路径，定位用 JSON pointer、CSV record 和 column、PDF 物理 page，或引用纯文本。quote 取该位置原句。若原记录本身为含 from、to、direction 的 JSON 对象，且两端使用同一组图元 ID，设置 check_ports 为 true，逐项核对端口和方向状态 reported 或 unknown。其他输入省略此开关，脚本仅核对引文。务必从材料独立判断方向与工况。
- 打开 revised.edit-log.json，核对 before、after 中根坐标、实际端点、标记和来源摘要。脚本按最终 SVG 树在 Chromium 里回读，端点偏差超过 0.05 个根坐标单位或实际标记不符即停止。检查 PDF 和 PNG 中的实际箭头形状、遮挡、穿越、图例和保护区域。端点重合不能证明整条线路正确。若无 Chromium，按原图手工修订并记录未做自动几何检查。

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

编辑已有装置 SVG 后，从最终文件调用 svg_proof.py 导出 PDF/PNG。含 marker、pattern、mask 或 filter 的图优先用 Inkscape；缺失时可用 Playwright 和 Chromium。对照预览检查信号箭头的端部及仪器符号是否仍可见，并用连线端点与原工单确定方向；整张图有非白像素并不能发现单个箭头消失。

### 同一设备在不同工况下的方向图
先根据图纸/方法段确定装置、测量端、记录端及物理连接。给 ports.py 的 JSON 增加 operating_modes 数组，每项含 id、label（如“标定”）、source、states。states 按原连接 ID 逐条填写，例如 {"ref":{"status":"active","source":"标定段第2句","label":"1.00 V"},"sample":{"status":"inactive","source":"标定段明确隔离样品"},"log":{"status":"unknown","source":"该段未说明记录链是否工作"}}。不要用空缺自动代表断开；active/inactive/unknown 分别表示有证据的传输、已确认未激活、工况状态未报告。label 只能填写有来源的量值、单位或通道作用；必要时 label_xy 用本面板相对坐标定位。各面板共享部件与端口坐标，有活动证据的箭头使用材料/能量/信号原线型，其他两种状态按不同灰线图例表示。SVG ID 以工况 ID 和双连字符分隔，例如 calibration--ref-seg2。

对同一工况下不同活动连接，ports-map.json 的 overlaps 给出通道 ID 和重合线段两端坐标。检查图面是否会把独立电缆误读成共享干线。只有原文明确给出总线，才在对应各边给同一 bus，同时在 buses={总线名:来源位置} 声明证据；不同流类型仍须核对。发现重合时保留指定布线作为原始记录，按工单人工调整示意图折点并重新导出。当前检查针对正长度的共线段；交叉点、比例与图中局部放大仍需视觉对照。
