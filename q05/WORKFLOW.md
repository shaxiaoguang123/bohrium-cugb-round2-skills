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

### 图形摘要中的数值与主结论同步
当结果比较一张真实汇总表的两组时，result.series 可额外指定 contrast={"reference":"R","target":"T","unit":"mV","relative":true,"decimals":1}，在 result.text 写入 {contrast}。程序按组名取值，自动将目标减参照的差值和可选相对变化写入可编辑正文，并保存原始小数、两个来源记录号、显示值与单位；调换行顺序仍可复算。只有正的参照值且科学上适合比值时使用 relative。百分数之差的单位填“个百分点”，与相对百分比区分。若原表提供端点，在 series.interval 写 {"lower":"CI_low","upper":"CI_high","kind":"95% CI"}，按实际上下限画误差线。两组各自的 CI 不等同于组间差值的 CI，不据此声称显著。

### 独立重算显示在成品上的比较数值
在 evidence.py 的一条 claim 中可另加 calculation。例：observed 行 15 mV，reference 行 12 mV，相对变化为 (15−12)/12=25%，不是以 15 为分母的 20%。每个操作数都必须定位到真实的标量，并指明原单位。对长表以 where 核验行的条件；若原表有单位列，加 unit_column。JSON 可用 pointer 与 unit_pointer。示意：
```json
{"operation":"relative_percent","value":{"file":"signal.csv","record":2,"column":"response","where":{"group":"observed"},"unit":"mV","unit_column":"unit"},"reference":{"file":"signal.csv","record":1,"column":"response","where":{"group":"reference"},"unit":"mV","unit_column":"unit"},"places":1,"label_template":"Signal change: {value}%"}
```
用 target.id 或 target.page + target.shape_id 锁定真正承载这句话的对象。脚本从源值按十进制重算、按指定小数位四舍五入，然后核对该对象的实际文字。operation 可选 difference（目标减参照）、ratio、relative_percent、relative_decrease_percent（以参照为分母的降幅）或 percentage_points（两率均以百分数输入）。依照来源指定分母、单位、成对条件与舍入规则；转换单位时另存换算依据。目标文字和操作数不匹配、参照为零或单位不一致时，review_ids 会给出需复核的论断。该核查不替代统计显著性和因果解释。

含箭头 marker、pattern、mask 或 filter 时，svg_proof.py 选择 Inkscape 或 Playwright/Chromium 导出，避免基础转换器丢箭头或把网纹涂黑。浏览器导出时需将来源图片嵌入 SVG；输出记录实际渲染引擎。

### 让关键实测结果在缩略图中仍可阅读
当读者需要一眼看出一幅主结果图时，layout="result-focus" 将左列留给问题和方法，右侧跨行放大结果，底部完整呈现有条件结论。thumbnail_px=[最大宽,最大高] 另导出该显示窗口下的实际缩小 PNG；正文与期刊具体工单优先，不把某一出版商的尺寸当作统一标准。打开缩略图核对读图起点、主结果、单位和终点。此布局依据 Elsevier 作者指南对单一阅读方向和缩图可读性的建议。
https://www.elsevier.com/researcher/author/tools-and-resources/graphical-abstract

若源显微/测量图像有真实原始横向校准，且需要重绘比例尺，在 source_panel 中填 scale_bar={"length":10,"calibration":{"length":20,"pixel_distance":100,"unit":"µm","source":"原始标定记录位置"},"position":"lower-right","color":"white"}。程序依据原生图像像素坐标计算尺长，再叠到裁剪后的图上，线与文字为独立可编辑的 SVG 元素。只在原图与标定具有同一成像像素比例时使用；已带正确比例尺时保留，不重复叠加；未知标定不能靠 DPI、PDF 像素或缩放倍率猜造。检查图内颜色对比以及尺位置是否遮挡关键对象。
聚焦布局设置 thumbnail_px 后，按实际发刊尺寸和等比缩略图计算字号：正文至少 thumbnail_body_px（默认 10px），比例尺至少 thumbnail_scale_px（默认 9px）。body_pt 为该模式下的印刷字号下限；必须严格固定字体时勿启用自动缩图适配。图像面板会依据实际折行后的正文下沿调整位置和可用高度。短语太长可提供逐面板 short_text，在 panel-map 同时保留全文及真实显示内容；须忠实保留条件、单位与结论范围。未启用该焦点模式或未要求缩图时沿用原字号。


### 用同一测量单位的真实轨迹表达配对结果

先判定估计对象：组间描述性均值差与相同单位的平均配对变化在缺失随访时可方向相反。输入同时存在独立汇总表与配对原始表时，以工单要求的分析单位选择，不凭摘要列推断配对。只有来源明确了配对键/参考与目标条件才使用本模式，不可根据行序或相近数值配对。

在 result.series 内保留 ylabel、contrast={reference,target,unit,decimals}，令结果 text（和实际使用的 short_text）含 {contrast}。增加 paired，例如 {"csv":"observations.csv","id":"unit_id","condition":"phase","value":"reading","unit_column":"unit","where":{"Temperature":"25 C"},"incomplete":"complete_cases"}。无单位列时提供有来源依据的 unit_source。可配置 missing_tokens。目标图表由 paired.csv 的原始观测生成；如果同时提供 series.csv 静态组均数，它不能替代配对数据。默认遇缺失即报错，仅在来源和任务允许完整配对分析时显式选择 complete_cases。重复“单位×条件”、混用量纲、无匹配对、或要求把组间 CI/独立组相对差移用到配对设计时停止。配对分析涉及复杂加权、多时间点或推断区间时按来源专门分析。

每条 SVG 线连接同一单位的实测值，主张是 mean(targetᵢ−referenceᵢ)，不是不同分母的组均数之差。右侧同时显示完整配对数/所选两个阶段出现的独立单位总数、过滤条件和缺少哪一端；完整样本的选择可能带来偏差，不得直接外推总体。panel-map.json 保留原始记录号（表头 1）、每对原值/差值、显式缺测与缺行、过滤掉的记录、源 CSV 哈希和显示值。缺席两个条件且未出现在所选原表中的计划单位不算入这个分母，应另据入组记录报告。最后打开真实 thumbnail.png 复核结论、n/N、条件和单位是否可读；图表边界/文字范围异常时据 print-check.json 修复。

### 在 PDF 原论文中定位真实面板
裁图框用旋转后显示页的左上角为原点，物理页码从 1 起。已知原面板时，可用 source_panel.figure（例如 "Fig. 1"）核对最近原生图注；更明确的 panel_anchor 提供 figure、caption、box、side，可加 subpanel={label,box}。图注裁区、分面字母和图像选区须真实对应，同页出现相同图号时提供能排除其他候选的局部位置。仅给 crop 时无法证明是所声称的图号，按坐标裁图报告再人工核对。
