## 从源稿真实迁入目标母版
先对两个 PPTX 运行 slides.py 盘点。python /skills/weekly-skill/transfer.py starting.pptx target-template.pptx mapping.json adapted.pptx。mapping 示例 {"total":1,"remove_examples":["Example"],"pages":[{"source_page":1,"layout":1,"map":[{"shape":2,"slot":0},{"shape":3,"slot":1}],"omit":{}}]}。样例页要删除时提供目标模板全部样例页的准确标题；否则保留。源页每个 shape 必须有去向，故意省略需按 ID 给理由。文字按段落层级继承目标槽位，表格保留合并格，具备独立内嵌工作簿的图表保留原生 chart XML（轴刻度、误差线、系列与图例）及整份工作簿，并重绑目标包关系，图像等比适配，讲者备注迁移。图表额外格式、富文本上下标、分组、OLE 和复杂源稿须专项核对；尤其检查数据标签、对数轴及跨页编号。用实际 PDF 核对审计中每个槽位，补回原材料有依据的语义格式。

分别读取源稿与目标模板，记录尺寸比例、字体主题、布局名、占位符 idx、页脚和品牌锁定区。建立源页角色到目标 layout 的映射，封面/章节/比较/结论分别选择。用目标模板作母体，把文本、图表数据、图片与讲者备注写入目标占位符；主题色与字体尽量继承。宽高比变化时等比缩放图片，重排原生图表，避免全页拉伸或截图贴页。复制表格/图表时验证数据仍可编辑，引用的 media、chart、notes、layout 关系有效。对每页列模板偏差、原因和受影响 shape，逐张核验页脚、标题对齐、裁切与字体替换。

## 执行与回读
先读 /input/case.json、task.md、material.json、artifacts/slide-workorder.json 和实际论文、starting-deck.pptx、target-template.pptx。逐条记录交付名、编辑/新建/迁移模式、总页数、锁定页、要求保留的图和模板限制。在 /app/work 复制输入。先按页记录角色、论断、最短证据及页段/图号、讲解时间与备注；数字、误差和措辞须和论文一致。
使用本目录 slides.py（Python 3.10+、python-pptx 1.0+）检查真实母版布局与 shape ID：python /skills/weekly-skill/slides.py input.pptx > inventory.json。局部编辑用 starting deck；生成或移植从真实目标模板开始，逐页选其 layout/placeholder，清点样例页是否应保留。示意：单页稿原 text run 为 “Draft” 时，可建 {"edits":[{"page":1,"shape_id":2,"old":"Draft","new":"Results"}],"total":1} 并运行 python /skills/weekly-skill/slides.py input.pptx plan.json /app/output/presentation.pptx。若文本横跨多个 run，按 XML/段落定位逐个修改，保留样式。可用 append 数组指定 layout 序号、slots（占位符 idx 到文本）、notes、pictures（file/x/y/width，单位英寸）。原生表格/图表用 python-pptx 的 add_table/add_chart 或修改原图表数据，图片只用于真实图像；依据需求自定义代码。保留图号、出处、图注，禁止虚构实验图。记录各页实际改动和未能确认处。
运行 soffice -env:UserInstallation=file:///tmp/weekly-slide-profile --headless --convert-to pdf --outdir /app/output /app/output/presentation.pptx，并用 pdftoppm -scale-to 1000 -png 实际导出的PDF /app/work/page。检查每一页的图文边界、字号、裁剪、字体替换和页数；有误回到源文件修复重导。重新打开 PPTX 核验文字、图表、备注、母版继承和未改页。交付原生文件、实际 PDF、按 workorder 要求的页计划/论断来源/时间/变更清单及 /app/output/result.json，保留 case_id 和原 output_contract 全字段，标明真实产物路径及部分完成原因。

最后以实际工作单列出的文件名运行 python /skills/weekly-skill/verify.py /input/case.json /app/output 可编辑文件 导出文件。对于列表形式 output_contract，逐一填写每个根字段，例如 editable_source、export_artifact、content_map、compliance_checks、exceptions。content_map 逐元素/逐页指明 source locator、真实值及变换；compliance_checks 记录实际检查对象、判定与观察，exceptions 指明不可核验项及影响。验证器只检查字段和容器，另须打开预览核对内容与输出约定。

独立复核：运行 python /skills/weekly-skill/example.py。它在临时目录实际构造合成输入、执行上述专项工具、检查正确产物和错误输入；不会使用正式案例或改动输入文档。

使用 python /skills/weekly-skill/template_audit.py target-template.pptx adapted.pptx expected-layouts.json lineage.json。按成品页序提供 [{"layout":"真实模板布局名","required_placeholders":[0]}]。工具沿每页真实 layout→master→theme 关系，比较原模板相应 XML 和实际占位符。故意替换成图表的槽不要列为必须仍存在的 placeholder，改用 mapping.json 的原生图表 ID 验证。名称相同但母版不同的页面会被标记，若模板内有组织方允许的例外须注明来源并渲染核实。

核对原稿/模板的实际改动：python /skills/weekly-skill/deck_diff.py input.pptx final.pptx changes.json --locked 1 3（只填真实锁定页；新建稿不设锁）。输出逐页 shape ID、几何、前后文字/表格、原生图表 XML 与工作簿内容指纹、图片、版式和备注差异。按索引比较；有重排或迁移须另做旧页到新页语义映射。先读差异再撰写实际修改理由，配合 deck_proof.py 的真实渲染轮廓逐项核实。单纯对比 slide XML 无法发现单独保存在工作簿里的变化。

迁移正文/表格时继承目标字号与字体，同时保留 run 级上下标、斜体、粗体、删除线、显式软换行与普通外部超链接，并据目标包重新绑定关系。原生图像按已有显示比例和四边 crop 迁移，避免把被裁掉的论文图注重新露出或误裁刻度。源稿的相对跳页动作、动态域和旋转图片应按页映射单独处理，不能悄悄降级为普通文本。回读成品，逐项检查负指数、化学计量下标和所有特殊单位。

### 从源材料反查成品
使用 python /skills/weekly-skill/evidence.py /input claims.json EDITABLE checked.json。每条含 id、source={file,quote,定位} 与 target。来源 JSON 用 pointer（如 /results/0/value），CSV 用 record（表头后第一条为 1）和 column，PDF 用实际物理 page。SVG 的 target 给实际元素 id，PPTX 给从 1 起的 page 和可选 shape_id；可加 text 核对实际可见短语。数字片段匹配要求完整数值，不能把 4 从 40、−4、4.09 或 1e4 中截出当成证据。不同合法单位与舍入须在映射另写原值、变换与显示值。核对 review_ids 后，再判断证据能否支持主张；不要用逐字匹配代替科学判断。

### 保留正文与备份页导航
源稿中的图形按钮或文字 run 可链接到同一演示稿的具体页。transfer.py 使用源幻灯片部件到目标页的真实对应关系，完成所有页迁移后再逐条重建关系，因而可处理前向引用、保留模板封面以及工单指定的新页序。实际跳转目的地逐条写入 mapping.json。若被引用页遭省略或在目标中复制多次，工具拒绝保存不确定的跳转；由作者明确应保留哪一目标后再拆分处理。相对“下页”、自定义放映、悬停和动态动作单独复核。PDF 预览不能证明放映按钮正确，须回读原生 PPTX 的跳转关系。

### 独立重算显示在成品上的比较数值
在 evidence.py 的一条 claim 中可另加 calculation。例：observed 行 15 mV，reference 行 12 mV，相对变化为 (15−12)/12=25%，不是以 15 为分母的 20%。每个操作数都必须定位到真实的标量，并指明原单位。对长表以 where 核验行的条件；若原表有单位列，加 unit_column。JSON 可用 pointer 与 unit_pointer。示意：
```json
{"operation":"relative_percent","value":{"file":"signal.csv","record":2,"column":"response","where":{"group":"observed"},"unit":"mV","unit_column":"unit"},"reference":{"file":"signal.csv","record":1,"column":"response","where":{"group":"reference"},"unit":"mV","unit_column":"unit"},"places":1,"label_template":"Signal change: {value}%"}
```
用 target.id 或 target.page + target.shape_id 锁定真正承载这句话的对象。脚本从源值按十进制重算、按指定小数位四舍五入，然后核对该对象的实际文字。operation 可选 difference（目标减参照）、ratio、relative_percent、relative_decrease_percent（以参照为分母的降幅）或 percentage_points（两率均以百分数输入）。依照来源指定分母、单位、成对条件与舍入规则；转换单位时另存换算依据。目标文字和操作数不匹配、参照为零或单位不一致时，review_ids 会给出需复核的论断。该核查不替代统计显著性和因果解释。

### 迁移可编辑方法路线图和示意图
对由多个原生形状、文本框、连接器、内嵌图片或子组组成的科研组图，将最外组的 shape ID 映射到一个目标 slot。transfer.py 将整个组按可用宽高等比居中，保留其内部坐标、层叠顺序、箭头、标签和图片裁剪，给所有内部对象分配目标页唯一 ID，并将组内连接器端点重绑。mapping.json 可按 source_to_target_ids 追查每个对象。先检查源图的全组边界；外部对象上的箭头、链接、内嵌图表或 SmartArt 跨部件关系要拆开明确映射。渲染后按原图逐端核对箭头方向、图例及标签，必要时增大目标槽或换真实布局。源图内部显式样式保留；依赖主题的颜色随目标模板解析，语义色需回读检查。

实现依据：Microsoft Open XML SDK [TransformGroup](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.drawing.transformgroup?view=openxml-3.0.1)。
