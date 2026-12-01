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

同一结论同时写在标题、数据表和备注时，在同一 edits.json 中列出全部授权目标。备注使用 target="notes" 并指定 paragraph/old/new/reason，无需 shape_id。需要共同成功时每条加同一 sync_group、自有 surface_id 及完整 required_surfaces（例如 ["caption","data-cell","speaker-notes"]）；缺一项、重复项或旧值不符即停止保存。根据原稿决定真实范围，不能全局盲替相同数字。对含图表工作簿的案例另用 native_data.py 刷新并做 deck_diff、真实 PDF 对照。

### 从源材料反查成品
使用 python /skills/weekly-skill/evidence.py /input claims.json EDITABLE checked.json。每条含 id、source={file,quote,定位} 与 target。来源 JSON 用 pointer（如 /results/0/value），CSV 用 record（表头后第一条为 1）和 column，PDF 用实际物理 page。SVG 的 target 给实际元素 id，PPTX 给从 1 起的 page 和可选 shape_id；可加 text 核对实际可见短语。数字片段匹配要求完整数值，不能把 4 从 40、−4、4.09 或 1e4 中截出当成证据。不同合法单位与舍入须在映射另写原值、变换与显示值。核对 review_ids 后，再判断证据能否支持主张；不要用逐字匹配代替科学判断。
