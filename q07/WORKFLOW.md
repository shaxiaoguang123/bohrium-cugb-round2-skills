## 工单跨 run 和表格单元格编辑
python /skills/weekly-skill/patch_deck.py starting.pptx edits.json revised.pptx。每项例如 {"page":2,"shape_id":5,"paragraph":0,"old":"12 mg","new":"10 mg","reason":"按来源表第3行修正"}；表格加 cell=[行,列]，从 0 起。不同 run 拼出的旧值可以一次改，重名用 start（段内 Unicode 偏移）。替换字串继承首个被改字符所在 run 的格式，其余文字保留原格式；若涉及跨样式的上下标，按样式拆成多个改动。过期旧值、链接或域不可安全修改时停止。回读未改页 XML，保存逐项 before/after/affected_runs。渲染前仍需审查原生图表、备注和含组对象的修改，按实际请求决定同步范围。

先盘点 starting-deck 的 slide ID、布局、图表数据、备注、引用、图片和尺寸。按请求建立改动矩阵：页号/shape/旧值/新值/依据/应保持项。数字变动同时核对图、标题、备注和引文。整页重排优先移动现有原生元素；保持实体数据与图例系列对应。含图表工作簿或嵌入对象时核实编辑后可继续打开。将未授权改页的文本、几何、图片哈希和备注前后对比；导出前后 PDF 并逐页检查变化。缺少必需的 starting deck 列部分完成，禁止假装完成原稿编辑。

## 执行与回读
先读 /input/case.json、task.md、material.json、artifacts/slide-workorder.json 和实际论文、starting-deck.pptx、target-template.pptx。逐条记录交付名、编辑/新建/迁移模式、总页数、锁定页、要求保留的图和模板限制。在 /app/work 复制输入。先按页记录角色、论断、最短证据及页段/图号、讲解时间与备注；数字、误差和措辞须和论文一致。
使用本目录 slides.py（Python 3.10+、python-pptx 1.0+）检查真实母版布局与 shape ID：python /skills/weekly-skill/slides.py input.pptx > inventory.json。局部编辑用 starting deck；生成或移植从真实目标模板开始，逐页选其 layout/placeholder，清点样例页是否应保留。示意：单页稿原 text run 为 “Draft” 时，可建 {"edits":[{"page":1,"shape_id":2,"old":"Draft","new":"Results"}],"total":1} 并运行 python /skills/weekly-skill/slides.py input.pptx plan.json /app/output/presentation.pptx。若文本横跨多个 run，按 XML/段落定位逐个修改，保留样式。可用 append 数组指定 layout 序号、slots（占位符 idx 到文本）、notes、pictures（file/x/y/width，单位英寸）。原生表格/图表用 python-pptx 的 add_table/add_chart 或修改原图表数据，图片只用于真实图像；依据需求自定义代码。保留图号、出处、图注，禁止虚构实验图。记录各页实际改动和未能确认处。
运行 soffice -env:UserInstallation=file:///tmp/weekly-slide-profile --headless --convert-to pdf --outdir /app/output /app/output/presentation.pptx，并用 pdftoppm -scale-to 1000 -png 实际导出的PDF /app/work/page。检查每一页的图文边界、字号、裁剪、字体替换和页数；有误回到源文件修复重导。重新打开 PPTX 核验文字、图表、备注、母版继承和未改页。交付原生文件、实际 PDF、按 workorder 要求的页计划/论断来源/时间/变更清单及 /app/output/result.json，保留 case_id 和原 output_contract 全字段，标明真实产物路径及部分完成原因。

最后以实际工作单列出的文件名运行 python /skills/weekly-skill/verify.py /input/case.json /app/output 可编辑文件 导出文件。对于列表形式 output_contract，逐一填写每个根字段，例如 editable_source、export_artifact、content_map、compliance_checks、exceptions。content_map 逐元素/逐页指明 source locator、真实值及变换；compliance_checks 记录实际检查对象、判定与观察，exceptions 指明不可核验项及影响。验证器只检查字段和容器，另须打开预览核对内容与输出约定。

独立复核：运行 python /skills/weekly-skill/example.py。它在临时目录实际构造合成输入、执行上述专项工具、检查正确产物和错误输入；不会使用正式案例或改动输入文档。

源材料有 CSV 时，将实测数据做成原生图表/表格，避免整页截图。python /skills/weekly-skill/native_data.py draft.pptx exhibits.json final.pptx。每项含 page、shape_id、expect_name、csv、可选 where 过滤。空模板占位符 mode=table 时提供 columns=[{"field":"mean","header":"Mean (V)"}]；mode=column/line 提供 category、series=[{"field":"mean","label":"Observed"}]、ylabel。按原图和数据填写单位、样本定义，结果页同时写条件与基线。已有简单图表的 mode=refresh 需要 expected_series（原系列名称及原数值），准确匹配后才替换工作簿。产生真实可编辑图元和逐记录来源映射；回读工作簿、PDF 与备注中出现的对应数值，检查图表在模板槽内的裁切、单位与页脚。

核对原稿/模板的实际改动：python /skills/weekly-skill/deck_diff.py input.pptx final.pptx changes.json --locked 1 3（只填真实锁定页；新建稿不设锁）。输出逐页 shape ID、几何、前后文字/表格、原生图表 XML 与工作簿内容指纹、图片、版式和备注差异。按索引比较；有重排或迁移须另做旧页到新页语义映射。先读差异再撰写实际修改理由，配合 deck_proof.py 的真实渲染轮廓逐项核实。单纯对比 slide XML 无法发现单独保存在工作簿里的变化。


### 单一勘误来源驱动多处原生内容
例：实际原稿以相同数字记录历史标样和本次测量，但只应把“本次测量”在图注、表格和讲者备注中的值一同修正。先检查真实形状、段落/单元格、测量对象和 CSV 的复合键，再把以下结构交给 `python /skills/weekly-skill/patch_deck.py starting-deck.pptx plan.json revised.pptx`：

    {"locked_pages":[1,4],"sources":{"rate":{"csv":"register.csv","match":{"sample":"steady","revision":"R2"},"field":"rate","unit_field":"unit","unit":"µm s−1","targets":["caption","note"]}},
     "edits":[{"id":"caption","binding":"rate","page":2,"shape_id":6,"expect_name":"Result caption","paragraph":0,"old":"2.40 µm s−1","new":"{value} {unit}","reason":"记录 R2 勘误"},
              {"id":"note","binding":"rate","page":2,"target":"notes","paragraph":0,"old":"2.40 µm s−1","new":"{value} {unit}","reason":"同一测量的讲稿同步"}]}

上例是接口说明，数值、形状 ID 与选择条件均需换成实际文件中的信息。edit 指向表格时附 cell=[行,列]（从 0 起）。若单位只在表头，使用 unit_header=[表头行,列] 并核对实际文字。sources 的 targets 是这条来源的完整目标名单；同一姓名/实体须带阶段、版本或标识等足够条件，模型不在不唯一的记录中猜选。所有受影响位置在内存中编辑，再回读后保存，遇锁定页、过期值、漏目标、单位不符都先停下定位。只改整串内有变化的字符，原有科学上标、链接、斜体应在完整串中对应；全新内容如果跨不同样式无法判断，拆为多个经核实的小编辑。与任务无关的字段、软换行保留，不能跨这些边界强行替换。changes.json 给出源文件哈希、复合键、记录号、字段、单位、旧值、新值及目标位置。无需来源绑定的普通句式编辑仍支持原来的 edits 列表。

图表本身也有误时，先按 [原生图表的键控勘误](CHART-EDITS.md) 修正 CSV 指定的类别/系列与内嵌数据单元格，然后以上一步稿件作为输入同步真实图注与备注。保留两次映射及起始稿，在 /app/work 中制作，全部验收通过才将最终稿写入 /app/output。科学单位与数量级应回看 PDF 和原生 run 的 baseline；不能以普通字符“−1”仍出现就判定上标正确。
