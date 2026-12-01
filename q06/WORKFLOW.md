## 从论文原页取图并组成演示稿
先用 slides.py 读取实际模板布局。制作 author-plan.json：total 为成品页数（含保留模板页），slides 每项含 role、claim、layout、slots、notes、evidence。evidence 示例 {"page":2,"quote":"Fig. 1. Observed response","crop":[35,105,410,355],"place":{"x":1,"y":2,"width":5}}。page 为从 1 开始的物理页，crop 是页面左上为原点的 PDF 点，place 单位英寸。先浏览原页选区，连同图例刻度裁入。运行 python /skills/weekly-skill/paper_assets.py paper.pdf author-plan.json /app/work/assets，再以 slides.py TEMPLATE /app/work/assets/deck-plan.json /app/output/presentation.pptx 制作。需 PyMuPDF；无法抽字或旋转扫描页时按实际页图和 OCR 人工核对、记录不确定处。paper-map.json 记录来源、物理页与边界。锚点文字存在仅证明定位成功，还须逐一复核其支持页面主张的程度。

从原论文分别抽取问题、前人局限、方法、实验条件、最强证据、限制。先锁定关键结果页，再倒推听众需要的背景与方法。每张结果页只讲一个可验证结论；引用具体图号/子图、样本和指标，裁剪图时保留轴、图例和单位。方法页自行绘制可编辑结构，标注示意。每页备注写开场句、如何读图、条件和到下一页的过渡；将总讲解时长与指定分钟数对账，保留答疑空间。提供页号到论文锚点映射，避免将文献综述中的他人成果算作本文结果。

## 执行与回读
先读 /input/case.json、task.md、material.json、artifacts/slide-workorder.json 和实际论文、starting-deck.pptx、target-template.pptx。逐条记录交付名、编辑/新建/迁移模式、总页数、锁定页、要求保留的图和模板限制。在 /app/work 复制输入。先按页记录角色、论断、最短证据及页段/图号、讲解时间与备注；数字、误差和措辞须和论文一致。
使用本目录 slides.py（Python 3.10+、python-pptx 1.0+）检查真实母版布局与 shape ID：python /skills/weekly-skill/slides.py input.pptx > inventory.json。局部编辑用 starting deck；生成或移植从真实目标模板开始，逐页选其 layout/placeholder，清点样例页是否应保留。示意：单页稿原 text run 为 “Draft” 时，可建 {"edits":[{"page":1,"shape_id":2,"old":"Draft","new":"Results"}],"total":1} 并运行 python /skills/weekly-skill/slides.py input.pptx plan.json /app/output/presentation.pptx。若文本横跨多个 run，按 XML/段落定位逐个修改，保留样式。可用 append 数组指定 layout 序号、slots（占位符 idx 到文本）、notes、pictures（file/x/y/width，单位英寸）。原生表格/图表用 python-pptx 的 add_table/add_chart 或修改原图表数据，图片只用于真实图像；依据需求自定义代码。保留图号、出处、图注，禁止虚构实验图。记录各页实际改动和未能确认处。
运行 soffice -env:UserInstallation=file:///tmp/weekly-slide-profile --headless --convert-to pdf --outdir /app/output /app/output/presentation.pptx，并用 pdftoppm -scale-to 1000 -png 实际导出的PDF /app/work/page。检查每一页的图文边界、字号、裁剪、字体替换和页数；有误回到源文件修复重导。重新打开 PPTX 核验文字、图表、备注、母版继承和未改页。交付原生文件、实际 PDF、按 workorder 要求的页计划/论断来源/时间/变更清单及 /app/output/result.json，保留 case_id 和原 output_contract 全字段，标明真实产物路径及部分完成原因。

最后以实际工作单列出的文件名运行 python /skills/weekly-skill/verify.py /input/case.json /app/output 可编辑文件 导出文件。对于列表形式 output_contract，逐一填写每个根字段，例如 editable_source、export_artifact、content_map、compliance_checks、exceptions。content_map 逐元素/逐页指明 source locator、真实值及变换；compliance_checks 记录实际检查对象、判定与观察，exceptions 指明不可核验项及影响。验证器只检查字段和容器，另须打开预览核对内容与输出约定。

独立复核：运行 python /skills/weekly-skill/example.py。它在临时目录实际构造合成输入、执行上述专项工具、检查正确产物和错误输入；不会使用正式案例或改动输入文档。

源材料有 CSV 时，将实测数据做成原生图表/表格，避免整页截图。python /skills/weekly-skill/native_data.py draft.pptx exhibits.json final.pptx。每项含 page、shape_id、expect_name、csv、可选 where 过滤。空模板占位符 mode=table 时提供 columns=[{"field":"mean","header":"Mean (V)"}]；mode=column/line 提供 category、series=[{"field":"mean","label":"Observed"}]、ylabel。按原图和数据填写单位、样本定义，结果页同时写条件与基线。已有简单图表的 mode=refresh 需要 expected_series（原系列名称及原数值），准确匹配后才替换工作簿。产生真实可编辑图元和逐记录来源映射；回读工作簿、PDF 与备注中出现的对应数值，检查图表在模板槽内的裁切、单位与页脚。

核对原稿/模板的实际改动：python /skills/weekly-skill/deck_diff.py input.pptx final.pptx changes.json --locked 1 3（只填真实锁定页；新建稿不设锁）。输出逐页 shape ID、几何、前后文字/表格、原生图表 XML 与工作簿内容指纹、图片、版式和备注差异。按索引比较；有重排或迁移须另做旧页到新页语义映射。先读差异再撰写实际修改理由，配合 deck_proof.py 的真实渲染轮廓逐项核实。单纯对比 slide XML 无法发现单独保存在工作簿里的变化。

旋转 PDF 按**显示出来的那一页**取 crop 坐标（PDF 点，左上原点），核对 paper-map 中 page_rotation、quote_boxes_displayed 与裁出的像素。保留模板示例页时证据表从第一张新增页的真实页码起算。place 可给 height 作为图与图注的总高度，caption 为页内可编辑文字，包含原图号、比较条件及引用；图像按比例适配槽位并检查越界。勿将引用只放在讲者备注中。

### 从源材料反查成品
使用 python /skills/weekly-skill/evidence.py /input claims.json EDITABLE checked.json。每条含 id、source={file,quote,定位} 与 target。来源 JSON 用 pointer（如 /results/0/value），CSV 用 record（表头后第一条为 1）和 column，PDF 用实际物理 page。SVG 的 target 给实际元素 id，PPTX 给从 1 起的 page 和可选 shape_id；可加 text 核对实际可见短语。数字片段匹配要求完整数值，不能把 4 从 40、−4、4.09 或 1e4 中截出当成证据。不同合法单位与舍入须在映射另写原值、变换与显示值。核对 review_ids 后，再判断证据能否支持主张；不要用逐字匹配代替科学判断。

### 同页多图的证据、防串图与成稿回读
一页有多张图/子图时，仅在该页找到引文不足以定位图。为裁图的 evidence 项加 caption_anchor={"box":[x0,y0,x1,y1],"text":"该图或子图实际图号及标题","max_gap_pt":36}。box 与 crop 均取页面显示坐标，应紧贴相应单图或子图的图注。脚本只在此框内查文字，避免 Fig. 1 误配 Fig. 10；默认按上下图注检查，横向重叠至少为较窄一方的一半且竖向间隔不超过指定值。明确的左右侧注或旋转后横排的图注设 axis="horizontal"，按相应轴交换检查。跨栏长图注还须人工定位子图标记，不能单靠放宽阈值。paper-map.json 保存定位、像素文件 SHA 和 evidence_id；slides.py 落盘后回读真实 shape_id、图像二进制及可编辑图注，将 *.picture-map.json 中的同一 evidence_id 与原页记录合并进最终 content_map。几何与引文匹配后仍须核实所选图面是否支持页面结论。

### 独立重算显示在成品上的比较数值
在 evidence.py 的一条 claim 中可另加 calculation。例：observed 行 15 mV，reference 行 12 mV，相对变化为 (15−12)/12=25%，不是以 15 为分母的 20%。每个操作数都必须定位到真实的标量，并指明原单位。对长表以 where 核验行的条件；若原表有单位列，加 unit_column。JSON 可用 pointer 与 unit_pointer。示意：
```json
{"operation":"relative_percent","value":{"file":"signal.csv","record":2,"column":"response","where":{"group":"observed"},"unit":"mV","unit_column":"unit"},"reference":{"file":"signal.csv","record":1,"column":"response","where":{"group":"reference"},"unit":"mV","unit_column":"unit"},"places":1,"label_template":"Signal change: {value}%"}
```
用 target.id 或 target.page + target.shape_id 锁定真正承载这句话的对象。脚本从源值按十进制重算、按指定小数位四舍五入，然后核对该对象的实际文字。operation 可选 difference（目标减参照）、ratio、relative_percent、relative_decrease_percent（以参照为分母的降幅）或 percentage_points（两率均以百分数输入）。依照来源指定分母、单位、成对条件与舍入规则；转换单位时另存换算依据。目标文字和操作数不匹配、参照为零或单位不一致时，review_ids 会给出需复核的论断。该核查不替代统计显著性和因果解释。

### 直接把论文 PDF 表格变成可编辑结果页
用工作单限定的比较对象、度量单位和结论强度写 claim；结果页可设 title_from_claim=true，将这一句真正写入模板标题。一个短句承担一个信息点，图或表承载证据。来源方法参考 Michael Alley 的 assertion–evidence 教学：https://www.assertion-evidence.com/

如果表格有真实 PDF 文字层且行列边界可辨，在相应 evidence 项提供 page、quote、table_grid={"rows":[y0,y1,y2,...],"columns":[x0,x1,x2,...],"slot":1}。边界为 PyMuPDF 未旋转 PDF 点坐标，涵盖表头和需要的完整观测行；这里不同于裁图所用的显示坐标。按原始词的包围框逐格还原，保留精度、单位、负号、CI 和脚注记号；原表确有空格时用 blank_cells=[[行,列]]（从 0 起），不把未报告当零。先运行 paper_assets.py，再用 slides.py，源表逐格位置在 paper-map.json，保存后的页/原生表形状与内容在 *.table-map.json 通过 evidence_id 对齐。看最终 PDF 的数值、列宽和引用。复杂跨栏表头或扫描件先按原图/人工校对处理，勿用不可靠网格拆分源词。原始 word 坐标定义见 PyMuPDF 官方文档：https://pymupdf.readthedocs.io/en/latest/app1.html#words

表格提取按未旋转 PDF 坐标聚合同一视觉行，再逐行从左至右读词。手工或绘图软件生成的 PDF 可能先写单位再写数字；以实际版面核对组合值。右向左、竖排或多层公式等异向数据需另行人工核对。
