---
name: data-to-editable-chart
description: 由实际数据表生成可复算的科研图表并校验每个系列及误差含义。
---
# 科研数据图表

读表后先确定一行代表什么、独立样本键、分组/过滤条件、数值列、单位和误差的定义。画之前选出至少一个关键数，从数据行手算核对。不可用柱高/外观猜读已有精确数据。

1. 读取 /input/case.json、task.md、材料和实际 workorder，用 `python /skills/weekly-skill/case_brief.py /input /app/work/brief.json` 清点工作单。定位论文证据时可追加 `--find "Fig. 2"`（替换成工单实际图号、数值或措辞）。pdf_sources 给出物理页码、匹配词框的显示坐标和同段上下文。打开对应原页核对图注、单位和比较条件；扫描页需渲染或 OCR。核对目标、生成/编辑模式、需保留的原件、文件名和 output_contract。实际文件优先于标签。工作副本放 /app/work。
2. 每组独立原始观测用 replicates.py；需显示分布时选择 display=box，由同一组真实数据生成四分位箱、须端（必要时标为插值箱边）和保留全部离群观测的点层；已有汇总、不对称置信区间、对数轴或跨面板系列用 panels.py。时间序列先找采样计划或缺测编码。折线面板用 sampling 在各系列各自的漏采位置断开线段，图下标记时间，保留真实零和有依据的长间隔。只掌握零散时点且无法判断连续性时画散点。矩阵数据可用 heatmap.py 从长表直接绘制可选中的单元格；区别来源声明缺测、缺少组合与实测零。修已有 SVG 时保留非目标图层，修改图元、图例、标签及相关误差线。原图中已有测点和不对称区间的数值更正，按 [原位校订说明](INTERVAL-EDIT.md) 绑定新旧源记录，同时更新测点、须线、端帽与读数。最终抽查每面板首末值及极值，输出行号、列名、变换、单位、条件和图元 ID。
3. 对已有普通竖柱图的数值勘误，按 WORKFLOW.md 首例用 bar_proof.py 从两版原表修订，并从**最终 PDF 的实际刻度和印刷像素**反算柱高。原稿裁剪可能让写着新数值的柱子仍停在旧位置。检查投稿栏宽、最小字号、字体嵌入和实际 TIFF 分辨率。只在工单要求时交付相应格式。遇到遮挡或裁剪先找原因，保留原稿，不得为通过检查擅自删保护区域。
4. 优先编辑给定的 editable SVG。保留原 viewBox、坐标变换、命名组与应保持的对象。用 svg_proof.py 对最终 SVG 真实导出 PDF/PNG；原稿编辑加 --before，并按工单逐个 --protect。核对最终物理尺寸、颜色、密度、中文/符号字形、标注越界和实际像素。
5. 对每个主要面板或关系记录 source_file、具体页段/记录/字段、条件、科学判断、最终对象或页号。对差值、倍数、相对变化或百分点，用 evidence.py 的 calculation 从两个原始记录独立复算成品标注（示例见 WORKFLOW.md）；对引用核对定位；仍须对照原材料判断科学结论是否成立。记录逐项变更、例外和未完成项。
6. 将可编辑源文件、真实导出和案例要求的材料放在 /app/output。按原 case_id 和 output_contract 的原字段/类型撰写 result-draft.json，content_map 写实际对应关系，compliance_checks 写检查方法和观察结果，exceptions 写边界。运行 `python /skills/weekly-skill/verify.py /input/case.json /app/output --draft /app/work/result-draft.json`。全部技术检查通过后原子写入 result.json；未完成时保留诚实的部分交付。不要用计划、占位图或分数自评代替文件。

脚本参数、依赖、真实运行步骤和最小示例见 WORKFLOW.md。按当前任务只选择需要的工具；python /skills/weekly-skill/example.py 在临时目录执行合成正反例，供安装者独立复核。
