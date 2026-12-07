# Bàn giao Power BI cho TV4

Ngày bàn giao 07/12/2026. Bản Import đã publish vào workspace riêng **NYC Flights BI - Nhóm 2**. Report mở được trên Service và semantic model hiển thị quyền **Read, Build** cho tài khoản TV4 đã được nhóm chỉ định. Kiểm thử REST API bằng tài khoản TV4 đang chờ thực hiện.

## Tài nguyên

- [Workspace nhóm](https://app.powerbi.com/groups/e7908aa6-5395-4e17-b8d5-acaaf2e4c7c7/list)
- [Report NYC_Flights_TV3_Snapshot](https://app.powerbi.com/groups/e7908aa6-5395-4e17-b8d5-acaaf2e4c7c7/reports/f167d87e-ef84-4185-9796-2fab45b11a8f)
- [Semantic model NYC_Flights_TV3_Snapshot](https://app.powerbi.com/groups/e7908aa6-5395-4e17-b8d5-acaaf2e4c7c7/datasets/b85123da-a390-447f-a5f6-afe16153a0b7/details)
- [PBIX mở offline](../powerbi/dashboard_design/NYC_Flights_TV3_Snapshot.pbix) và [hướng dẫn Power BI Desktop](BAN_GIAO_TV3.md)

Dataset ID là `b85123da-a390-447f-a5f6-afe16153a0b7`. Đây là snapshot dữ liệu NYC Flights 2013 dùng cho tích hợp thử. Refresh SQL định kỳ trên Service cần cấu hình nguồn và gateway riêng. Kiểm tra lại dataset ID khi publish thành một semantic model mới.

## TV4 kiểm thử khi có thể đăng nhập

1. Đăng nhập bằng tài khoản đã được cấp quyền. Mở link semantic model để kiểm tra truy cập.
2. Dùng ứng dụng Microsoft Entra được tổ chức cho phép. Với đăng nhập delegated, yêu cầu quyền Power BI Service `Dataset.Read.All` và đăng nhập bằng chính tài khoản TV4. Nếu quyền ứng dụng cần admin consent hoặc tenant chưa bật **Semantic Model Execute Queries REST API**, gửi quản trị viên thông tin lỗi và tên model. Không chia sẻ access token.
3. Gửi request dưới đây bằng công cụ HTTP được nhóm dùng. Đưa token vào header cục bộ, giữ bên ngoài Git và log.

```http
POST https://api.powerbi.com/v1.0/myorg/datasets/b85123da-a390-447f-a5f6-afe16153a0b7/executeQueries
Authorization: Bearer <POWER_BI_ACCESS_TOKEN>
Content-Type: application/json
```

```json
{
  "queries": [
    {
      "query": "EVALUATE ROW(\"TotalFlights\", [Total Flights], \"OnTimeRate\", [On-Time Rate], \"CancellationRate\", [Cancellation Rate])"
    }
  ],
  "serializerSettings": { "includeNulls": true }
}
```

4. Yêu cầu HTTP 200, phản hồi không có lỗi truy vấn và có đúng một dòng trong `results[0].tables[0].rows`. Các trường tạo bởi `ROW` có tên `[TotalFlights]`, `[OnTimeRate]` và `[CancellationRate]`. Kỳ vọng **336.776**, **0,7553** và **0,0245** khi làm tròn tỷ lệ đến bốn chữ số thập phân. Report hiển thị **337K**, **75,53%** và **2,45%**. Lưu thời điểm, mã HTTP và số đã đối chiếu để nghiệm thu.
5. Khi tích hợp AI, truyền số đã truy vấn cùng phạm vi, đơn vị và thời điểm snapshot. Tỷ lệ đúng giờ dùng mẫu số chuyến có dữ liệu đến. Tỷ lệ hủy dùng tổng chuyến. Định dạng phần trăm sau khi nhận số thập phân và giữ nguyên giá trị gốc để đối chiếu.

HTTP 401 cần kiểm tra hạn token và token có dành cho Power BI hay không. HTTP 403 cần kiểm tra danh tính, quyền delegated, **Read + Build** và thiết lập tenant. HTTP 400 cần xem nội dung lỗi DAX và tên measure. [Microsoft Learn về Execute Queries](https://learn.microsoft.com/rest/api/power-bi/datasets/execute-queries)

## Trong lúc chờ nghiệm thu API

TV4 có thể tiếp tục phát triển AI với nguồn SQL `dw` theo phương án dự phòng của nhóm. Đối chiếu KPI với SQL độc lập của TV2, ghi rõ nguồn đang dùng trong kết quả demo và trong mục 3.2, 10.1 của báo cáo nếu dùng phương án này khi nghiệm thu. Report Power BI vẫn demo được với dữ liệu Import đã publish. Chỉ đánh dấu luồng AI → Power BI đạt sau khi tài khoản TV4 gọi API thành công và số khớp.
