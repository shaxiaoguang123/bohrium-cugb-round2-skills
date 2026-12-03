---
name: graphical-abstract
description: 把论文证据压缩为单页可编辑图形摘要并保留来源映射。
---
# 单页图形摘要

从实际材料挑出一个可证实的结论，再反推问题、方法、关键结果。并排四个标题本身不足以讲清研究：应至少让读者从结果图读出比较对象、变化、单位及适用范围，方法区呈现必要的实体或步骤。

1. 读取 /input/case.json、task.md、材料和实际 workorder，用 `python /skills/weekly-skill/case_brief.py /input /app/work/brief.json` 清点工作单。定位论文证据时可追加 `--find "Fig. 2"`（替换成工单实际图号、数值或措辞）。pdf_sources 给出物理页码、匹配词框的显示坐标和同段上下文。打开对应原页核对图注、单位和比较条件；扫描页需渲染或 OCR。核对目标、生成/编辑模式、需保留的原件、文件名和 output_contract。实际文件优先于标签。工作副本放 /app/work。
2. **双图比较先查倍率。** 若主结论依赖两张实测图中的大小或间距，且两张原图均有独立标定，可按 WORKFLOW.md 首例设置 comparison。让两组占据同样物理范围及版面宽度，比例尺直接贴在各图下方。对照 crop-context.png 看选区有无遗漏反例，再在彩色和灰度缩图中检查问题、方法、组别、主结果及适用条件是否仍可辨认。不能据图面相似就断言统计等效。原稿返修仍须沿用给定源文件。
3. abstract.py 按工单尺寸排版；单一主结果可用 result-focus 将结果面板作为视觉主角。原始图像可依据记录的横向像素校准叠加可编辑比例尺；输出缩略图检查实际阅读效果。分组摘要可从原表绑定比较对象、自动同步结论中的差值与相对变化、保留非对称区间；也可从论文原图按页/坐标裁选，保留必要比例尺与图例。记录原图号、裁剪和图元来源，查看 print-check.json；任何面板有溢出就调整文本/网格，重导后按最终刊宽复查。
4. 优先编辑给定的 editable SVG。保留原 viewBox、坐标变换、命名组与应保持的对象。用 svg_proof.py 对最终 SVG 真实导出 PDF/PNG；原稿编辑加 --before，并按工单逐个 --protect。核对最终物理尺寸、颜色、密度、中文/符号字形、标注越界和实际像素。
5. 对每个主要面板或关系记录 source_file、具体页段/记录/字段、条件、科学判断、最终对象或页号。对差值、倍数、相对变化或百分点，用 evidence.py 的 calculation 从两个原始记录独立复算成品标注（示例见 WORKFLOW.md）；对引用核对定位；仍须对照原材料判断科学结论是否成立。记录逐项变更、例外和未完成项。
6. 将可编辑源文件、真实导出和案例要求的材料放在 /app/output。按原 case_id 和 output_contract 的原字段/类型撰写 result-draft.json，content_map 写实际对应关系，compliance_checks 写检查方法和观察结果，exceptions 写边界。运行 `python /skills/weekly-skill/verify.py /input/case.json /app/output --draft /app/work/result-draft.json`。全部技术检查通过后原子写入 result.json；未完成时保留诚实的部分交付。不要用计划、占位图或分数自评代替文件。

脚本参数、依赖、真实运行步骤和最小示例见 WORKFLOW.md。按当前任务只选择需要的工具；python /skills/weekly-skill/example.py 在临时目录执行合成正反例，供安装者独立复核。
