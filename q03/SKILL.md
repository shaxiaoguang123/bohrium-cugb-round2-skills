---
name: pathway-evidence-map
description: 按已发表材料绘制可追溯的生物机制与通路示意图。
---
# 生物机制图与通路图

描述给定非致病生理材料。按来源逐条区分直接观测、作者推断和仍未知的关系，同一区室的新图可设 `layout_order: "flow"` 依证据方向排列上下游，明确的回调以 `feedback: true` 保留。保留细胞类型、区室、物种、状态和条件。共定位不直接作为结合证据，丰度不替代活性，转位也不自动代表调控。

1. 读取 /input/case.json、task.md、材料和实际 workorder，用 `python /skills/weekly-skill/case_brief.py /input /app/work/brief.json` 清点工作单。定位论文证据时可追加 `--find "Fig. 2"`（替换成工单实际图号、数值或措辞）。pdf_sources 给出物理页码、匹配词框的显示坐标和同段上下文。打开对应原页核对图注、单位和比较条件；扫描页需渲染或 OCR。核对目标、生成/编辑模式、需保留的原件、文件名和 output_contract。实际文件优先于标签。工作副本放 /app/work。
2. 新建图给每种实体、位置与状态独立 ID；明确跨膜的实体锚定相邻区室界面，使用 compartments.py 画激活、抑制、结合、转运、修饰、招募及回路；有测量表时按实体键和条件绑定同一色标，单列未报告值。编辑原图时先定位实际 SVG 边、端点、图例。局部返修优先按 WORKFLOW.md 开头的短例运行 source_edit.py，逐项绑定原文。遇到共享符号只重定向指定实例，行内样式按实际生效字段改。来源明确为实体对过程的调节时，用 modulation.py 在原曲线端点和原图例上同步生成有依据的刺激、抑制或催化符号。敏感的病原体增强或传播等只作非操作性概览。
3. 优先编辑给定的 editable SVG。保留原 viewBox、坐标变换、命名组与应保持的对象。用 svg_proof.py 对最终 SVG 真实导出 PDF/PNG；原稿编辑加 --before，并按工单逐个 --protect。同尺寸局部返修先在原图划定各修改区，再用 --regions 验证每处确实改变、区外像素未变。查看端点和图例的前后对照小图，确认方向、限定词和证据相符。核对最终物理尺寸、颜色、密度、中文/符号字形、标注越界和实际像素。
4. 对每个主要面板或关系记录 source_file、具体页段/记录/字段、条件、科学判断、最终对象或页号。对差值、倍数、相对变化或百分点，用 evidence.py 的 calculation 从两个原始记录独立复算成品标注（示例见 WORKFLOW.md）；对引用核对定位；仍须对照原材料判断科学结论是否成立。记录逐项变更、例外和未完成项。
5. 将可编辑源文件、真实导出和案例要求的材料放在 /app/output。按原 case_id 和 output_contract 的原字段/类型撰写 result-draft.json，content_map 写实际对应关系，compliance_checks 写检查方法和观察结果，exceptions 写边界。运行 `python /skills/weekly-skill/verify.py /input/case.json /app/output --draft /app/work/result-draft.json`。全部技术检查通过后原子写入 result.json；未完成时保留诚实的部分交付。不要用计划、占位图或分数自评代替文件。

脚本参数、依赖、真实运行步骤和最小示例见 WORKFLOW.md。按当前任务只选择需要的工具；python /skills/weekly-skill/example.py 在临时目录执行合成正反例，供安装者独立复核。
