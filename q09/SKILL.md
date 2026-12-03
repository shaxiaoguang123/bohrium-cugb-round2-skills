---
name: presentation-template-transfer
description: 在指定的真实演示模板中迁移论文内容并验证母版布局、可编辑性及渲染。
---
# 学术 PPT 模板与格式适配

从真实目标模板开始生成，先比较页面比例、layout/master/theme、槽位与锁定区域。为每个源对象指定迁移位置或写出省略依据，检查科学单位、上下标、系列数据、图片裁剪、页脚及讲者备注。

**先选对目标页。** 依工单逐页标注角色、源页、页数、目标模板母版和对应样例页。模板若将色带、徽标、结果页图号栏、保密文字或页脚直接画在样例页，使用 transfer.py 的 prototype 模式原位填充真实对象；只在装饰完全由布局/母版绘制时才从空布局新增。不要为清除样例文字删除包含真实设计的整页。多母版应以 slides.py 盘点得到的 master、layout 和布局名三者核对，不能只看布局索引。

**少量样例需要复用或重排时**，按 WORKFLOW.md 的 assemble_from 示例逐页组装。每次从未填充的原页开始，沿用母版、本页标识与图层，按输出顺序改静态页码。保留清单逐个审查，避免把模板的演示数据当作固定装饰。整册打开后查看每页真实 PDF，核对图号、两轴、单位、比较尺度、脚注和原稿备注。只改已有页且应保留其他页时继续使用原位模式。

1. 读取 /input/case.json、task.md、材料和实际 workorder，必要时以 case_brief.py 导出字段与文件清单。核对目标、生成/编辑模式、需保留的原件、文件名和 output_contract。实际文件优先于标签。工作副本放 /app/work。
2. transfer.py 在目标布局中重建原生文字/表格/图表、内嵌工作簿及图片；保留普通外链、行内语义格式和原裁剪范围。特殊图表、内部跳页、动态域等如需人工迁移，显式记录目标页和复核办法。template_audit.py 检查真实继承链，不能凭相似配色判定套版成功。
3. 对容易溢出的标题、正文或结论，在映射的 fit 中列出最小可读字号、必须保留的数值/单位/范围及经证据核准的备选文案。transfer.py 先渲染原文；仅在真实输出显示槽内不完整或字号低于阈值时才使用备选，整册再导出，未通过则返回具体页和对象。保留原全文到演讲备注，另附每轮观察与改写依据的 .fit.json。不能核准短写时换目标布局或请求作者确认。
4. 按工单提供的 starting-deck 或 target-template 制作原生可编辑 presentation.pptx。用 deck_proof.py 真实导出 PDF 与逐页 PNG；编辑时配合 --before 和 --locked。对照原稿/模板审查每张页的字体、图像裁切、轴、页脚、越界、备注与锁定页。
5. 对每个主要结论页记录 source_file、具体页段/记录/字段、条件、科学判断、最终对象或页号。evidence.py 可核对引文定位；仍须对照原材料判断科学结论是否成立。记录逐项变更、例外和未完成项。
6. 将可编辑源文件、真实导出和案例要求的材料放在 /app/output。按原 case_id 和 output_contract 的原字段/类型撰写 result-draft.json，content_map 写实际对应关系，compliance_checks 写检查方法和观察结果，exceptions 写边界。运行 `python /skills/weekly-skill/verify.py /input/case.json /app/output --draft /app/work/result-draft.json`。全部技术检查通过后原子写入 result.json；未完成时保留诚实的部分交付。不要用计划、占位图或分数自评代替文件。

脚本参数、依赖、真实运行步骤和最小示例见 WORKFLOW.md。按当前任务只选择需要的工具；python /skills/weekly-skill/example.py 在临时目录执行合成正反例，供安装者独立复核。
