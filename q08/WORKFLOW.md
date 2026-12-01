## 缩时、换听众后的讲稿
若工单允许替换讲者备注，运行 python /skills/weekly-skill/adapt_talk.py actual.pptx cues.json OUT。先在原页备注中提取必须保留的内容写进 cues。输入含 audience、total_seconds、qa_seconds、qa（见 rehearse.py 格式）、pages；每页以实际 title 锁定，另给 takeaway、transition 和 cues。cue 示意 {"id":"baseline","text":"解释对照条件。","source":"表2与方法段","seconds":15,"required":true,"audiences":["同行"],"priority":3,"requires":[]}。计时应来自试讲或诚实估算，包含过渡时间。核心 cue 及其前提优先保留，余量按受众匹配和优先级选取。核心内容超时会要求重写。输出 talk.pptx 原生备注、完整取舍及 timing.json；再跑 rehearse.py 做逐页预演。剩余秒数可留作停顿，记录原因。

先写听众在散场时应能回答的一个问题，标明已有知识、必须解释的术语、时长与问答安排。设计开场问题→证据缺口→方法选择→关键结果→局限和下一步，证据弱时降低结论强度。每页记录一条 takeaway、证据锚点、讲解顺序、过渡句与秒数。累计时长超过上限时把推导或次要结果移入备份页，保留核心证据。问答至少覆盖方法选择、样本/对照、替代解释和外推边界，回答附页号、来源及未知项。交付可编辑演示稿并额外输出可单独排练的讲稿与时间表，按总时长复算。

## 执行与回读
先读 /input/case.json、task.md、material.json、artifacts/slide-workorder.json 和实际论文、starting-deck.pptx、target-template.pptx。逐条记录交付名、编辑/新建/迁移模式、总页数、锁定页、要求保留的图和模板限制。在 /app/work 复制输入。先按页记录角色、论断、最短证据及页段/图号、讲解时间与备注；数字、误差和措辞须和论文一致。
使用本目录 slides.py（Python 3.10+、python-pptx 1.0+）检查真实母版布局与 shape ID：python /skills/weekly-skill/slides.py input.pptx > inventory.json。局部编辑用 starting deck；生成或移植从真实目标模板开始，逐页选其 layout/placeholder，清点样例页是否应保留。示意：单页稿原 text run 为 “Draft” 时，可建 {"edits":[{"page":1,"shape_id":2,"old":"Draft","new":"Results"}],"total":1} 并运行 python /skills/weekly-skill/slides.py input.pptx plan.json /app/output/presentation.pptx。若文本横跨多个 run，按 XML/段落定位逐个修改，保留样式。可用 append 数组指定 layout 序号、slots（占位符 idx 到文本）、notes、pictures（file/x/y/width，单位英寸）。原生表格/图表用 python-pptx 的 add_table/add_chart 或修改原图表数据，图片只用于真实图像；依据需求自定义代码。保留图号、出处、图注，禁止虚构实验图。记录各页实际改动和未能确认处。
运行 soffice -env:UserInstallation=file:///tmp/weekly-slide-profile --headless --convert-to pdf --outdir /app/output /app/output/presentation.pptx，并用 pdftoppm -scale-to 1000 -png 实际导出的PDF /app/work/page。检查每一页的图文边界、字号、裁剪、字体替换和页数；有误回到源文件修复重导。重新打开 PPTX 核验文字、图表、备注、母版继承和未改页。交付原生文件、实际 PDF、按 workorder 要求的页计划/论断来源/时间/变更清单及 /app/output/result.json，保留 case_id 和原 output_contract 全字段，标明真实产物路径及部分完成原因。

最后以实际工作单列出的文件名运行 python /skills/weekly-skill/verify.py /input/case.json /app/output 可编辑文件 导出文件。对于列表形式 output_contract，逐一填写每个根字段，例如 editable_source、export_artifact、content_map、compliance_checks、exceptions。content_map 逐元素/逐页指明 source locator、真实值及变换；compliance_checks 记录实际检查对象、判定与观察，exceptions 指明不可核验项及影响。验证器只检查字段和容器，另须打开预览核对内容与输出约定。

排练时用 python /skills/weekly-skill/rehearse.py /app/output/presentation.pptx timing.json /app/work/rehearsal。timing.json 示例为 {"total_seconds":120,"qa_seconds":30,"slides":[{"page":1,"seconds":90,"takeaway":"实际结论","source":"实际论文位置"}],"qa":[{"page":1,"question":"限制条件是什么？","answer":"按证据作答","source":"原文限制段"}]}。多页的非末页另写 transition。脚本从成品 PPTX 读取备注，用实际页数核对逐页计划、累计时间、问答出处，输出带起止时间的讲者稿与偏差。根据 time-audit.json 调整并复算；讲者实测语速与计划秒数分别记录。

独立复核：运行 python /skills/weekly-skill/example.py。它在临时目录实际构造合成输入、执行上述专项工具、检查正确产物和错误输入；不会使用正式案例或改动输入文档。

答辩材料须能从问题跳回成品页和原材料。python /skills/weekly-skill/qa_cards.py /input talk.pptx cards.json /app/work/cards。每张卡含 id、topic、question、answer、limit（具体适用条件或尚未证明处）、page、page_text（最终页可见短语）、source（见 evidence.py）。用“为什么采用此方法”“对照是否可比”“能否外推”等真实听众问题代替重复摘要。先用结构化证据抽查，再逐句确认回答的主语、对照和结论强度；无可信来源的数字不得进入问答或讲者备注。

核对原稿/模板的实际改动：python /skills/weekly-skill/deck_diff.py input.pptx final.pptx changes.json --locked 1 3（只填真实锁定页；新建稿不设锁）。输出逐页 shape ID、几何、前后文字/表格、原生图表 XML 与工作簿内容指纹、图片、版式和备注差异。按索引比较；有重排或迁移须另做旧页到新页语义映射。先读差异再撰写实际修改理由，配合 deck_proof.py 的真实渲染轮廓逐项核实。单纯对比 slide XML 无法发现单独保存在工作簿里的变化。

工单提供了真实录音计时/试讲记录时，把对应页的 measured_seconds 写入 timing.json。rehearse.py 保留“计划/实测/差额”三列，区分某一页讲超与整场超时；没计时的页列入 missing_measurements，不用缺页推算实测总长。若总时长相同但结果页超时，依据 overrun_pages 在对应页压缩过渡语、将次要细节移到备份页，保留关键证据和答疑预算。无实测输入时只交计划，另说明演讲者如何试讲校准。
没有试讲数据也可检查听众是否跟得上：顶层 audience_knows 填题面支持的先验知识，各页 introduces/ requires_concepts 标注首次解释与后续依赖。按实际页序生成 concept_sequence；先用后讲时前移定义或在当页补一句，再重排讲述。相同术语使用同一键，不把字面出现等同于已经解释。

### 从源材料反查成品
使用 python /skills/weekly-skill/evidence.py /input claims.json EDITABLE checked.json。每条含 id、source={file,quote,定位} 与 target。来源 JSON 用 pointer（如 /results/0/value），CSV 用 record（表头后第一条为 1）和 column，PDF 用实际物理 page。SVG 的 target 给实际元素 id，PPTX 给从 1 起的 page 和可选 shape_id；可加 text 核对实际可见短语。数字片段匹配要求完整数值，不能把 4 从 40、−4、4.09 或 1e4 中截出当成证据。不同合法单位与舍入须在映射另写原值、变换与显示值。核对 review_ids 后，再判断证据能否支持主张；不要用逐字匹配代替科学判断。

### 固定页数内的现场问答
只有工单给出可用的备份页和导航位置时，才给已经核实的卡片加 navigation。例如 {"backup_page":6,"expected_title":"备用页","body_slot":1,"open":{"shape_id":7,"text":"查看依据"},"return":{"shape_id":4,"text":"回到结论"}}。open、return 应是现有的独立文本控件，不能覆盖已有动作。运行 qa_cards.py 原参数并追加 --linked-deck presentation.pptx --locked 1 3。工具复用实际备份页及空正文槽，写入问题、回答、边界与证据，保留原备注并附出处；为结果页与备份页建立 PowerPoint 内部的双向跳转。总页数保持，受保护页、旧标题不符、正文非空、证据错位均中止生成演示稿。分开统计主讲时间与备份问答时间。若未获准改页，仍交付原有独立讲义。

### 独立重算显示在成品上的比较数值
在 evidence.py 的一条 claim 中可另加 calculation。例：observed 行 15 mV，reference 行 12 mV，相对变化为 (15−12)/12=25%，不是以 15 为分母的 20%。每个操作数都必须定位到真实的标量，并指明原单位。对长表以 where 核验行的条件；若原表有单位列，加 unit_column。JSON 可用 pointer 与 unit_pointer。示意：
```json
{"operation":"relative_percent","value":{"file":"signal.csv","record":2,"column":"response","where":{"group":"observed"},"unit":"mV","unit_column":"unit"},"reference":{"file":"signal.csv","record":1,"column":"response","where":{"group":"reference"},"unit":"mV","unit_column":"unit"},"places":1,"label_template":"Signal change: {value}%"}
```
用 target.id 或 target.page + target.shape_id 锁定真正承载这句话的对象。脚本从源值按十进制重算、按指定小数位四舍五入，然后核对该对象的实际文字。operation 可选 difference（目标减参照）、ratio、relative_percent、relative_decrease_percent（以参照为分母的降幅）或 percentage_points（两率均以百分数输入）。依照来源指定分母、单位、成对条件与舍入规则；转换单位时另存换算依据。目标文字和操作数不匹配、参照为零或单位不一致时，review_ids 会给出需复核的论断。该核查不替代统计显著性和因果解释。

### 同一份材料面对不同听众
新研究者需要先认识对象与指标；评审若熟悉背景，也可在工单允许时从主要结果开场。先逐页列明它承担的叙事功能、来源、takeaway、requires_concepts 和 introduces。让每位听众真正能理解下一页，才将作者选择的 delivery_order（原页号排列，如 [1,3,2,4]）交给 adapt_talk.py。pages 与 qa[].page 均按原稿编号；fixed_positions 列明必须保持原位置的页。脚本改变原生放映页序，保留实际幻灯片部件、已有图表和具名跳转，重新输出来源页到演讲页及 slide_id 的映射、现场问答页号与备注。时间预算与 Q&A 保持独立。已有备注应在 cues 中保留重要条件，过渡句需要按新相邻关系编写；重新朗读并检查正文内手写的页号、目录和相对跳转。“背景页压后”若导致证据结果早于必要定义，会拒绝写出成品。工单未授权换序时保持现有页序。

格式依据：Microsoft [Move a slide to a new position](https://learn.microsoft.com/en-us/office/open-xml/presentation/how-to-move-a-slide-to-a-new-position-in-a-presentation)。
改写或删减讲稿、改变页序后，旧试讲用时记在 source_rehearsal_seconds，不能作为新脚本的实测时间；完成新版试讲后再填 measured_seconds。
