---
name: academic-slide-editor
description: 按页级工单生成或修改学术演示稿并保护未指定修改的页和母版。
---
# 学术 PPT 生成与定点编辑

先盘点原稿中标题、段落、表格、图表工作簿、图注与讲者备注。针对工单列出允许改的页/对象、旧值、新值和依据。同一数字的多处出现需根据主张判断是否同步，不能无差别全局替换。

1. 读取 /input/case.json、task.md、材料和实际 workorder，用 `python /skills/weekly-skill/case_brief.py /input /app/work/brief.json` 清点工作单。定位论文证据时可追加 `--find "Fig. 2"`（替换成工单实际图号、数值或措辞）。pdf_sources 给出物理页码、匹配词框的显示坐标和同段上下文。打开对应原页核对图注、单位和比较条件；扫描页需渲染或 OCR。核对目标、生成/编辑模式、需保留的原件、文件名和 output_contract。实际文件优先于标签。工作副本放 /app/work。
2. patch_deck.py 可跨 run 修改、定位单元格与备注；多处必须同步时设同一 sync_group 与 required_surfaces。任一旧值或目标不符时先修计划。图表数据用 native_data.py；时间、剂量等数值横轴用原生 XY 图保留不等采样间隔和各系列独立横坐标。类别柱/折线图可将原表给定的置信上下界写成真正的非对称误差线与内嵌工作簿公式。最后以 deck_diff.py 回读改动，再将锁定页与原稿真实渲染比对。
3. 按工单提供的 starting-deck 或 target-template 制作原生可编辑 presentation.pptx。用 deck_proof.py 真实导出 PDF 与逐页 PNG；编辑时配合 --before 和 --locked。对照原稿/模板审查每张页的字体、图像裁切、轴、页脚、越界、备注与锁定页。
4. 对每个主要结论页记录 source_file、具体页段/记录/字段、条件、科学判断、最终对象或页号。对差值、倍数、相对变化或百分点，用 evidence.py 的 calculation 从两个原始记录独立复算成品标注（示例见 WORKFLOW.md）；对引用核对定位；仍须对照原材料判断科学结论是否成立。记录逐项变更、例外和未完成项。
5. 将可编辑源文件、真实导出和案例要求的材料放在 /app/output。按原 case_id 和 output_contract 的原字段/类型撰写 result-draft.json，content_map 写实际对应关系，compliance_checks 写检查方法和观察结果，exceptions 写边界。运行 `python /skills/weekly-skill/verify.py /input/case.json /app/output --draft /app/work/result-draft.json`。全部技术检查通过后原子写入 result.json；未完成时保留诚实的部分交付。不要用计划、占位图或分数自评代替文件。

脚本参数、依赖、真实运行步骤和最小示例见 WORKFLOW.md。按当前任务只选择需要的工具；python /skills/weekly-skill/example.py 在临时目录执行合成正反例，供安装者独立复核。
