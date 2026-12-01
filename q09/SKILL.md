---
name: presentation-template-transfer
description: 在指定的真实演示模板中迁移论文内容并验证母版布局、可编辑性及渲染。
---
**运行入口。** 先在 /app/work 运行 python /skills/weekly-skill/case_brief.py /input /app/work/brief.json，读取真实 case、任务说明、材料、工单和列出的源文件。brief 保留原字段、数组顺序和 JSON Pointer，可按工单要求一条条核销。不要拿本 Skill 的合成示例代替案例，也不要为跑完所有辅助脚本耗尽作图/成稿时间。

先回答三个问题并落实到文件：本案要解决的具体科研问题是什么？给出的原始材料能支持哪些对象、论断、数值和不确定性？需要保留原件哪些部分、实际交付哪些可打开文件？从工单挑出约束按生成、编辑、适配分流。优先完成真实产物，再做逆向审查：打开导出件，任选每个主要面板/页的核心结论，独立从源材料重建其方向、条件、分母、单位或证据，修复误差后重新导出。为每一条要求留下 requirement_pointer、实际页/元素、source_locator、已执行动作和可复核结果。将这些有内容的记录并入案例 contract 指定的字段；单纯罗列文件名、哈希或“已验证”不能回答科学问题。

适配时从实际目标模板实例化、按版式角色映射占位符。保持模板页眉页脚、主题色、标题层级及可读字号。逐图判断图片、数据图、矢量图或表格该保留哪种原生形态，保留轴、图例、备注、脚注与裁剪边界。没有合适占位符时选同母版布局并记录几何偏差，禁止整页贴图。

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
