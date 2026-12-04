# NYC Flights dbt

Project đọc năm bảng `staging` của TV1 và dựng Data Warehouse trong `dw` của database được chọn trong profile SQL Server. Mỗi dòng `fact_flight` là một chuyến bay được xếp lịch. Fact dùng `MERGE` theo tháng New York và hỗ trợ Full Refresh. `mart_day_features` là đầu vào data mining Q9.

- [Cài đặt và chạy Full Refresh, Incremental, audit](../HUONG_DAN_CHAY_THU_DBT_TV2.md)
- [Nghiệm thu và thay đổi cần bàn giao](../TV2_Tong_hop_tien_do_dbt_Data_Warehouse_Audit.md)
