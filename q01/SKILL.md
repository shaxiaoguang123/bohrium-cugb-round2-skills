---
name: scientific-schematic
description: 生成或定点修改可编辑科研流程、结构及概念示意图。
---
# 科研示意图

把每一条边写成一条能与材料比对的陈述：起点、作用、终点、条件、出处。先画科学实体和分支，再安排版面。概念相关、层级包含、因果、时序选用不同图法；没有方向依据时不用单向箭头。

1. 读取 /input/case.json、task.md、材料和实际 workorder，用 `python /skills/weekly-skill/case_brief.py /input /app/work/brief.json` 清点工作单。定位论文证据时可追加 `--find "Fig. 2"`（替换成工单实际图号、数值或措辞）。pdf_sources 给出物理页码、匹配词框的显示坐标和同段上下文。打开对应原页核对图注、单位和比较条件；扫描页需渲染或 OCR。核对目标、生成/编辑模式、需保留的原件、文件名和 output_contract。实际文件优先于标签。工作副本放 /app/work。
2. **源表更新时先绑定数据。** 若原示意图已有实体、重复视图和图例，用 WORKFLOW.md 开头的 data_legend 方案。先确认要显示的条件、分类依据、边界和单位。让原稿中的数值、色块、可见代码与图例计数来自同一张表。按实体计数，局部放大不重复算。未报告、真实零和未列入本条件的记录分开处理。每次刷新后对照实际 PDF、PNG 及修改记录，检查标题和箭头是否也需修改。
3. 结构分解、实体归属用 hierarchy.py 依据证据生成嵌套分组；时序/依赖任务用 layers.py 分层，显式标 feedback 的边走独立回路带；原图返修用 source_edit.py 修改实际对象和 marker。以 relations.py 回读形状与标签，有 SVG marker 的连接器用 ports_audit.py 按根画布坐标测量实际曲线的起终点、来源规定的端口及 CSS 箭头，复核方向。
4. 优先编辑给定的 editable SVG。保留原 viewBox、坐标变换、命名组与应保持的对象。用 svg_proof.py 对最终 SVG 真实导出 PDF/PNG；原稿编辑加 --before，并按工单逐个 --protect。核对最终物理尺寸、颜色、密度、中文/符号字形、标注越界和实际像素。
5. 对每个主要面板或关系记录 source_file、具体页段/记录/字段、条件、科学判断、最终对象或页号。对差值、倍数、相对变化或百分点，用 evidence.py 的 calculation 从两个原始记录独立复算成品标注（示例见 WORKFLOW.md）；对引用核对定位；仍须对照原材料判断科学结论是否成立。记录逐项变更、例外和未完成项。
6. 将可编辑源文件、真实导出和案例要求的材料放在 /app/output。按原 case_id 和 output_contract 的原字段/类型撰写 result-draft.json，content_map 写实际对应关系，compliance_checks 写检查方法和观察结果，exceptions 写边界。运行 `python /skills/weekly-skill/verify.py /input/case.json /app/output --draft /app/work/result-draft.json`。全部技术检查通过后原子写入 result.json；未完成时保留诚实的部分交付。不要用计划、占位图或分数自评代替文件。

脚本参数、依赖、真实运行步骤和最小示例见 WORKFLOW.md。按当前任务只选择需要的工具；python /skills/weekly-skill/example.py 在临时目录执行合成正反例，供安装者独立复核。
