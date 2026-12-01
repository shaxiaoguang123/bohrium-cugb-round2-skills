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
