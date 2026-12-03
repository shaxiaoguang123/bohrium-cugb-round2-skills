## 修订原柱图并从投稿成品反算数值

适用场景是原图已有可编辑矩形柱、独立数字标签和单一线性轴，现有修订表，而稿件还规定栏宽、字号或分辨率。仅用于普通非负实心竖柱。带置信区间时还须同步区间，不可单独更新柱高。需要更正测点及非对称区间时见 INTERVAL-EDIT.md。

在工作副本中运行 `python /skills/weekly-skill/bar_proof.py original.svg order.json OUT`。需要 Python 3.10+、lxml、Pillow、PyMuPDF、Playwright 与 Chromium，以及 Poppler 的 pdftoppm。下例仅示意参数。宽度、字号、DPI 和色彩要求必须从当前工单读取。
```json
{"before":"old.csv","after":"corrected.csv","where":{"mode":"room"},
 "key":"id","value":"v","unit_column":"unit","unit":"nm","axis_title":"Optical drift (nm)",
 "width_mm":115,"dpi":300,"min_pt":8,"protected":["axis"],
 "ticks":[{"mark":"k0","label":"v0"},{"mark":"k10","label":"v10"},{"mark":"k20","label":"v20"},{"mark":"k30","label":"v30"}],
 "bars":{"A":{"id":"barA","readout":"labelA","color":"#147b75"},
         "B":{"id":"barB","readout":"labelB","color":"#147b75"},
         "C":{"id":"barC","readout":"labelC","color":"#147b75"}}}
```

- 以计划文件为相对路径起点。按条件选择两版记录后，键必须唯一并覆盖全部列出的柱。先核对原值、原标签、单位和轴的线性关系。ticks 给至少三个实际水平短刻度线及其左侧数值文本 ID。图元应在同一根坐标系，类目为轴下方独立短词，数值为未加前后缀的十进制文本。颜色写最终预期的六位 RGB。
- 程序保持 viewBox，按指定宽度等比设置物理页宽。从真实 PDF 读取刻度线与对应数字，用它们重新标定坐标。从 Poppler 生成的 PNG 在每根柱内取三条纵向扫描线，检查可见色带是否连续、是否从零开始、终点反算值与源值之差是否在两像素容差内。容差用于识别栅格边缘，不决定科学舍入精度。零值必须另查标签和原记录，不能凭空白判断。
- 如果裁剪仍挡住柱顶，先检查实际 SVG 的 clip-path 及其用途。只有确认工单允许移除该柱**局部**过期裁剪时，才在对应 bars 项增加 `"remove_clip":"url(#oldCrop)","reason":"填写授权依据和原因"`。工具核对旧属性，保留共享定义和其他对象。父组裁剪、错误遮挡、复杂变换需单独处理。未通过时不要把旧输出误认作本次成功，给每版使用独立 OUT。
- 通过后查看 figure.svg、figure.pdf、figure.png、figure.tif 和 publication.json。报告含源哈希、实际记录号、印刷刻度、三条反算值、两像素对应容差、实测宽度、最小字号、嵌入字体和文件摘要。逐项核对实际形状、标题、图例与单位。TIFF 仅为无损 LZW RGB，不保证 CMYK、ICC、透明背景或任何指定印刷标准。字体嵌入也不保证未替换，仍需按要求核对字体名及字形。
- 堆叠柱、对数轴、断轴、图案填充、显著性括号、按像素扫描无法分离的遮挡或复杂图形应按实际模型另行复核，不能套用此几何检查。单纯检查 SVG 数值、画布尺寸或有非白像素均不能证明稿件正确。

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

遇到时间或剂量序列，先找来源中的时点计划、采集记录和缺测码。若有逐组采样计划，在相应 line 面板加入 `"sampling":{"schedule":{"csv":"schedule.csv","series":"channel","x":"planned_s"},"missing_values":["ND"],"source":"实验记录第2段：ND 指未采集"}`。计划长表每行指定一个组和一个数值时点，须覆盖本条件的完整计划；默认继承面板 where，可在 schedule.where 明确其自身条件字段。完整计划外仍有实际记录时先核实，避免静默丢行。若只有记录内缺测码，仅给 missing_values 和其来源。先核对码表：若 ND 在当前资料中指低于检测限，应保留为删失观测，按工单单独标记检测限；仅当该码明确定义为未采集时才用作缺测。不能凭阈值把大的时间差判为缺测。原数据只给零散观测、没有连续性依据时选 scatter。缺测点只标在横轴下方按系列分开的轨道（sampling.label 可按稿件语言改名），不占据数值 y。真实零仍在数值轴。line-map.json 分别保存原始与计划记录号（各自表头不计、首条为 1）、原始码、断开位置和可选中的连续线段 ID；planned_absence 是计划有而原表无行，reported_missing 是原表明确记录的缺测。用母表反查数据及单位，再查看最终 PDF 的断线和轨道。绘图依据见 [Matplotlib 官方缺测示例](https://matplotlib.org/stable/gallery/lines_bars_and_markers/masked_demo.html)。


非对称区间用 interval=["lower","upper"] 和 error_kind（如原文给出的 95% CI），上下界按**端点**读取。point-map.json 保存每个点的实际 lower、upper、字段和轴尺度。宽度不相等的置信区间不可替成对称误差。对正值跨数量级数据可用 yscale="log" 的散点或折线；任一端点非正即停止并改选不会丢失观测的编码。只在来源确实支持时使用连续连线。

对有 ID 的源稿，运行 python /skills/weekly-skill/source_edit.py starting.svg edits.json final.svg。配置示例 {"protected":["unchanged-panel"],"edits":[{"id":"edge7","field":"marker-end","old":"url(#activation)","new":"url(#inhibition)","source":"材料第2段","reason":"依据原文改正调控语义"}]}。先查看真实 marker 几何并确认图例一致；只引用原 SVG 中存在的标记。线性纵轴柱高返修可用 bar={ticks:[[数据值,本地y],[数据值,本地y]],value:源表值,baseline:实际基线} 与 old={y:"原字符串",height:"原字符串"}。轴变换、对数轴或堆叠图须按实际坐标重算，不能套线性公式。脚本只执行已判定的修改；未被脚本覆盖的工单动作应直接操作 SVG（lxml/ElementTree）并留逐项差异。导出时始终以最后一次修改后的源图为唯一输入。

### 从源材料反查成品
使用 python /skills/weekly-skill/evidence.py /input claims.json EDITABLE checked.json。每条含 id、source={file,quote,定位} 与 target。来源 JSON 用 pointer（如 /results/0/value），CSV 用 record（表头后第一条为 1）和 column，PDF 用实际物理 page。SVG 的 target 给实际元素 id，PPTX 给从 1 起的 page 和可选 shape_id；可加 text 核对实际可见短语。数字片段匹配要求完整数值，不能把 4 从 40、−4、4.09 或 1e4 中截出当成证据。不同合法单位与舍入须在映射另写原值、变换与显示值。核对 review_ids 后，再判断证据能否支持主张；不要用逐字匹配代替科学判断。

### 可编辑的矩阵热图
运行 python /skills/weekly-skill/heatmap.py spec.json OUT。最小 spec 为 {"csv":"matrix.csv","row":"sample","column":"condition","value":"delta","unit":"Δ signal (mV)","range":[-3,8],"center":0,"missing_tokens":["","NA"],"annotate":true}。每个选中的行列组合应只有一条已定义统计口径的记录；重复时先验证独立样本与聚合规则。可指定 where、row_order、column_order、size、label_angle、dpi；仅在零/其他中心具有科学解释时指定 center。多个图共用色标时显式使用同一 range 与 cmap。超出色域直接报错。SVG 保留独立矩形与文字；cell-map.json 可由图元 ID 回溯实际 CSV 记录、筛选条件、数值/缺测标记和填色。显式 NA 与没有该组合均画斜纹，账本中分别标出；实测零按色标绘制。

### 独立重算显示在成品上的比较数值
在 evidence.py 的一条 claim 中可另加 calculation。例：observed 行 15 mV，reference 行 12 mV，相对变化为 (15−12)/12=25%，不是以 15 为分母的 20%。每个操作数都必须定位到真实的标量，并指明原单位。对长表以 where 核验行的条件；若原表有单位列，加 unit_column。JSON 可用 pointer 与 unit_pointer。示意：
```json
{"operation":"relative_percent","value":{"file":"signal.csv","record":2,"column":"response","where":{"group":"observed"},"unit":"mV","unit_column":"unit"},"reference":{"file":"signal.csv","record":1,"column":"response","where":{"group":"reference"},"unit":"mV","unit_column":"unit"},"places":1,"label_template":"Signal change: {value}%"}
```
用 target.id 或 target.page + target.shape_id 锁定真正承载这句话的对象。脚本从源值按十进制重算、按指定小数位四舍五入，然后核对该对象的实际文字。operation 可选 difference（目标减参照）、ratio、relative_percent、relative_decrease_percent（以参照为分母的降幅）或 percentage_points（两率均以百分数输入）。依照来源指定分母、单位、成对条件与舍入规则；转换单位时另存换算依据。目标文字和操作数不匹配、参照为零或单位不一致时，review_ids 会给出需复核的论断。该核查不替代统计显著性和因果解释。

显式缺测与原表未出现的组合分别用斜线、点纹表示；missing_labels 可按 reported missing / absent combination 自定义图例。

含箭头 marker、pattern、mask 或 filter 时，svg_proof.py 选择 Inkscape 或 Playwright/Chromium 导出，避免基础转换器丢箭头或把网纹涂黑。浏览器导出时需将来源图片嵌入 SVG；输出记录实际渲染引擎。

### 从独立观测生成可复算的箱线图
工单要求分布而非均值时用 python /skills/weekly-skill/replicates.py spec.json OUT，示意 spec 为 {"csv":"observations.csv","group":"condition","unit_id":"sample","value":"signal","ylabel":"Signal (mV)","display":"box","where":{"phase":"test"}}。箱体 Q1–Q3、中位数线、按 1.5 IQR 规则确定的上下须和每个原始点分别可编辑。须端通常是界限以内的最远观测，不能直接把 Q1−1.5 IQR / Q3+1.5 IQR 当作画出的须端。在相应栅栏内若没有观测值达到该侧箱边，Matplotlib 将须端收回到 Q1 或 Q3，此数可能由插值产生。此时相应组标签以 Q1* / Q3* 标明插值箱边，图下注释解释星号，whisker_endpoints 标 basis=interpolated_box_edge、source_records=[]，并给出用于复算四分位的原表观测、排序位置和权重。若须端等于原始值则标 observed，列出全部同值记录。不要以距离最近的观测冒充须端。示例 [1,1,1,100] 的上须与 Q3 均为 25.75，原表没有 25.75；同时展示原始点与 n。须外点用不同记号并保留记录号，不能自动删为“错误观测”。series-map.json 记录分组、筛选、四分位数、实际须端、独立单位和原表记录号（表头=1）。配对设计另行表现个体内变化，不把本工具推为配对统计分析。箱图定义来自 [Matplotlib 官方 boxplot 文档](https://matplotlib.org/stable/api/_as_gen/matplotlib.pyplot.boxplot.html)。

修订已有数据 SVG 的一个观测及其不对称误差区间时，按 [区间原位校订](INTERVAL-EDIT.md) 准备修订前后原始数据记录、坐标标定和图元 ID，一次同步测点、上下须、端帽与显示数值。
