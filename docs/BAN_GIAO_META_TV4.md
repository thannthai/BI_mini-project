# Bàn giao phần `meta` mở rộng (TV4 → TV1, TV2)

Tài liệu này dành cho TV1 và TV2. Đọc xong bạn biết: có những file nào, mỗi file làm gì, và **bạn phải làm gì với file nào**.

Thiết kế đầy đủ nằm ở `docs/report_outline.md`, mục 5.6 (bám bài giảng lesson 4, slide 88–111).

## 1. Trạng thái hiện tại

- TV4 đã viết và chạy thử 3 file SQL trong `sql/`: **17**, **18**, **21**.
- Đã chạy hai lần liên tiếp trên một container SQL Server (Azure SQL Edge) với database mới: cả hai lần **19/19 phép kiểm tra PASS**, và lần hai không sinh dòng trùng.
- **Chưa chạy** trên SQL Server thật và chưa chạy trên database có dữ liệu thật của TV1 (watermark, log). Đó là việc đầu tiên của TV1 (mục 4).
- Chưa làm: file 19 (danh mục bảng/cột `ds_table`, `ds_column`) và file 20 (`data_mapping`). Hai bảng này đang rỗng. Đây là phần mô tả cho báo cáo, **không chặn** việc của TV1 và TV2.

## 2. Các file và ý nghĩa

| File | Làm gì | Khi nào chạy |
|---|---|---|
| `sql/17_meta_extension_ddl.sql` | Tạo **9 bảng mới** trong schema `meta`, và thêm **3 cột** vào `meta.event_log`. Không đổi tên hay xóa gì của TV1. | Lần đầu và mỗi khi dựng lại database |
| `sql/18_meta_seed.sql` | Nạp dữ liệu khởi tạo: 5 quy tắc R1–R5 vào `dq_rule`, 9 tham số vào `business_rule`, các danh mục `ds_*`, 4 mã `event_type` mới (khóa 10–13). | Ngay sau 17 |
| `sql/21_check_meta_extension.sql` | Kiểm tra 17 và 18: in PASS/FAIL cho 19 phép kiểm tra. Các thử nghiệm ghi chạy trong giao dịch rồi rollback nên không để lại dòng nào. | Sau 17 và 18; chạy lại bất cứ lúc nào |

Cả ba chạy lại được nhiều lần (idempotent). Thứ tự: `01` (của TV1) → `17` → `18` → `21`. Chạy `17` yêu cầu `meta` của TV1 đã có sẵn.

Nếu mở bằng SSMS mà chữ tiếng Việt bị lỗi, mở file với bảng mã **UTF-8** (File → Open → nút mũi tên cạnh Open → Open With → chọn UTF-8).

## 3. Các bảng mới dùng để làm gì

| Bảng | Ý nghĩa | Ai dùng |
|---|---|---|
| `dq_rule` | Danh sách quy tắc chất lượng R1–R5: loại (E lỗi / W cảnh báo), hành động (R từ chối / A cho qua / F sửa), ngưỡng, hiệu lực. Là **cấu hình**: đổi quy tắc bằng cách sửa dòng, không sửa code. | TV1, TV2 đọc |
| `dq_reject` | Chứa các dòng **bị từ chối** (ví dụ dòng weather có gió 1.048 mph), kèm `rule_key`. Staging vẫn giữ đủ dòng; dòng này chỉ không vào `dw`. | TV2 ghi |
| `business_rule` | Tham số nghiệp vụ: ngưỡng trễ 15 phút, nhóm tuổi máy bay, ngưỡng mưa/gió/tầm nhìn... Đổi giá trị bằng một dòng mới (`valid_from`/`valid_to`). | TV2 đọc (dbt); TV3 và TV4 tham khảo |
| `event_log` (đã có) + 3 cột mới | `rule_key` (sự kiện này thuộc quy tắc nào), `event_category` (ETL / DQ / mart / manual), `duration_ms`. Cả ba **cho phép NULL** nên code ghi log cũ không bị vỡ. | TV1, TV2 ghi |
| `event_type` (đã có) + 4 mã | 10 `DQ_RULE_RUN`, 11 `DQ_REJECT`, 12 `DBT_MODEL`, 13 `DBT_TEST` | TV1, TV2 dùng |
| `ds_*`, `data_mapping` | Mô tả "bảng nào có cột nào" và "cột `dw` lấy từ cột nguồn nào". Chỉ là tài liệu, pipeline chạy không cần. Hiện rỗng. | Báo cáo (TV4 nạp sau) |

Quy tắc đang có trong `dq_rule` (`rule_key` do database tự sinh, **luôn tra theo `rule_code`**, đừng ghi cứng số):

| rule_code | Nội dung | Hành động |
|---|---|---|
| R1 | Cột khóa không NULL | R (từ chối) |
| R2 | Khóa không trùng | R |
| R3 | Phạm vi giá trị (tháng, ngày, HHMM, độ ẩm, hướng gió) | A (cho qua, cảnh báo) |
| R4 | `wind_speed` > 200 dặm/giờ; `target_table`=`staging.weather`, `threshold`=`200` | R (demo từ chối) |
| R5 | Tham chiếu thiếu (tailnum, dest, weather) | A (demo cảnh báo) |

Quy ước chung khi tra quy tắc còn hiệu lực: `WHERE rule_code = 'R4' AND valid_to IS NULL`.

## 4. TV1 làm gì

| Việc | Mức | Nếu bỏ qua thì sao |
|---|---|---|
| 1. Chạy lại 17, 18, 21 trên database của TV1 | **Bắt buộc** | Không biết có làm hỏng watermark và log cũ không; chưa thể coi là đã bàn giao |
| 2. Gắn `rule_key` vào `usp_quality_audit` | **Nên làm** | Pipeline vẫn chạy, nhưng không chứng minh được "luật nào gây ra dòng log nào" khi demo |
| 3. Điền `event_category`, `duration_ms` khi ghi log SSIS | Tùy chọn | Cột để trống, không lỗi |
| 4. `batch_control`, `ingest_error` | **TV4 đã chốt: giữ nguyên** | Không cần làm gì thêm; chỉ cần ghi vào báo cáo mục 5.6 |

**Việc 1 (bắt buộc) – Chạy 17, 18, 21 trên bản restore database của TV1, rồi trên database chung.**
Mục đích: chắc chắn không làm mất dữ liệu đang có. File 21 có hai phép kiểm tra liên quan: `meta.status` còn đủ 3 trạng thái, và các luồng INCREMENTAL không mất watermark (`lset`). Kết quả mong đợi: toàn PASS. Báo TV4 nếu có FAIL hoặc lỗi.

**Việc 2 (nên làm) – Gắn `rule_key` vào `meta.usp_quality_audit` (`sql/12_quality_audit_v2.sql`).**
Hiện thủ tục ghi mỗi quy tắc một dòng vào `event_log` nhưng chưa có `rule_key` và `event_category`. Sửa câu `INSERT INTO meta.event_log` để thêm hai cột đó. Phác thảo (chưa chạy, TV1 điều chỉnh cho khớp):

```sql
INSERT INTO meta.event_log(run_id, package_key, event_type_key, status_key,
                           event_category, rule_key, message)
SELECT @RunId, @PackageKey, 4, 2,
       'DQ', dr.rule_key,
       ( ...phần JSON message hiện có... )
FROM (SELECT DISTINCT rule_code FROM @Q) r
LEFT JOIN meta.dq_rule dr ON dr.rule_code = r.rule_code AND dr.valid_to IS NULL;
```

`LEFT JOIN` vì các dòng P1/P2 (kiểm tra bổ sung) không có trong `dq_rule`, nên `rule_key` của chúng là NULL, như vậy là đúng.
Tùy chọn: các `CASE` cứng `rule_type` và `dw_action` trong thủ tục có thể đọc từ `dq_rule` thay vì viết cứng.

**Việc 3 (tùy chọn) – Khi ghi log SSIS, điền thêm `event_category` = `'ETL'`** (và `duration_ms` nếu tiện). Không bắt buộc vì cột cho phép NULL.

**Việc 4 (đã chốt, TV1 không phải làm gì) – `batch_control` và `ingest_error`.** Hai bảng TV1 tự thêm, không có trong thiết kế ban đầu. TV4 chốt **giữ nguyên cả hai** và ghi chúng là bảng mở rộng trong báo cáo mục 5.6:
- `meta.batch_control`: bảng điều khiển 12 batch theo tháng (khoảng ngày, số dòng weather và flights dự kiến), dùng cho Incremental Load.
- `meta.ingest_error`: lỗi chuyển đổi lúc nạp (mức thao tác). Khác `dq_reject`, bảng chứa dòng bị từ chối do vi phạm quy tắc chất lượng ở dbt.
Hai bảng này không chồng chéo với các bảng mới nên không cần đổi gì ở file 17 và 18. Nếu TV1 muốn đổi, báo TV4.

**Kiểm tra xong việc 2:** chạy `usp_quality_audit` rồi truy vấn `SELECT rule_key, event_category, message FROM meta.event_log WHERE event_category = 'DQ'`; các dòng R1–R5 phải có `rule_key`.

## 5. TV2 làm gì

Mình đã đọc `nyc_flights_dbt/models/`. Hiện có ba chỗ liên quan:

| Chỗ | Hiện trạng | Cần đổi |
|---|---|---|
| `models/staging/stg_weather.sql` (dòng 39–40) | Lọc `WHERE wind_speed IS NULL OR wind_speed <= 200`: dòng sai bị loại âm thầm, **không ghi lại ở đâu** | Ghi dòng bị loại vào `meta.dq_reject` (việc 1) |
| `stg_weather.sql`, `stg_flights.sql`, `dim_plane.sql` | Ngưỡng viết cứng: `visib <= 3`, `wind_speed >= 20.7`, `arr_delay >= 15`, `age_in_2013 < 5` | Đọc từ `meta.business_rule` (việc 2) |
| Audit dbt | Chưa ghi gì vào `meta.event_log` | Việc 3 |

**Việc 1 – Từ chối R4 và ghi `dq_reject`.**
Dòng weather có `wind_speed` > ngưỡng của R4 không vào `dw`, nhưng phải được ghi lại. Quy ước ghi:
- `table_name` = `'weather'`
- `row_key` = `origin|time_hour UTC`, ví dụ `EWR|2013-02-12T08:00:00Z`
- `row_content` = nội dung dòng (JSON)
- `run_id` = mã lần chạy của dbt

**`dq_reject` có ràng buộc UNIQUE (`rule_key`, `table_name`, `row_key`)**: chạy lại dbt mà chèn trùng sẽ lỗi, nên **chỉ chèn dòng chưa có**. Phác thảo (chưa chạy):

```sql
INSERT INTO meta.dq_reject(rule_key, table_name, row_key, row_content, run_id)
SELECT r.rule_key, 'weather',
       CONCAT(w.origin, '|', CONVERT(VARCHAR(19), w.time_hour, 126), 'Z'),
       (SELECT w.* FOR JSON PATH, WITHOUT_ARRAY_WRAPPER),
       @run_id
FROM staging.weather w
JOIN meta.dq_rule r ON r.rule_code = 'R4' AND r.valid_to IS NULL
WHERE w.wind_speed > CAST(r.threshold AS FLOAT)
  AND NOT EXISTS (SELECT 1 FROM meta.dq_reject d
                  WHERE d.rule_key = r.rule_key AND d.table_name = 'weather'
                    AND d.row_key = CONCAT(w.origin, '|', CONVERT(VARCHAR(19), w.time_hour, 126), 'Z'));
```

Kết quả mong đợi trên dữ liệu thật: **1 dòng** (EWR, 12/02/2013, `wind_speed` = 1.048,36). Đối chiếu số dòng: staging weather 26.115 = `dw` 26.114 + 1 dòng bị từ chối (chưa tính dòng Unknown).

**Việc 2 – Đọc `business_rule` thay vì viết cứng.**

| Tên tham số | Giá trị | Thay cho |
|---|---|---|
| `late_threshold_min` | 15 | `arr_delay >= 15` |
| `low_visib_max_mi` | 3 | `visib <= 3` |
| `strong_wind_min_mph` | 20.7 | `wind_speed >= 20.7` |
| `rain_precip_gt` | 0 | `precip > 0` |
| `plane_age_young_max_years` / `plane_age_old_min_years` | 5 / 15 | nhóm tuổi `< 5`, `>= 15` |

`rule_value` là **chuỗi**, nên ép kiểu khi đọc. Điều kiện chọn dòng còn hiệu lực: `valid_to IS NULL`. Đây là lý do để giảng viên đổi ngưỡng được bằng một dòng; nếu thiếu thời gian, có thể giữ ngưỡng cứng tạm thời, nhưng khi đó báo cáo không được viết là "đọc từ `business_rule`". Hai tham số `min_flights_per_group`, `anomaly_*_pct` dành cho Power BI và AI, không cần dbt đọc.

**Việc 3 – Ghi audit dbt vào `meta.event_log`** (hook `on-run-end`, thiết kế ở `report_outline.md` mục 5.6):
- Mỗi model: `event_type_key` = 12, `event_category` = `'mart'`.
- Mỗi test: `event_type_key` = 13.
- Sự kiện từ chối R4: `event_type_key` = 11, `event_category` = `'DQ'`, `rule_key` của R4, `rows_rejected` = số dòng bị loại.
- `package_key` lấy từ `meta.package` có `package_name = 'dbt_nyc_flights'` (đã đăng ký ở `sql/15`); `status_key` = 2 (SUCCEEDED) hoặc 3 (FAILED).

**Việc 4 – Xác nhận với TV4 phần `data_mapping`** khi TV4 làm file 20: TV4 cần bạn kiểm tra cột `dw` nào lấy từ cột staging nào.

**Kiểm tra xong:** `SELECT * FROM meta.dq_reject` ra đúng 1 dòng R4; chạy lại `dbt run` vẫn 1 dòng (không trùng); `meta.event_log` có các dòng mới với `event_category` đúng.

## 6. Chuyện cần hai bạn xác nhận

1. **Tên khóa:** theo quy ước TV1 (`<bảng>_key`), không dùng `key` như outline.
2. **R1, R2, R3 để `target_table` = NULL** vì áp cho nhiều bảng; phạm vi nằm trong `description`.
3. **`dq_reject` có UNIQUE** như trên: TV2 chấp nhận ghi kiểu "chèn nếu chưa có"?
4. **`risk_level` của R1–R5** (5, 5, 2, 3, 1) là đề xuất, chưa ai duyệt.

Nếu thấy lỗi hoặc cần đổi cấu trúc bảng, báo TV4 trước khi sửa file 17, để các file 17, 18, 21 luôn khớp nhau.
