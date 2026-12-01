---
name: pathway-evidence-map
description: 按已发表材料绘制可追溯的生物机制与通路示意图。
---
先从原文提取正常生理/非致病材料的实体位置、调控/结合/转运及证据性质；需要保留原稿时只改目标组，新图使用 compartments.py。

对最终 SVG（含局部修改后的版本）运行 python /skills/weekly-skill/svg_proof.py final.svg /app/work/proof --dpi 300，其中 DPI 替换为工单值。编辑任务再加 --before original.svg，并逐项 --protect 锁定元素ID。实际导出 PDF/PNG、命名元素增删改清单、差异图与变化边界，选择符合合同的成品复制到输出目录。需要 Inkscape 或 CairoSVG 或 PyMuPDF，及 Poppler/Pillow；有字体、滤镜或外链资源时优先用设计时的渲染器，核对实际字形，不能把非空图等同于正确图。


## 运行入口
生理机制新图：compartments.py spec.json OUT；原图修改：svg_edit.py original.svg edits.json final.svg。分别处理区室、分子类型、修饰及反馈边、方向、未知条件。限于描述性生理和非致病材料；敏感的病原体增强或传播等只作非操作性概览。
脚本位于本 Skill 目录。读取 WORKFLOW.md 相应段落以获得参数、最小示例、依赖和边界。执行脚本后回读文件；示例程序仅供独立安装检查。

## 在真实案例上的调用顺序

先打开实际工单和 material、纸稿/数据、原图/模板，按照工单确定生成、定点修改或迁移模式。在工作目录给每个任务要求编号，逐条记「要求、预期元素或页、来源、保存路径、检查方法」。把真实输入中的科学名词、条件、单位和例外原样录入。以实际工单字段为准，下面的辅助脚本输入只是内部中间格式；不要让示例数据进入交付物。

将已经核实的论断写成 claims.json 数组。source.file 相对实际输入根目录；JSON 指针如 /results/0/value，CSV record=1 表示第一条数据记录，另给 column；PDF 用实际页码 page，从 1 开始。每项给最小充分 quote。target 指向最终 SVG 的实际 id，或成品 PPTX 的 page 和可选 shape_id；可加 text 逐字检查当前可见标签。效果量需交代比较对象、单位、条件与不确定性，推断关系另行标识。先画出/编辑成品，再运行：

    python /skills/weekly-skill/evidence.py /input /app/work/claims.json EDITABLE /app/work/checked-evidence.json

读 review_ids 修正或明确列入 exceptions。脚本确认定位和原文，推理、图像内容、条件及关系方向要对原材料逐项复核。生成 /app/output/result.json 时，把每项实际映射写入工单要求的 content_map；将成品查看结果（含具体页/区、期望、观察结果及证据文件）填入 compliance_checks。不要只交一个侧文件路径或笼统的“通过”。先保存可独立打开的交付物与诚实部分结果，再补齐次要细节；保留全部原合同字段及类型。
