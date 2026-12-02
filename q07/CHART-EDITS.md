# 原生图表的键控勘误
先确认电子表格中真正对应的类别键、系列名、单位和来源；先保存原稿。用已有入口执行：

    python /skills/weekly-skill/native_data.py starting-deck.pptx order.json corrected.pptx

仅修改指定观测时使用下例。CSV 表头假设为 sample,old_mV,confirmed_mV；行序不影响结果：

    [{"page":2,"shape_id":5,"expect_name":"Chart 4","mode":"patch_values",
      "csv":"amendments.csv","category":"sample","series":[
        {"label":"Observed","old_field":"old_mV","field":"confirmed_mV"}]}]

对完整同类别同系列的数据刷新，保留原 refresh + expected_series 接口；按原图稳定类别/系列顺序写入，不随 CSV 行顺序或系列配置顺序重排。需要增加、删除或重排类别/系列时，使用明确的重新构图方案，勿伪装成原位勘误。每处修改在 *.data-map.json 列出原系列、类别、来源数据记录（首条记录为 1）、原工作表/单元格、旧值和新值。最终检查图表标注、讲者备注、正文论断与修正后的值是否一致。

支持自包含的标准分类柱/条/折线图，数值单元格必须为直接数值；先查系列名、类目名、数值缓存是否与工作簿相符。出现同名类别/系列、外部工作簿、公式值、复杂图表、误差线、趋势线或自定义标签时，保留原稿并另行处理。实现原位修改图表缓存和内嵌 XLSX 单元格 <v>，未改工作表/样式/其他文件保留原字节，其他引用目标值的旁表公式保留原公式、可能需要在电子表格中重算。依赖 python-pptx、lxml、openpyxl；用 deck_diff.py 与 deck_proof.py 检查成品及受保护页。
