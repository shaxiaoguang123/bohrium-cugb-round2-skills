## 让结果、反例和局限一起进入结论页

先读完整论文、补充材料和工单。把研究问题写成听众能回答的问句。挑选回答它所必需的比较，并主动寻找让结论变窄的证据。按受众决定要先解释的变量和对照。方法页说明读图所必需的设计，结果页说明方向、单位、分母和条件，结尾同时交代反例与外推边界。区分前人工作、本文观察、作者解释与示意。把次要细节移到备注，避免靠缩字号塞进主页面。

对于新建整册、使用真实模板布局的工单，先运行：
```sh
S=/skills/weekly-skill
python "$S/slides.py" template.pptx > layouts.json
python "$S/paper_assets.py" paper.pdf author.json assets
python "$S/slides.py" template.pptx assets/deck-plan.json presentation.pptx
python "$S/deck_proof.py" presentation.pptx proof
```

以下两页仅示意最小接口。按实际规定页数展开问题、必要方法、各条件证据、讨论与结论，选模板真实 slot。首例把研究条件和结论放进双页短报。每个 evidence 仍可使用下文的裁图、panel_anchor 和 contrast。不要把图或图注盖到证据槽。

```json
{"total":2,
 "talk":{"audience":"Optics group","seconds":90,"reserve_seconds":15,"min_pt":16,"caption_min_pt":11,
         "required_roles":["result","close"],"required_closing_kinds":["observation","limit"]},
 "slides":[
  {"role":"result","layout":1,"claim":"Drift fell in the cool room","slots":{"0":"Drift fell in the cool room"},
   "notes":"Start by naming the reference reading.",
   "evidence":[{"page":3,"quote":"In the cool room, drift fell from 8 nm to 5 nm.",
    "fact":{"id":"cool","kind":"observation","line":"In the cool room, drift fell from 8 nm to 5 nm.",
            "keep":["cool room"],"ordered_terms":["cool room","8 nm","5 nm"],"carry":true}}],
   "speak":{"slot":1,"show":["cool"],"seconds":40,"title_keep":["cool room"],
            "cue":"Read before and after in that order.","transition":"How broadly does this apply?",
            "question":"Which value is the reference?","answer_from":"cool"}},
  {"role":"close","layout":1,"claim":"Only one instrument was tested",
   "slots":{"0":"Only one instrument was tested"},"notes":"Separate the observation from generalisation.",
   "evidence":[{"page":5,"quote":"Only one instrument was tested.",
    "fact":{"id":"scope","kind":"limit","line":"Only one instrument was tested.",
            "keep":["one instrument"],"carry":true}}],
   "speak":{"slot":1,"show":["cool","scope"],"seconds":35,
            "cue":"Return to the opening comparison.","transition":"Invite questions about other settings.",
            "question":"How many instruments were studied?","answer_from":"scope"}}
 ]}
```

- talk 只用于版式新建整册。模板有样例页且确认允许移除时，在 talk.remove_examples 逐项写出全部旧标题。若设计依赖本页对象或必须保留固定页，请原位处理，勿删除这些页。运行环境需 Python 3.10+、python-pptx、PyMuPDF、Pillow、LibreOffice 的 soffice。
- 每个 fact 绑定物理页和原句。line 是经核准的简短表述。keep 保护必须逐字保留的关键条件、否定或限定。ordered_terms 可锁住比较顺序，适合防止两个都真实存在的数字被调换。题目需要翻译、换算或按公式得出新值时，保留必要原文锚点，另行核实推导。程序检查位置与词项，不能独立判断概括是否成立。
- speak.slot 是预留给证据的空正文占位符。show 按次序调用已经引入的事实，自动附论文物理页码。carry 为真的事实都必须进入结尾。两种条件结果相反时，两条均设为 carry。required_closing_kinds 要覆盖本篇实际需要的证据类型和边界。备注中的答疑原句由 answer_from 取得，过渡后附下一页真实标题。时间只计算计划分配，实际语速和停顿需要排练。
- 查看 presentation.talk.json 中的页级主张、来源、时间、母版、图注、槽内实测字号和哈希。用 presentation.speaker.txt 排练，注意其中答疑材料只在被问及时使用。检查每张 PDF 页的图形、遮挡、字体和条件，再把核对后的实际结果写进工单字段。若槽位太窄，调整版式或压缩措辞，保留关键反例与限制后重新运行。两步之间须保留原论文不变。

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

### 将一个定量结果写进整套演讲稿

同页两张图、两组条件或正文／补充材料容易混淆。先读论文的结果段和限制，确定一句具体问题：在哪个条件，用什么量纲，比哪两组？用 paper_assets.py → slides.py 的既有命令生成原生幻灯片。一般背景及定性讨论沿用 page/quote；有明确图号的结果图在 evidence 加 panel_anchor，比较页再加 contrast。优先使用图注或图内精确印出的数字。只有柱高、扫描图片或缺少同条件的原始数值时，保留原图并准确口述方向；在备注说明不能读出的数值。

以下是**一项 evidence 记录**。坐标由实际页读取，单位是 PDF 点，原点为显示页左上。page 是包含封面的物理页序（从 1 开始）。用实际 PDF 的 page.get_text("words") 检查字框，旋转页乘 page.rotation_matrix 映射至显示页。先选紧贴图的标题行，再检查标尺、图例和误差线未裁掉。box 需完整含图标题，可含图注数据行；source_box 需完整圈定目标条件行。以纸面词序和原文单位填写 prefix、record_start 和 scope。

```json
{
  "page": 3, "quote": "Cold sensor response.",
  "crop": [35,70,535,200],
  "place": {"x": 0.8, "y": 1.7, "width": 8.35, "height": 3.4, "caption_height": 0.55, "caption_pt": 17},
  "panel_anchor": {"figure":"Fig. 1", "caption":"Fig. 1. Cold sensor response.", "box":[32,206,585,245], "side":"below", "max_gap_pt":25},
  "contrast": {
    "source_box":[35,225,585,244], "condition":"cold", "record_start":"cold:",
    "test":{"name":"Test","prefix":"Test ="},
    "reference":{"name":"Reference","prefix":"Reference ="},
    "unit":"mV", "scope":"n = 6 paired readings; one instrument"
  }
}
```

上例的原文数据行是 `cold: Test = 5.0 mV; Reference = 8.0 mV; n = 6 paired readings; one instrument.`。计算采用 Test 减 Reference。幻灯片结论为 −3.0 mV；图注展示 Fig. 1 与两组原读数；备注保留样本范围和物理页号。数值来自行内唯一的带单位读数。若同一文字区域含相邻条件，可用 record_end 指定下一行的唯一标记。子图可在 panel_anchor 内加 `"subpanel":{"label":"(b)","box":[...]}`，框定裁图区内原本印刷的标记。相邻图引用同号子图时需同时核实总图号与分面标签。

若要中文讲稿或领域术语，可在 contrast.wording 中设置 title、caption、notes 三个独立格式字符串。例如标题 `{condition}条件下，{test}减去{reference}为 {delta} {unit}`；图注 `{figure}｜{condition}：{test} {test_value} {unit}，{reference} {reference_value} {unit}`；备注 `{condition}下差值为 {delta} {unit}。研究范围：{scope}。原图见{figure}，论文物理第{source_page}页。`。范围说明应保留原文措辞；涉及置信区间、汇总统计或因果关系时，须另行解释作者的计算与实验设计。结果页需要原生标题占位符。其余正文按工单组织，删去与当前条件冲突的旧段落。

paper-map.json 可复核图号、裁图坐标、原文行、两组标签/值、运算方向和图片哈希。slides.py 在保存后重新读取实际页码、形状 ID、原生标题、可编辑图注、备注及图片字节，将逐项对应写入与输出同名的 .bound.json。交付时实际导出 PDF，核对标题、数值符号和单位可见，口述中保留样本、仪器与推断限制。
