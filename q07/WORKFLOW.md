## 原稿指定页换成论文真实面板

当工单允许引用原图时，把论文面板作为可单独替换的图片放在原有图片框里，图注和讲稿保持原生文字。需要继续编辑图表数据时改用下方原生图表流程。切勿把栅格图片标作可编辑数据图。

1. 先读论文原页、图注、图例和勘误。盘点返回页号、shape_id、旧图哈希、文本、备注及指定 PDF 页的文字块坐标。结合整页预览划定含坐标轴、单位、子图号和必要图例的区域。
2. 以实际对象替换下面的示例。box_pt 为未旋转物理页左上原点的左、上、右、下，单位 pt。inside 列出必须完整落入区域的可检索原文，quote 是同页图注原句，citation 必须同时出现在引句与新图注中。路径相对计划文件，亦可用绝对路径。讲稿无须改变时用 keep_notes_reason 代替 notes。
3. 在新文件名下执行并查看导出件。只更新指定实例，不改其他实例共用的底图。每页核对工单、科研主张、条件、图号和备注，检查改图后的图注是否清楚、讲解是否仍在时间限制内。

```sh
S=/skills/weekly-skill
python "$S/paper_panel.py" --inspect start.pptx paper.pdf 1 > inventory.json
python "$S/paper_panel.py" start.pptx plan.json revised.pptx
python "$S/deck_proof.py" revised.pptx proof --before start.pptx --locked 1 3
```
```json
{"total":3,"locked":[1,3],"panels":[{
  "page":2,"shape_id":3,"old_image_sha256":"从盘点复制实际哈希",
  "source":{"file":"paper.pdf","page":1,"box_pt":[38,250,552,505],"dpi":240,
            "inside":["Repeat readings","Drift (nm)","Third","n = 3 sessions"],
            "quote":"Figure 2B. Drift by session (nm). Single instrument only."},
  "citation":"Figure 2B","alt":"Three repeated sessions on one instrument",
  "caption":{"shape_id":5,"old":"Figure 1. Original target image.","new":"Figure 2B. Drift by session (nm). Single instrument only."},
  "notes":{"old":"Discuss Figure 1.","new":"Discuss Figure 2B. Three sessions on one instrument only."}
}]}
```

输出 revised.pptx、同名 PDF、revised.panels.json。检查页数、未授权对象、未改页渲染、实际图注槽文字及图片区域与论文裁区的差异。相对误差按轻微模糊后的 RGB 差异总量除以原图相对白底墨量，超过 0.22 停止。此阈值用于发现明显遮挡或变形，小标签、局部遮挡和图意仍需目视。记录原稿和来源哈希，保留上版文件以便回退。

依赖 Python 3.10+、python-pptx、PyMuPDF、Pillow、LibreOffice 的 soffice。只处理顶层普通未旋转图片和单一 run 内的唯一旧文案。旋转页、扫描原图、跨页图注、组合图形或复杂效果需要单独处理，标明无法核实的部分。若内容只在其他页的共享图片中同步变化，需恢复原稿，检查是否误改公共媒体文件。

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
