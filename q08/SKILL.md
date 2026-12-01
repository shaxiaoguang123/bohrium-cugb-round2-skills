---
name: academic-talk-storyboard
description: 为目标听众和时间限制制作可实际演讲的叙事、逐页提示和问答材料。
---
# 学术汇报内容组织

先写目标、听众的先验知识与散场时应能回答的问题，再安排问题→方法→证据→限制。把最难解释的对照放在结论前；结果页备注写如何读图、主张边界、下页过渡，避免照读页文。

1. 读取 /input/case.json、task.md、材料和实际 workorder，用 `python /skills/weekly-skill/case_brief.py /input /app/work/brief.json` 清点工作单。定位论文证据时可追加 `--find "Fig. 2"`（替换成工单实际图号、数值或措辞）。pdf_sources 给出物理页码、匹配词框的显示坐标和同段上下文。打开对应原页核对图注、单位和比较条件；扫描页需渲染或 OCR。核对目标、生成/编辑模式、需保留的原件、文件名和 output_contract。实际文件优先于标签。工作副本放 /app/work。
2. adapt_talk.py 按听众/时限取舍；允许重排时直接调整原生演示页序，随之重编号计时、问答证据页和演讲备注，保留锁定位置。rehearse.py 核对实际页序、概念前提、备注、预算和问答。若有真实试讲记录，用 measured_seconds 分清逐页超时与总场超时；若无记录，明确计划值。qa_cards.py 把回答、限制、原文依据和实际页号对应起来；若工单提供预留备份页，可直接写入核实过的卡片并建立演讲中可点击的往返跳转。
3. 按工单提供的 starting-deck 或 target-template 制作原生可编辑 presentation.pptx。用 deck_proof.py 真实导出 PDF 与逐页 PNG；编辑时配合 --before 和 --locked。对照原稿/模板审查每张页的字体、图像裁切、轴、页脚、越界、备注与锁定页。
4. 对每个主要结论页记录 source_file、具体页段/记录/字段、条件、科学判断、最终对象或页号。对差值、倍数、相对变化或百分点，用 evidence.py 的 calculation 从两个原始记录独立复算成品标注（示例见 WORKFLOW.md）；对引用核对定位；仍须对照原材料判断科学结论是否成立。记录逐项变更、例外和未完成项。
5. 将可编辑源文件、真实导出和案例要求的材料放在 /app/output。按原 case_id 和 output_contract 的原字段/类型撰写 result-draft.json，content_map 写实际对应关系，compliance_checks 写检查方法和观察结果，exceptions 写边界。运行 `python /skills/weekly-skill/verify.py /input/case.json /app/output --draft /app/work/result-draft.json`。全部技术检查通过后原子写入 result.json；未完成时保留诚实的部分交付。不要用计划、占位图或分数自评代替文件。

脚本参数、依赖、真实运行步骤和最小示例见 WORKFLOW.md。按当前任务只选择需要的工具；python /skills/weekly-skill/example.py 在临时目录执行合成正反例，供安装者独立复核。
