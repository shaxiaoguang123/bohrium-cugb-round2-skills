## 从源稿真实迁入目标母版
### 少量样例排成整册

模板只有一张结果样例，而汇报有多页结果时，先用 slides.py 读取模板与源稿。确认哪些示例可移除、哪些本地对象要原样保留。保存 plan.json，再运行
```sh
S=/skills/weekly-skill
python "$S/transfer.py" source.pptx template.pptx plan.json final.pptx
python "$S/deck_proof.py" final.pptx preview
```
两页共用同一示例的参数如下。用真实页号、标题、形状 ID、槽位及页数替换。这里模板只有一张，源稿每页只有两个对象。
```json
{"total":2,"assemble_from":["Results sample"],"pages":[
 {"source_page":1,"layout":1,"prototype":{"page":1,"expected_title":"Results sample"},
  "map":[{"shape":2,"slot":0,"expected_text":"Results sample"},{"shape":3,"slot":1,"expected_text":"Replace"}],
  "keep_shapes":[4,5],"page_number":{"id":6,"old":"p. 0","format":"p. {page}"}},
 {"source_page":2,"layout":1,"prototype":{"page":1,"expected_title":"Results sample"},
  "map":[{"shape":2,"slot":0,"expected_text":"Results sample"},{"shape":3,"slot":1,"expected_text":"Replace"}],
  "keep_shapes":[4,5],"page_number":{"id":6,"old":"p. 0","format":"p. {page}"}}
]}
```
- assemble_from 列出模板**全部**原始标题，允许同一 prototype.page 多次出现。输出仅保留 pages 中按顺序组装的页面。每张源页要覆盖，页码和 fit 检查均以输出顺序计算。若必须保留未列出的模板原页，请使用下方原位模式。两种模式不能混用。
- keep_shapes 精确列出未映射且需保留的本页对象，包含背景、标识和其他锁定对象。缺少分类时停止。核查其文字，不能保留无关样例结论。可选 page_number 只改单一文字 run 中的静态页码，需核对旧值。动态页码留在模板中并检查导出。模板样例备注不带入，源稿备注按正文纯文本迁移，图片或特殊备注需另行核对。
- 复制支持原版式、普通对象、内嵌标识图片和外部超链接。模板内置图表、内部跳页、动画、章节等需要专门处理。可先在工作副本中将占位图表替换为同位置文本容器，再映射源稿原生图表。核对每张结果页的数据表、轴界限、图号及讲解顺序，重排时同步修订受影响的交叉引用。用 final.mapping.json 对照实际输出页、样例页和保留对象，逐页记录例外。

### 原位替换或空布局新增
先对两个 PPTX 运行 slides.py 盘点。python /skills/weekly-skill/transfer.py starting.pptx target-template.pptx mapping.json adapted.pptx。mapping 示例 {"total":1,"remove_examples":["Example"],"pages":[{"source_page":1,"layout":1,"map":[{"shape":2,"slot":0},{"shape":3,"slot":1}],"omit":{}}]}。样例页要删除时提供目标模板全部样例页的准确标题；否则保留。源页每个 shape 必须有去向，故意省略需按 ID 给理由。文字按段落层级继承目标槽位，表格保留合并格，具备独立内嵌工作簿的图表保留原生 chart XML（轴刻度、误差线、系列与图例）及整份工作簿，并重绑目标包关系，图像等比适配，讲者备注迁移。图表额外格式、富文本上下标、分组、OLE 和复杂源稿须专项核对；尤其检查数据标签、对数轴及跨页编号。用实际 PDF 核对审计中每个槽位，补回原材料有依据的语义格式。

分别读取源稿与目标模板，记录尺寸比例、字体主题、布局名、占位符 idx、页脚和品牌锁定区。建立源页角色到目标 layout 的映射，封面/章节/比较/结论分别选择。用目标模板作母体，把文本、图表数据、图片与讲者备注写入目标占位符；主题色与字体尽量继承。宽高比变化时等比缩放图片，重排原生图表，避免全页拉伸或截图贴页。复制表格/图表时验证数据仍可编辑，引用的 media、chart、notes、layout 关系有效。对每页列模板偏差、原因和受影响 shape，逐张核验页脚、标题对齐、裁切与字体替换。

## 执行与回读
先读 /input/case.json、task.md、material.json、artifacts/slide-workorder.json 和实际论文、starting-deck.pptx、target-template.pptx。逐条记录交付名、编辑/新建/迁移模式、总页数、锁定页、要求保留的图和模板限制。在 /app/work 复制输入。先按页记录角色、论断、最短证据及页段/图号、讲解时间与备注；数字、误差和措辞须和论文一致。
使用本目录 slides.py（Python 3.10+、python-pptx 1.0+）检查真实母版布局与 shape ID：python /skills/weekly-skill/slides.py input.pptx > inventory.json。局部编辑用 starting deck；生成或移植从真实目标模板开始，逐页选其 layout/placeholder，清点样例页是否应保留。示意：单页稿原 text run 为 “Draft” 时，可建 {"edits":[{"page":1,"shape_id":2,"old":"Draft","new":"Results"}],"total":1} 并运行 python /skills/weekly-skill/slides.py input.pptx plan.json /app/output/presentation.pptx。若文本横跨多个 run，按 XML/段落定位逐个修改，保留样式。可用 append 数组指定 layout 序号、slots（占位符 idx 到文本）、notes、pictures（file/x/y/width，单位英寸）。原生表格/图表用 python-pptx 的 add_table/add_chart 或修改原图表数据，图片只用于真实图像；依据需求自定义代码。保留图号、出处、图注，禁止虚构实验图。记录各页实际改动和未能确认处。
运行 soffice -env:UserInstallation=file:///tmp/weekly-slide-profile --headless --convert-to pdf --outdir /app/output /app/output/presentation.pptx，并用 pdftoppm -scale-to 1000 -png 实际导出的PDF /app/work/page。检查每一页的图文边界、字号、裁剪、字体替换和页数；有误回到源文件修复重导。重新打开 PPTX 核验文字、图表、备注、母版继承和未改页。交付原生文件、实际 PDF、按 workorder 要求的页计划/论断来源/时间/变更清单及 /app/output/result.json，保留 case_id 和原 output_contract 全字段，标明真实产物路径及部分完成原因。

最后以实际工作单列出的文件名运行 python /skills/weekly-skill/verify.py /input/case.json /app/output 可编辑文件 导出文件。对于列表形式 output_contract，逐一填写每个根字段，例如 editable_source、export_artifact、content_map、compliance_checks、exceptions。content_map 逐元素/逐页指明 source locator、真实值及变换；compliance_checks 记录实际检查对象、判定与观察，exceptions 指明不可核验项及影响。验证器只检查字段和容器，另须打开预览核对内容与输出约定。

独立复核：运行 python /skills/weekly-skill/example.py。它在临时目录实际构造合成输入、执行上述专项工具、检查正确产物和错误输入；不会使用正式案例或改动输入文档。

使用 python /skills/weekly-skill/template_audit.py target-template.pptx adapted.pptx expected-layouts.json lineage.json。按成品页序提供 [{"layout":"真实模板布局名","required_placeholders":[0]}]。工具沿每页真实 layout→master→theme 关系，比较原模板相应 XML 和实际占位符。故意替换成图表的槽不要列为必须仍存在的 placeholder，改用 mapping.json 的原生图表 ID 验证。名称相同但母版不同的页面会被标记，若模板内有组织方允许的例外须注明来源并渲染核实。

核对原稿/模板的实际改动：python /skills/weekly-skill/deck_diff.py input.pptx final.pptx changes.json --locked 1 3（只填真实锁定页；新建稿不设锁）。输出逐页 shape ID、几何、前后文字/表格、原生图表 XML 与工作簿内容指纹、图片、版式和备注差异。按索引比较；有重排或迁移须另做旧页到新页语义映射。先读差异再撰写实际修改理由，配合 deck_proof.py 的真实渲染轮廓逐项核实。单纯对比 slide XML 无法发现单独保存在工作簿里的变化。

迁移正文/表格时继承目标字号与字体，同时保留 run 级上下标、斜体、粗体、删除线、显式软换行与普通外部超链接，并据目标包重新绑定关系。原生图像按已有显示比例和四边 crop 迁移，避免把被裁掉的论文图注重新露出或误裁刻度。源稿的内部跳页链接、动态域和旋转图片应按页映射单独处理，不能悄悄降级为普通文本。回读成品，逐项检查负指数、化学计量下标和所有特殊单位。

### 从源材料反查成品
使用 python /skills/weekly-skill/evidence.py /input claims.json EDITABLE checked.json。每条含 id、source={file,quote,定位} 与 target。来源 JSON 用 pointer（如 /results/0/value），CSV 用 record（表头后第一条为 1）和 column，PDF 用实际物理 page。SVG 的 target 给实际元素 id，PPTX 给从 1 起的 page 和可选 shape_id；可加 text 核对实际可见短语。数字片段匹配要求完整数值，不能把 4 从 40、−4、4.09 或 1e4 中截出当成证据。不同合法单位与舍入须在映射另写原值、变换与显示值。核对 review_ids 后，再判断证据能否支持主张；不要用逐字匹配代替科学判断。


### 双母版、整册原型页及长文本处理
先用 `python /skills/weekly-skill/slides.py target-template.pptx` 列出 masters、各自的布局/槽位及所有样例页和 shape id。索引均从 0 起，页号从 1 起。按实际输入构建 `transfer.py` 的映射，例如：

    {"total":4,"full_source_coverage":true,"pages":[
      {"source_page":4,"master":1,"layout":0,"expected_layout":"Lab evidence",
       "prototype":{"page":4,"expected_title":"Prototype 4"},
       "map":[{"shape":2,"slot":0,"expected_text":"Prototype 4"},
              {"shape":3,"slot":1,"expected_text":"Replace content",
               "fit":{"min_pt":18,"keep":["0.83 µm","pilot only"],
                      "alternatives":[{"text":"Within-session variation: 0.83 µm; pilot only.",
                                       "source":"原材料中具体章节或图号",
                                       "reason":"保留实测指标与范围，操作细节移入备注。"}]}}]}]}

上例仅展示一行，整册需按实际材料填写全部源页与必需对象。prototype.page 是真实模板中的现有页号，映射后保持该页的本页对象、位置、前后遮挡顺序与原母版；原位替换的文本容器支持 slot 或 target_shape+expected_name，二者选一。expected_text 用于防止覆盖已改变的模板内容。确认模板自带的固定页应保留；未使用原型页也计入 total，资料不足须申明。不能同时使用 remove_examples 与 prototype。新建页同样支持 master 与 expected_layout。用 template_audit.py 核对每个目标 master、layout、theme，检查“示例页自己的装饰”还要比对原型页对象。

fit 仅适用于文本映射。min_pt 取工单字号下限；对不允许改写的字段提供空 alternatives。每个备选的 source 与 reason 均需由实际材料支持，不能虚构；在 keep 逐项写上单位、比较对象、条件、否定和模态。工具保守要求所有原文数值标记都保留，不能通过删数字通过布局检查。源文含上下标、字段或链接时不自动改写。原文可直接容纳时按原文渲染；否则在模板槽位原位置试用备选，字号与母版继承保持。检查完成时直接获得经实际渲染的同名 PDF、.mapping.json 和 .fit.json，可打开各页 PNG 继续检查。尺寸以实际 PDF 页与 PPTX 页大小换算，检查仅证明可抽取字形在目标区域且字号满足下限，遮挡、语义正确性、旋转文字和异常字体仍须看真实页图。缺少正确字体、LibreOffice 或 PyMuPDF 时如实标明。

实现依据：python-pptx [Presentation.slide_layouts 与 slide_masters](https://python-pptx.readthedocs.io/en/latest/api/presentation.html#pptx.presentation.Presentation.slide_layouts)；PyMuPDF [按字符定位与字号读取](https://pymupdf.readthedocs.io/en/latest/app1.html#rawdict-or-rawjson)。
