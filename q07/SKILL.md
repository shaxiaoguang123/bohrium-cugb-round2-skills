---
name: academic-slide-editor
description: 按页级工单生成或修改学术演示稿并保护未指定修改的页和母版。
---
**运行入口。** 先在 /app/work 运行 python /skills/weekly-skill/case_brief.py /input /app/work/brief.json，读取真实 case、任务说明、材料、工单和列出的源文件。brief 保留原字段、数组顺序和 JSON Pointer，可按工单要求一条条核销。不要拿本 Skill 的合成示例代替案例，也不要为跑完所有辅助脚本耗尽作图/成稿时间。

先回答三个问题并落实到文件：本案要解决的具体科研问题是什么？给出的原始材料能支持哪些对象、论断、数值和不确定性？需要保留原件哪些部分、实际交付哪些可打开文件？从工单挑出约束按生成、编辑、适配分流。优先完成真实产物，再做逆向审查：打开导出件，任选每个主要面板/页的核心结论，独立从源材料重建其方向、条件、分母、单位或证据，修复误差后重新导出。为每一条要求留下 requirement_pointer、实际页/元素、source_locator、已执行动作和可复核结果。将这些有内容的记录并入案例 contract 指定的字段；单纯罗列文件名、哈希或“已验证”不能回答科学问题。

对工单里的每个修改分别记录旧值/旧表述、目标值、修改页/shape、是否影响图表/脚注/备注。任何数据变更都须查找正文、原生 chart、内嵌 workbook 和讲稿中的同项陈述，逐项注明需同步或应保留，并核对未授权页的内容与渲染差异。

数值勘误先认准仪器/条件/版本键；同一页及别页可能有不同样本的相同数值。用 patch_deck.py 的 sources 绑定同一条真实 CSV 记录到所有需改的图注、原生表格及对应讲稿，locked_pages 明确“看起来相同但应保留”的页。它按字符保留未变的单位、上下标、斜体和引文链接，最终回读整稿。对于实际改动的图表缓存和内嵌 Excel，则按 [CHART-EDITS.md](CHART-EDITS.md) 使用 native_data.py 的 patch_values/refresh，保留类别与系列身份、无关工作表和样式。

以 starting-deck 为基线列出允许修改的页与对象。patch_deck.py 处理文本/单元格，native_data.py 处理原生表图与工作簿，保留其他页面。

对最终稿运行 python /skills/weekly-skill/deck_proof.py presentation.pptx /app/work/proof。局部编辑时追加 --before starting-deck.pptx --locked 1 3（仅填工单实际锁定页号）。工具在独立的 LibreOffice 配置目录真实导出 PDF，并对所有页生成 PNG、标出画布外对象、回读文字及备注。检查每张 PNG，修复遮挡或溢出并重新导出。将最终 PDF 而非旧版本复制到约定输出路径。依赖 python-pptx、Pillow、PyMuPDF 与 soffice；工具缺失时使用实际可用渲染器并记录限制。


## 运行入口
文本及表格局部改动 patch_deck.py；源数据或图表工作簿修改 native_data.py；新增页 slides.py。保留指定页的原始备注、模板关系、旧值和批准的变更原因。
脚本位于本 Skill 目录。读取 WORKFLOW.md 相应段落以获得参数、最小示例、依赖和边界。执行脚本后回读文件；示例程序仅供独立安装检查。

## 在真实案例上的调用顺序

先打开实际工单和 material、纸稿/数据、原图/模板，按照工单确定生成、定点修改或迁移模式。在工作目录给每个任务要求编号，逐条记「要求、预期元素或页、来源、保存路径、检查方法」。把真实输入中的科学名词、条件、单位和例外原样录入。以实际工单字段为准，下面的辅助脚本输入只是内部中间格式；不要让示例数据进入交付物。

将已经核实的论断写成 claims.json 数组。source.file 相对实际输入根目录；JSON 指针如 /results/0/value，CSV record=1 表示第一条数据记录，另给 column；PDF 用实际页码 page，从 1 开始。每项给最小充分 quote。target 指向最终 SVG 的实际 id，或成品 PPTX 的 page 和可选 shape_id；可加 text 逐字检查当前可见标签。效果量需交代比较对象、单位、条件与不确定性，推断关系另行标识。先画出/编辑成品，再运行：

    python /skills/weekly-skill/evidence.py /input /app/work/claims.json EDITABLE /app/work/checked-evidence.json

读 review_ids 修正或明确列入 exceptions。脚本确认定位和原文，推理、图像内容、条件及关系方向要对原材料逐项复核。生成 /app/output/result.json 时，把每项实际映射写入工单要求的 content_map；将成品查看结果（含具体页/区、期望、观察结果及证据文件）填入 compliance_checks。不要只交一个侧文件路径或笼统的“通过”。先保存可独立打开的交付物与诚实部分结果，再补齐次要细节；保留全部原合同字段及类型。
