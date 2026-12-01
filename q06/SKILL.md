---
name: paper-to-academic-slides
description: 根据实际论文、目标听众与时长生成带证据及备注的可编辑学术 PPT。
---
# 论文转学术汇报

用论文自己要解决的问题组织主线，从关键结果倒推读者需知道的假设和方法。每张结果页只有一个有条件的结论、一份能读出的证据以及对应的原文图表/页段；区分前人结果、本文实测和作者讨论。

1. 读取 /input/case.json、task.md、材料和实际 workorder，用 `python /skills/weekly-skill/case_brief.py /input /app/work/brief.json` 清点工作单。定位论文证据时可追加 `--find "Fig. 2"`（替换成工单实际图号、数值或措辞）。pdf_sources 给出物理页码、匹配词框的显示坐标和同段上下文。打开对应原页核对图注、单位和比较条件；扫描页需渲染或 OCR。核对目标、生成/编辑模式、需保留的原件、文件名和 output_contract。实际文件优先于标签。工作副本放 /app/work。
2. 论文结果仅存在于有文字层的表格时，paper_assets.py 可按原页网格直接取单元格，输出可编辑 PPT 表格、逐格证据与原生 shape ID，并将真实结论用作标题；图像按显示页坐标裁原论文（含旋转页），slides.py 将结果放进指定版式。同页多幅图时以 caption_anchor 核对图号、选区与邻近图注，回读成品 picture-map 中的实际页、形状和图像哈希；可为裁图提供高度和原生可编辑图注；模板保留页计入页号。源数据适合重画时用 native_data.py 建原生图表或表格。逐页核对证据、讲稿、时间、总页数和图注。
3. 按工单提供的 starting-deck 或 target-template 制作原生可编辑 presentation.pptx。用 deck_proof.py 真实导出 PDF 与逐页 PNG；编辑时配合 --before 和 --locked。对照原稿/模板审查每张页的字体、图像裁切、轴、页脚、越界、备注与锁定页。
4. 对每个主要结论页记录 source_file、具体页段/记录/字段、条件、科学判断、最终对象或页号。对差值、倍数、相对变化或百分点，用 evidence.py 的 calculation 从两个原始记录独立复算成品标注（示例见 WORKFLOW.md）；对引用核对定位；仍须对照原材料判断科学结论是否成立。记录逐项变更、例外和未完成项。
5. 将可编辑源文件、真实导出和案例要求的材料放在 /app/output。按原 case_id 和 output_contract 的原字段/类型撰写 result-draft.json，content_map 写实际对应关系，compliance_checks 写检查方法和观察结果，exceptions 写边界。运行 `python /skills/weekly-skill/verify.py /input/case.json /app/output --draft /app/work/result-draft.json`。全部技术检查通过后原子写入 result.json；未完成时保留诚实的部分交付。不要用计划、占位图或分数自评代替文件。

脚本参数、依赖、真实运行步骤和最小示例见 WORKFLOW.md。按当前任务只选择需要的工具；python /skills/weekly-skill/example.py 在临时目录执行合成正反例，供安装者独立复核。
