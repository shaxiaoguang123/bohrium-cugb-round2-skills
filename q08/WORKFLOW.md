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

原生稿含隐藏答辩页时，运行 `python /skills/weekly-skill/deck_proof.py talk.pptx proof --show-pdf`。主输出 talk.pdf 包含所有物理页，以供审阅及核验备份证据；talk-show.pdf 依放映顺序展示可见页。render-audit.json 记录两种 PDF 各页对应的原生物理页。按工单交付相应版本，验证完整 PPTX 时将全册审阅版作为对应的 PDF，台上讲解预算只计可见主线。导出使用 LibreOffice 的 ExportHiddenSlides 选项。
两份 PDF 都列在 export_artifact 时，给 verify.py 追加 `--show-pdf proof/talk-show.pdf`（相对于输出目录），分别按可见页数和全册页数核验。

### 为一次具体决策重排主讲与备用页

仅在工单允许改变顺序、可见性及备注时启用 narrative_route。如工单锁定顺序，继续原有逐页 cue 路径。先读真实调查、对照、样本与范围，将受众需要做的决策写成一句话。把关键限制贴在其限定结论的**同一可见页**，首先安排听众理解比较所需的最短铺垫；熟悉方法的组会可以提前讲现象，再展示重现实验条件。把需要追问才用的细节放入备用页；留给问答的秒数单独计算。

运行 `python /skills/weekly-skill/route_example.py /app/work/route-demo`（给新的路径）。脚本生成明确标注的合成来源 study.json、原生初稿和可直接修改的 cues.json，按正常入口生成主讲稿，并检查硬时限反例。正式案例用实际研究材料替换示意输入；编号和数值必须重读。运行命令：

```bash
python /skills/weekly-skill/adapt_talk.py draft.pptx cues.json build
python /skills/weekly-skill/rehearse.py build/talk.pptx build/timing.json build/rehearsal
```

pages 仍按初稿的物理顺序给出，每行增加该实际页面的唯一 key。title 核对初稿真实标题。每个工作单 audience 选择 narrative_route.profiles 中的一项；该项的 goal 写清听众决策，main、backup 的 key 合计覆盖全部原页，各 reasons 给出上台或备查的**具体理由**。must_speak 指定必须在台上讲到的结果或限制页；locked 是须同时维持物理位置、可见性与备注的 key。audience_knows、页级 introduces / requires_concepts 使用同一组术语，符合听众真实先验。bridges 以出发页 key 为键，为每个非末页指定 to、实际要说的话 text 及 seconds。每页 cues 包含 id、text、seconds、required、source；核心讲解、概念前提与跨页过渡先计费，余量再分配给受众关心的可选内容。

主讲与备用页继续使用原始页面、母版、原生图表及媒体。输出 choices.json 记录原页到新页、理由、cue 及来源，timing.json 仅安排主讲页；备用页不占台上预算。Q&A 的 page 填**初稿**物理页，backup_key 指向保留的答辩依据。如原稿提供导航控件，可加 navigation，如 `{"open":{"shape_id":6,"text":"查看对照"},"return":{"shape_id":5,"text":"返回结论"}}`，按两页各自的真实控件填 ID。工具把页号重映射至最终页序，写入并核对原生跳转。已有自定义放映或章节结构的稿件应由实际编辑流程迁移并复核。

通过 claim_bindings 把来源定位到**保存后**的原生对象。完整正例见 route_example.py；每项含唯一 id、role、page_key、shape_id 或 shape_name、source。role=result 是需保留的主张；role=limit 通过 qualifies 绑定对应结果，notes_text 可进一步核验讲稿中的限制；role=defense 可用 via={page_key,shape_id} 核实从结果页真的能跳到备份证据。source 可引用真实 PDF 物理页、CSV 数据行或 JSON 指针，格式沿用 evidence.py。在允许的改写中选可逐字回读的短语或用 calculation 重算数值。用成品 PPTX 与源材料复核 claim-route.json；不同对象中各出现一个关键词不能代替同一条件的科学判断。

余量是可用缓冲。只有演讲者对**该版**逐页试讲后，才传入 rehearsal_observation，其 script_sha256 取自该版 timing.json，source 指向实际计时记录，seconds_by_key 保存已计时主讲页的秒数；缺页仅报告已测量的单页。来源稿、听众、顺序、讲词或时间安排变化会使旧记录标为待重测。照相、导出 PDF、读取讲稿或估算语速均不能填充实测字段。
若在 PowerPoint 中又手改了已生成的 talk.pptx，旧 timing.json 的文件指纹会与成稿不同。把实际修改合回原稿或工作单，重新生成该版讲者稿和计时记录。
