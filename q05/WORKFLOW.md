## 单页主张与证据组合
python /skills/weekly-skill/abstract.py abstract.json OUT 输出一页 SVG/PDF/PNG 及 panel-map.json。输入 title 与 question、method、result、conclusion 四项，各含 text、source，可选 heading。method.steps 可给最多四个有定位的步骤 {label,source}；result.series 可写 {"csv":"summary.csv","category":"group","value":"estimate","ylabel":"Error (mm)"}。结果栏从表格真实读取独立类别的估计值，SVG 图元携带记录号，可复算、更换数据重绘。不适合柱图或需误差线时改用原论文图或相应统计编码；没有数据时保留有证据的文字结果。按期刊最终宽度检查换行，长文案先压缩，禁止删科学限定词。

先写一条有条件的核心主张，再从论文挑一项直接支持它的结果。按问题→实际方法→关键结果→有边界的结论形成单页阅读顺序，用相同对象在各面板重复出现建立联系。方法示意与定量结果用不同图形语法；只有真实数据才画坐标、点或误差。每个核心数字保留比较对象、单位、样本范围和原图号。复杂面板可分别绘成 SVG 后以独立 group 合并，统一字号、色板、图例、页边距。缩小到期刊目标宽度检查四个环节能否辨认，删掉重复文字而保留科学限定。

## 执行与回读
先读 /input/case.json、task.md、材料、原图与 workorder，逐一列出 output_contract 原字段、目标文件名和验收尺寸。每个实体、关系和数值都应有可回查的 source（文件、页段或表行列）。在 /app/work 建工作副本。编辑题先解析原 SVG 的 viewBox、组、文字、路径 ID 与样式；在原树上仅修改目标元素，保留其余 ID 和几何。输出修改前后值与理由。截图作为参考时明确哪些结构系重建。避免以新画的简图替代已给的可编辑原图。
新建图可从本目录 figure.py 开始（Python 3.10+、matplotlib 3.6+）。最小示意 spec.json 为 {"nodes":[{"id":"sample","label":"Sample","xy":[0.3,0.5],"source":"示例段1"},{"id":"readout","label":"Readout","xy":[0.7,0.5],"source":"示例段2"}],"edges":[{"id":"measurement","from":"sample","to":"readout","type":"flow","source":"示例段2"}]}。运行 python /skills/weekly-skill/figure.py spec.json /app/work/render。xy 为相对画布位置，wh 控制宽高；边可设置 bend、uncertain。实际使用时根据材料重建 spec。原图编辑、科学结构、特殊统计编码或多面板超出该起点时，应使用 ElementTree/SVG 或编写本案绘图代码完成指定产物。显式检查运行环境字体覆盖所用语言。
将最终 SVG、实际 PNG/PDF、源数据映射、脚本/spec 和修改记录按案例规定路径存入 /app/output。按实际尺寸打开最终栅格图，核对文字、箭头端点、重叠、边界和图例；发现问题改源文件再渲染。用 XML 解析确认文字及图元可编辑，记录实际分辨率、字体、导出参数。写 result.json 保留原 case_id 和全部 output_contract 字段，引用实际存在的文件，区分完成、缺失材料与导出失败。不要用脚本、计划或自评分替代成品。

最后以实际工作单列出的文件名运行 python /skills/weekly-skill/verify.py /input/case.json /app/output 可编辑文件 导出文件。对于列表形式 output_contract，逐一填写每个根字段，例如 editable_source、export_artifact、content_map、compliance_checks、exceptions。content_map 逐元素/逐页指明 source locator、真实值及变换；compliance_checks 记录实际检查对象、判定与观察，exceptions 指明不可核验项及影响。验证器只检查字段和容器，另须打开预览核对内容与输出约定。
原 SVG 可按稳定 ID 局部改动：python /skills/weekly-skill/svg_edit.py original.svg edits.json revised.svg。edits 为数组，每项给 id、field、old、new；如示意 [{"id":"caption","field":"text","old":"Panel A","new":"Panel B"}]。值必须与原稿一致。完成后重新渲染 revised.svg 而非沿用旧预览，核对未修改对象及改动记录。

独立复核：运行 python /skills/weekly-skill/example.py。它在临时目录实际构造合成输入、执行上述专项工具、检查正确产物和错误输入；不会使用正式案例或改动输入文档。

核心结果为显微图、实测图像或原论文曲线、且材料未提供足够数据时，在 result 或 method 内使用 source_panel={"file":"paper.pdf","page":3,"crop":[x0,y0,x1,y1]}。PDF 坐标以原页左上为原点，PNG/JPEG 用像素框。abstract.py 将真实选区置入单页，并记录源文件哈希与裁剪尺寸；标题与结论仍是可编辑文字。保留原比例尺、图例、单位及误差说明；截图内容标“来源图像”，不要从像素反推精确数值。若原文给出结构化数据且任务要求可编辑曲线，改用原数据重绘。

期刊规定宽高时填写 size_mm=[宽,高]，body_pt 为最终印刷磅数。abstract.py 以实际字体和画布测量文字，不靠固定字符数猜换行，给中英文各面板输出稳定 claim ID、实际行数及 print-check.json。文字侵入图表、原图或方法区时仍保留真实导出件，返回待修面板；优先精简冗词或改布局，重新导出后再标完成。不可为通过检查而删除比较条件、单位或限制。

对有 ID 的源稿，运行 python /skills/weekly-skill/source_edit.py starting.svg edits.json final.svg。配置示例 {"protected":["unchanged-panel"],"edits":[{"id":"edge7","field":"marker-end","old":"url(#activation)","new":"url(#inhibition)","source":"材料第2段","reason":"依据原文改正调控语义"}]}。先查看真实 marker 几何并确认图例一致；只引用原 SVG 中存在的标记。线性纵轴柱高返修可用 bar={ticks:[[数据值,本地y],[数据值,本地y]],value:源表值,baseline:实际基线} 与 old={y:"原字符串",height:"原字符串"}。轴变换、对数轴或堆叠图须按实际坐标重算，不能套线性公式。脚本只执行已判定的修改；未被脚本覆盖的工单动作应直接操作 SVG（lxml/ElementTree）并留逐项差异。导出时始终以最后一次修改后的源图为唯一输入。

### 从源材料反查成品
使用 python /skills/weekly-skill/evidence.py /input claims.json EDITABLE checked.json。每条含 id、source={file,quote,定位} 与 target。来源 JSON 用 pointer（如 /results/0/value），CSV 用 record（表头后第一条为 1）和 column，PDF 用实际物理 page。SVG 的 target 给实际元素 id，PPTX 给从 1 起的 page 和可选 shape_id；可加 text 核对实际可见短语。数字片段匹配要求完整数值，不能把 4 从 40、−4、4.09 或 1e4 中截出当成证据。不同合法单位与舍入须在映射另写原值、变换与显示值。核对 review_ids 后，再判断证据能否支持主张；不要用逐字匹配代替科学判断。
