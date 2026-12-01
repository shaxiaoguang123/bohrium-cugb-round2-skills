---
name: apparatus-and-route
description: 将已给实验装置或技术路线转成可编辑的部件、接口与阶段图。
---
# 实验装置与技术路线

分清普通装置的物料、能量、信号，与路线图中的实验阶段依赖。按资料核对部件数、进出口名称、方向、数量单位和开放端，图中相交处不能自动算接口。

1. 读取 /input/case.json、task.md、材料和实际 workorder，用 `python /skills/weekly-skill/case_brief.py /input /app/work/brief.json` 清点工作单。定位论文证据时可追加 `--find "Fig. 2"`（替换成工单实际图号、数值或措辞）。pdf_sources 给出物理页码、匹配词框的显示坐标和同段上下文。打开对应原页核对图注、单位和比较条件；扫描页需渲染或 OCR。核对目标、生成/编辑模式、需保留的原件、文件名和 output_contract。实际文件优先于标签。工作副本放 /app/work。
2. 原稿已有器件符号、工单要求按清单增补时，用 extend_source.py 在原层放置有位号的真实符号实例并连接原图箭头。parts/ports 以实际材料为依据。ports.py 对确认存在的连线可设 route=orthogonal 生成避开部件内部的纸面路线；明确给定走线时用 via。技术路线用 stages.py 按真实交付物核验每步输入和上游产出，绘制并行阶段、里程碑和有条件的返工回路。对重复出现的放大图用相同实体标识，不重复算器件。
3. 优先编辑给定的 editable SVG。保留原 viewBox、坐标变换、命名组与应保持的对象。用 svg_proof.py 对最终 SVG 真实导出 PDF/PNG；原稿编辑加 --before，并按工单逐个 --protect。核对最终物理尺寸、颜色、密度、中文/符号字形、标注越界和实际像素。
4. 对每个主要面板或关系记录 source_file、具体页段/记录/字段、条件、科学判断、最终对象或页号。对差值、倍数、相对变化或百分点，用 evidence.py 的 calculation 从两个原始记录独立复算成品标注（示例见 WORKFLOW.md）；对引用核对定位；仍须对照原材料判断科学结论是否成立。记录逐项变更、例外和未完成项。
5. 将可编辑源文件、真实导出和案例要求的材料放在 /app/output。按原 case_id 和 output_contract 的原字段/类型撰写 result-draft.json，content_map 写实际对应关系，compliance_checks 写检查方法和观察结果，exceptions 写边界。运行 `python /skills/weekly-skill/verify.py /input/case.json /app/output --draft /app/work/result-draft.json`。全部技术检查通过后原子写入 result.json；未完成时保留诚实的部分交付。不要用计划、占位图或分数自评代替文件。

脚本参数、依赖、真实运行步骤和最小示例见 WORKFLOW.md。按当前任务只选择需要的工具；python /skills/weekly-skill/example.py 在临时目录执行合成正反例，供安装者独立复核。
