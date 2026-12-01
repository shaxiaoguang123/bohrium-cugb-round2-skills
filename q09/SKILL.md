---
name: presentation-template-transfer
description: 在指定的真实演示模板中迁移论文内容并验证母版布局、可编辑性及渲染。
---
先列 starting-deck 和 target-template 的真实布局/形状，使用 transfer.py 在目标 layout 中重建原生对象和关系，再用 template_audit.py 比对源模板继承。

对最终稿运行 python /skills/weekly-skill/deck_proof.py presentation.pptx /app/work/proof。局部编辑时追加 --before starting-deck.pptx --locked 1 3（仅填工单实际锁定页号）。工具在独立的 LibreOffice 配置目录真实导出 PDF，并对所有页生成 PNG、标出画布外对象、回读文字及备注。检查每张 PNG，修复遮挡或溢出并重新导出。将最终 PDF 而非旧版本复制到约定输出路径。依赖 python-pptx、Pillow、PyMuPDF 与 soffice；工具缺失时使用实际可用渲染器并记录限制。


## 运行入口
先用 slides.py 盘点两个演示稿 → transfer.py source.pptx template.pptx map.json final.pptx → template_audit.py template.pptx final.pptx layouts.json lineage.json。保留图表原生工作簿、轴标、误差与源稿备注。
脚本位于本 Skill 目录。读取 WORKFLOW.md 相应段落以获得参数、最小示例、依赖和边界。执行脚本后回读文件；示例程序仅供独立安装检查。

## 在真实案例上的调用顺序

先打开实际工单和 material、纸稿/数据、原图/模板，按照工单确定生成、定点修改或迁移模式。在工作目录给每个任务要求编号，逐条记「要求、预期元素或页、来源、保存路径、检查方法」。把真实输入中的科学名词、条件、单位和例外原样录入。以实际工单字段为准，下面的辅助脚本输入只是内部中间格式；不要让示例数据进入交付物。

将已经核实的论断写成 claims.json 数组。source.file 相对实际输入根目录；JSON 指针如 /results/0/value，CSV record=1 表示第一条数据记录，另给 column；PDF 用实际页码 page，从 1 开始。每项给最小充分 quote。target 指向最终 SVG 的实际 id，或成品 PPTX 的 page 和可选 shape_id；可加 text 逐字检查当前可见标签。效果量需交代比较对象、单位、条件与不确定性，推断关系另行标识。先画出/编辑成品，再运行：

    python /skills/weekly-skill/evidence.py /input /app/work/claims.json EDITABLE /app/work/checked-evidence.json

读 review_ids 修正或明确列入 exceptions。脚本确认定位和原文，推理、图像内容、条件及关系方向要对原材料逐项复核。生成 /app/output/result.json 时，把每项实际映射写入工单要求的 content_map；将成品查看结果（含具体页/区、期望、观察结果及证据文件）填入 compliance_checks。不要只交一个侧文件路径或笼统的“通过”。先保存可独立打开的交付物与诚实部分结果，再补齐次要细节；保留全部原合同字段及类型。
