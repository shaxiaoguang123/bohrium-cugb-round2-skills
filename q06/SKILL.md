---
name: paper-to-academic-slides
description: 根据实际论文、目标听众与时长生成带证据及备注的可编辑学术 PPT。
---
# 论文转学术汇报

用论文自己要解决的问题组织主线，从关键结果倒推读者需知道的假设和方法。每张结果页只有一个有条件的结论、一份能读出的证据以及对应的原文图表/页段；区分前人结果、本文实测和作者讨论。

1. 读取 /input/case.json、task.md、材料和实际 workorder，必要时以 case_brief.py 导出字段与文件清单。核对目标、生成/编辑模式、需保留的原件、文件名和 output_contract。实际文件优先于标签。工作副本放 /app/work。
2. **先写出听众离场时应能复述的一句结论。** 回读整篇材料中会改变这句话的条件、反例和局限。生成整册新稿时优先看 WORKFLOW.md 的 talk 示例。在真实模板上给关键事实分配 ID，反向结果与局限一并带到结尾。每页给听众一条能核对的证据，给讲者另写读图提示、过渡、答疑和时间。回读导出 PDF 与实际备注，再按讲稿试讲。仅编辑已有页、无法获得可检索原文或需保留现有模板页时，走下方普通流程，逐项人工补核。
3. paper_assets.py 按显示页坐标裁原论文（含旋转页），slides.py 将结果放进指定版式。可为裁图提供高度和原生可编辑图注；模板保留页计入页号。源数据适合重画时用 native_data.py 建原生图表或表格。同页相邻图或分面须核实图号、图注与实际裁区。对可从原文读取两组同单位数据的结果页，在 evidence 中使用 panel_anchor 与 contrast，将条件、两组读数、差值和适用范围写入可编辑标题、图注与讲稿；完整工单示例见 WORKFLOW.md 的“将一个定量结果写进整套演讲稿”。逐页核对证据、讲稿、时间、总页数和图注。
4. 按工单提供的 starting-deck 或 target-template 制作原生可编辑 presentation.pptx。用 deck_proof.py 真实导出 PDF 与逐页 PNG；编辑时配合 --before 和 --locked。对照原稿/模板审查每张页的字体、图像裁切、轴、页脚、越界、备注与锁定页。
5. 对每个主要结论页记录 source_file、具体页段/记录/字段、条件、科学判断、最终对象或页号。evidence.py 可核对引文定位；仍须对照原材料判断科学结论是否成立。记录逐项变更、例外和未完成项。
6. 将可编辑源文件、真实导出和案例要求的材料放在 /app/output。按原 case_id 和 output_contract 的原字段/类型撰写 result-draft.json，content_map 写实际对应关系，compliance_checks 写检查方法和观察结果，exceptions 写边界。运行 `python /skills/weekly-skill/verify.py /input/case.json /app/output --draft /app/work/result-draft.json`。全部技术检查通过后原子写入 result.json；未完成时保留诚实的部分交付。不要用计划、占位图或分数自评代替文件。

脚本参数、依赖、真实运行步骤和最小示例见 WORKFLOW.md。按当前任务只选择需要的工具；python /skills/weekly-skill/example.py 在临时目录执行合成正反例，供安装者独立复核。
