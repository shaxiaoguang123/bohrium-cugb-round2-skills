## 重复测量和误差线
当工单要求对独立样本绘均值和 SD/SEM 时，运行 python /skills/weekly-skill/replicates.py spec.json OUT。示意配置 {"csv":"raw.csv","group":"condition","unit_id":"sample","value":"signal","ylabel":"Signal (mV)","error":"SEM"}。每个点保存 CSV 记录号与样本 ID，每组输出 n、均值、误差和原始观测。SD 用 n−1，SEM=SD/√n，单样本组仅画观测和均值。遇同组相同样本先根据实验定义处理技术重复，禁止自动当成额外样本。配对比较、加权估计或 CI 使用案例规定方法，不套用此汇总。

输入先检查表头、类型、行数、缺失、重复、分组、测量单位、独立样本与重复测量。画分布用点/箱图，连续自变量用散点或有序折线；柱状图默认从零开始。仅按任务定义聚合，明确 n 与 SD/SE/CI；不能从均值推导标准差或显著性。长表先按实际系列拆分，保留原始行号，标记过滤原因。绘图后反查极值、首末点、组别与图例，核对线性/对数轴及单位换算。数值模式示例 spec 为 {"xlabel":"Time (s)","ylabel":"Signal (V)","series":[{"id":"s1","kind":"scatter","csv":"measure.csv","x":"time","y":"signal","label":"Sample","source":"measure.csv, time/signal"}]}。CSV 文件须有相应列。已有误差列可设 error；复杂图用实际脚本扩展绘制，勿将缺值填零。

## 执行与回读
先读 /input/case.json、task.md、材料、原图与 workorder，逐一列出 output_contract 原字段、目标文件名和验收尺寸。每个实体、关系和数值都应有可回查的 source（文件、页段或表行列）。在 /app/work 建工作副本。编辑题先解析原 SVG 的 viewBox、组、文字、路径 ID 与样式；在原树上仅修改目标元素，保留其余 ID 和几何。输出修改前后值与理由。截图作为参考时明确哪些结构系重建。避免以新画的简图替代已给的可编辑原图。
新建图可从本目录 figure.py 开始（Python 3.10+、matplotlib 3.6+）。最小示意 spec.json 为 {"nodes":[{"id":"sample","label":"Sample","xy":[0.3,0.5],"source":"示例段1"},{"id":"readout","label":"Readout","xy":[0.7,0.5],"source":"示例段2"}],"edges":[{"id":"measurement","from":"sample","to":"readout","type":"flow","source":"示例段2"}]}。运行 python /skills/weekly-skill/figure.py spec.json /app/work/render。xy 为相对画布位置，wh 控制宽高；边可设置 bend、uncertain。实际使用时根据材料重建 spec。原图编辑、科学结构、特殊统计编码或多面板超出该起点时，应使用 ElementTree/SVG 或编写本案绘图代码完成指定产物。显式检查运行环境字体覆盖所用语言。
将最终 SVG、实际 PNG/PDF、源数据映射、脚本/spec 和修改记录按案例规定路径存入 /app/output。按实际尺寸打开最终栅格图，核对文字、箭头端点、重叠、边界和图例；发现问题改源文件再渲染。用 XML 解析确认文字及图元可编辑，记录实际分辨率、字体、导出参数。写 result.json 保留原 case_id 和全部 output_contract 字段，引用实际存在的文件，区分完成、缺失材料与导出失败。不要用脚本、计划或自评分替代成品。

最后以实际工作单列出的文件名运行 python /skills/weekly-skill/verify.py /input/case.json /app/output 可编辑文件 导出文件。对于列表形式 output_contract，逐一填写每个根字段，例如 editable_source、export_artifact、content_map、compliance_checks、exceptions。content_map 逐元素/逐页指明 source locator、真实值及变换；compliance_checks 记录实际检查对象、判定与观察，exceptions 指明不可核验项及影响。验证器只检查字段和容器，另须打开预览核对内容与输出约定。
原 SVG 可按稳定 ID 局部改动：python /skills/weekly-skill/svg_edit.py original.svg edits.json revised.svg。edits 为数组，每项给 id、field、old、new；如示意 [{"id":"caption","field":"text","old":"Panel A","new":"Panel B"}]。值必须与原稿一致。完成后重新渲染 revised.svg 而非沿用旧预览，核对未修改对象及改动记录。

独立复核：运行 python /skills/weekly-skill/example.py。它在临时目录实际构造合成输入、执行上述专项工具、检查正确产物和错误输入；不会使用正式案例或改动输入文档。

多图/多系列以原表为唯一数值来源。python /skills/weekly-skill/panels.py spec.json OUT；spec 含 csv、series（系列列名）、panels，每项例如 {"title":"a · Signal","kind":"bar","where":{"phase":"test"},"x":"condition","y":"mean","error":"se","error_kind":"SEM across independent samples","xlabel":"Condition","ylabel":"Signal (mV)"}。kind 也支持 scatter、line。组色在多面板保持一致，每个柱或点都有来自原 CSV 数据记录的 SVG id。用 point-map.json 对照首末值、极值、单位、误差解释和筛选条件；折线重复 x 或柱图重复类别时先厘清实验单位，不能将重复误作独立系列。
