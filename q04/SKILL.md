---
name: apparatus-and-route
description: 将已给实验装置或技术路线转成可编辑的部件、接口与阶段图。
---
**有起始 SVG 先走返修。** 查工单要求保留的图层、部件、端口和方向证据。若线路接错口、箭头反向或原文没报告方向，按 WORKFLOW.md 首例在原图上运行 source_edit.py。它按实际图形变换定位接口，检查最终连线两端和生效箭头。保留原图、编辑计划、可编辑结果和改动依据。仅在确需新绘时从下方工具选起点。

若原材料分为标定、采样、监测或反馈工况，先区分“物理接口实际相接”与“哪种工况有实际流动或信号”。在 ports.py 的 operating_modes 中给每个工况的每条已有连接注明 active/inactive/unknown 和依据。按工况并排生成相同器件位置的真实 SVG、PDF、PNG；有证据的活动通道才带方向箭头。对图中重合的独立线，查看 ports-map.json 的 overlaps，修正不清楚的走线，或以明确原文支持的总线给它们同一标识。不得据线条相交或重合虚构设备接点。

**运行入口。** 先在 /app/work 运行 python /skills/weekly-skill/case_brief.py /input /app/work/brief.json，读取真实 case、任务说明、材料、工单和列出的源文件。brief 保留原字段、数组顺序和 JSON Pointer，可按工单要求一条条核销。不要拿本 Skill 的合成示例代替案例，也不要为跑完所有辅助脚本耗尽作图/成稿时间。

先回答三个问题并落实到文件：本案要解决的具体科研问题是什么？给出的原始材料能支持哪些对象、论断、数值和不确定性？需要保留原件哪些部分、实际交付哪些可打开文件？从工单挑出约束按生成、编辑、适配分流。优先完成真实产物，再做逆向审查：打开导出件，任选每个主要面板/页的核心结论，独立从源材料重建其方向、条件、分母、单位或证据，修复误差后重新导出。为每一条要求留下 requirement_pointer、实际页/元素、source_locator、已执行动作和可复核结果。将这些有内容的记录并入案例 contract 指定的字段；单纯罗列文件名、哈希或“已验证”不能回答科学问题。

按原装置分别复核部件数量、接口归属、驱动/采集信号与样品流向；放大视图重复绘制的同一件不能算两件。方法路线须说明每个阶段的输入、产物和下一步判断条件；不能从相邻框或连线交点推断接口连通。给出依据不足的未连项。

### 首先判定工单的交付模式
实际输入存在起始 SVG、需纠错/返修、或要求保留源图时，第一份可交付物必须由原始源文件产生。盘点 viewBox、defs/marker、组 ID、内部变换、单位、数据表和要求保持的对象。执行指定的科学修改，不能只改标题、套色或重画一张泛化流程图。若是生成题，采用材料中真实科学对象、图形语言、比较条件和测量范围，构图需回答任务问题。

原图局部文字或样式修正可用 `python /skills/weekly-skill/source_edit.py starting.svg edits.json final.svg`。例如 `{"protected":["legend"],"edits":[{"id":"channel-label","field":"text","old":"A","new":"B","source":"通道表第2行","reason":"按记录修正显示通道"}]}`。同时检查是否需改连线本身。在空工作目录运行 `python /skills/weekly-skill/repair_example.py` 可得到一套独立的普通照度显示图返修示例，含原件、证据、计划、SVG、PDF、PNG 与检查记录。正式运行只用真实工单。

装置优先处理接口和流向，普通工艺路线优先处理阶段与先后；逐条解释 ports-map.json 中悬空或穿越部件的线路，核对后再导出。

对最终 SVG（含局部修改后的版本）运行 python /skills/weekly-skill/svg_proof.py final.svg /app/work/proof --dpi 300，其中 DPI 替换为工单值。编辑任务再加 --before original.svg，并逐项 --protect 锁定元素ID。实际导出 PDF/PNG、命名元素增删改清单、差异图与变化边界，选择符合合同的成品复制到输出目录。需要 Inkscape 或 CairoSVG 或 PyMuPDF，及 Poppler/Pillow；有字体、滤镜或外链资源时优先用设计时的渲染器，核对实际字形，不能把非空图等同于正确图。


## 运行入口
普通装置有端口清单：ports.py layout.json OUT；路线图：figure.py spec.json OUT。按端口/线段逐条验证，混接、穿件、回流与悬空都要回查来源。
脚本位于本 Skill 目录。读取 WORKFLOW.md 相应段落以获得参数、最小示例、依赖和边界。执行脚本后回读文件；示例程序仅供独立安装检查。

## 在真实案例上的调用顺序

先打开实际工单和 material、纸稿/数据、原图/模板，按照工单确定生成、定点修改或迁移模式。在工作目录给每个任务要求编号，逐条记「要求、预期元素或页、来源、保存路径、检查方法」。把真实输入中的科学名词、条件、单位和例外原样录入。以实际工单字段为准，下面的辅助脚本输入只是内部中间格式；不要让示例数据进入交付物。

将已经核实的论断写成 claims.json 数组。source.file 相对实际输入根目录；JSON 指针如 /results/0/value，CSV record=1 表示第一条数据记录，另给 column；PDF 用实际页码 page，从 1 开始。每项给最小充分 quote。target 指向最终 SVG 的实际 id，或成品 PPTX 的 page 和可选 shape_id；可加 text 逐字检查当前可见标签。效果量需交代比较对象、单位、条件与不确定性，推断关系另行标识。先画出/编辑成品，再运行：

    python /skills/weekly-skill/evidence.py /input /app/work/claims.json EDITABLE /app/work/checked-evidence.json

读 review_ids 修正或明确列入 exceptions。脚本确认定位和原文，推理、图像内容、条件及关系方向要对原材料逐项复核。生成 /app/output/result.json 时，把每项实际映射写入工单要求的 content_map；将成品查看结果（含具体页/区、期望、观察结果及证据文件）填入 compliance_checks。不要只交一个侧文件路径或笼统的“通过”。先保存可独立打开的交付物与诚实部分结果，再补齐次要细节；保留全部原合同字段及类型。
