# Profiling dữ liệu chuyến bay NYC 2013

Tài liệu này mô tả chất lượng và đặc điểm của 5 file CSV trong `data/`. Nó là đầu vào cho các mục 1.5, 2.2–2.4, 8.4 và 11.1–11.2 trong `docs/report_outline.md`.

**Profiling** là việc chạy thống kê trên dữ liệu thô để biết dữ liệu có gì, thiếu gì, sai ở đâu trước khi xây pipeline.

Mọi số liệu dưới đây do `scripts/profiling.py` tính ra. Cách chạy lại có ở Phụ lục A.					

---

## Tóm tắt nhanh

1. **Quy mô:** 336.776 chuyến bay cất cánh từ 3 sân bay New York (EWR, JFK, LGA) trong năm 2013, của 16 hãng, bay tới 105 điểm đến. Cấu trúc file sạch: không có dòng trùng, không có giờ sai định dạng, không có ký tự đặc biệt hay dấu ngoặc kép.
2. **Khóa của bảng chuyến bay:** bộ 7 cột (ngày, hãng, số hiệu chuyến, sân bay đi, giờ cất cánh theo lịch) xác định duy nhất mỗi chuyến. Có thể dùng bộ này làm khóa.
3. **Trạng thái chuyến:** 73,42% đúng giờ, 23,78% trễ, 2,45% bị hủy, 0,35% đã cất cánh nhưng không có dữ liệu đến. Tính trên các chuyến có dữ liệu đến, tỷ lệ đúng giờ là 75,53%.
4. **Độ trễ lệch rất mạnh:** độ trễ đến trung bình là 6,90 phút nhưng trung vị là −5 phút, tức hơn nửa số chuyến đến sớm. Báo cáo nên dùng trung vị và phân vị, không chỉ dùng trung bình.
5. **Thông tin máy bay thiếu nhiều:** 14,87% chuyến không tìm được máy bay trong bảng planes. Phần thiếu tập trung ở hãng MQ (96,20% chuyến của hãng) và AA (68,67%), nên phân tích theo tuổi máy bay sẽ bị lệch về các hãng khác.
6. **Ba loại giờ khác nhau:** giờ cất cánh là giờ New York, giờ đến là giờ địa phương của sân bay đến, còn `time_hour` là giờ UTC. Chia batch theo `year/month/day` (giờ New York), không chia theo `time_hour`.
7. **Weather có lỗ hổng:**
   - thiếu 29 giờ cuối năm;
   - cột gió giật `wind_gust` thiếu 79,56%;
   - có 1 giá trị tốc độ gió 1.048 dặm/giờ, chắc chắn là lỗi.
8. **4 điểm đến không có trong bảng sân bay:** BQN, PSE, SJU, STT, ảnh hưởng 7.602 chuyến (2,26%). Dimension sân bay cần dòng "Unknown" hoặc bổ sung 4 sân bay này.

---

## 1. Tổng quan 5 file

Mục này cho biết mỗi file lớn cỡ nào và có lỗi cấu trúc cơ bản không.

- **Dòng trùng hoàn toàn:** hai dòng giống nhau ở mọi cột.
- **Ký tự ngoài ASCII / dấu ngoặc kép:** ảnh hưởng tới cách cấu hình SSIS đọc file.

| File                 | Nội dung                                             | Số dòng | Số cột | Dòng trùng hoàn toàn | Dòng có ký tự ngoài ASCII | Dòng có dấu ngoặc kép |
| -------------------- | ----------------------------------------------------- | --------- | -------- | ------------------------ | ------------------------------ | -------------------------- |
| `nyc_flights.csv`  | Mỗi dòng là 1 chuyến bay                          | 336.776   | 19       | 0                        | 0                              | 0                          |
| `nyc_weather.csv`  | Mỗi dòng là thời tiết 1 giờ tại 1 sân bay đi | 26.115    | 15       | 0                        | 0                              | 0                          |
| `nyc_planes.csv`   | Mỗi dòng là 1 máy bay                             | 3.322     | 9        | 0                        | 0                              | 0                          |
| `nyc_airports.csv` | Mỗi dòng là 1 sân bay                             | 1.458     | 8        | 0                        | 0                              | 0                          |
| `nyc_airlines.csv` | Mỗi dòng là 1 hãng bay                            | 16        | 2        | 0                        | 0                              | 0                          |

**NA** là ô không có dữ liệu. Trong các file này NA được ghi bằng chữ `NA`. Không file nào có ô rỗng thật sự. Kiểu dữ liệu và khoảng giá trị đầy đủ của từng cột nằm ở Phụ lục B.

> **Điều này nghĩa là gì:** SSIS đọc được file với cấu hình đơn giản (không cần xử lý ngoặc kép hay mã hóa đặc biệt). Tuy nhiên chữ `NA` phải được đổi thành NULL. Nếu không, cột số sẽ báo lỗi chuyển kiểu.

---

## 2. Từ điển cột

Bảng này giải thích ý nghĩa và đơn vị của từng cột, để người chưa biết dataset đọc được các mục sau. Đơn vị lấy theo tài liệu gốc của `nycflights13`. Ví dụ lấy từ dòng thật trong file.

### 2.1 flights

| Cột                         | Ý nghĩa                                                                                     | Đơn vị    | Ví dụ                                        |
| ---------------------------- | --------------------------------------------------------------------------------------------- | ------------ | ---------------------------------------------- |
| `year`, `month`, `day` | Ngày cất cánh theo lịch (giờ New York)                                                   | —           | 2013, 1, 1                                     |
| `dep_time`                 | Giờ cất cánh thực tế, giờ New York, dạng HHMM (giờ-phút viết liền)                 | HHMM         | `517` = 5:17 sáng                           |
| `sched_dep_time`           | Giờ cất cánh theo lịch, giờ New York                                                     | HHMM         | `515` = 5:15 sáng                           |
| `dep_delay`                | Độ trễ cất cánh = thực tế − lịch; số âm là cất cánh sớm                        | phút        | `2`                                          |
| `arr_time`                 | Giờ đến thực tế, **giờ địa phương của sân bay đến** (xem 5.3)             | HHMM         | `830` = 8:30 sáng                           |
| `sched_arr_time`           | Giờ đến theo lịch, giờ địa phương sân bay đến                                     | HHMM         | `819`                                        |
| `arr_delay`                | Độ trễ khi đến; số âm là đến sớm                                                   | phút        | `11`                                         |
| `carrier`                  | Mã hãng bay (2 ký tự)                                                                     | —           | `UA` (United)                                |
| `flight`                   | Số hiệu chuyến                                                                             | —           | `1545`                                       |
| `tailnum`                  | Số đăng ký máy bay (số đuôi), dùng để nối với planes                             | —           | `N14228`                                     |
| `origin`                   | Sân bay đi (mã FAA, mã sân bay của Cục Hàng không Mỹ)                               | —           | `EWR`                                        |
| `dest`                     | Sân bay đến                                                                                | —           | `IAH`                                        |
| `air_time`                 | Thời gian bay trên không                                                                   | phút        | `227`                                        |
| `distance`                 | Khoảng cách giữa hai sân bay                                                              | dặm         | `1400`                                       |
| `hour`, `minute`         | Giờ và phút của `sched_dep_time`, tách riêng                                          | —           | `5`, `15`                                  |
| `time_hour`                | Giờ cất cánh theo lịch, làm tròn xuống đầu giờ, **theo UTC** (giờ quốc tế) | thời điểm | `2013-01-01T10:00:00Z` = 5:00 sáng New York |

### 2.2 weather														

| Cột                                   | Ý nghĩa                                       | Đơn vị     | Ví dụ                  |
| -------------------------------------- | ----------------------------------------------- | ------------- | ------------------------ |
| `origin`                             | Sân bay đo thời tiết (chỉ EWR, JFK, LGA)   | —            | `EWR`                  |
| `year`, `month`, `day`, `hour` | Giờ đo theo giờ New York                     | —            | 2013, 1, 1, 1            |
| `temp`, `dewp`                     | Nhiệt độ, điểm sương                     | độ F        | `39.02`                |
| `humid`                              | Độ ẩm tương đối                          | %             | `59.37`                |
| `wind_dir`                           | Hướng gió                                    | độ (0–360) | `270` (gió tây)      |
| `wind_speed`, `wind_gust`          | Tốc độ gió, tốc độ gió giật            | dặm/giờ     | `10.36`                |
| `precip`                             | Lượng mưa                                    | inch          | `0`                    |
| `pressure`                           | Áp suất mực nước biển                     | millibar      | `1012`                 |
| `visib`                              | Tầm nhìn                                      | dặm          | `10`                   |
| `time_hour`                          | Giờ đo theo UTC; dùng để nối với flights | thời điểm  | `2013-01-01T06:00:00Z` |

### 2.3 planes

| Cột                        | Ý nghĩa                                                          | Đơn vị | Ví dụ                     |
| --------------------------- | ------------------------------------------------------------------ | --------- | --------------------------- |
| `tailnum`                 | Số đăng ký máy bay                                            | —        | `N10156`                  |
| `year`                    | **Năm sản xuất máy bay** (không phải năm chuyến bay) | năm      | `2004`                    |
| `type`                    | Loại máy bay                                                     | —        | `Fixed wing multi engine` |
| `manufacturer`, `model` | Hãng sản xuất, mẫu máy bay                                    | —        | `EMBRAER`, `EMB-145XR`  |
| `engines`, `engine`     | Số động cơ, loại động cơ                                   | —        | `2`, `Turbo-fan`        |
| `seats`                   | Số ghế                                                           | ghế      | `55`                      |
| `speed`                   | Tốc độ bay trung bình                                          | dặm/giờ | thường là NA             |

---

## 3. Khóa định danh của bảng flights

Mục này kiểm tra xem có thể xác định duy nhất mỗi chuyến bay bằng cột nào. **Natural key** là cột hoặc nhóm cột có sẵn trong dữ liệu xác định duy nhất một dòng. Nếu khóa bị trùng, bảng fact sẽ đếm sai số chuyến.

| Khóa thử                                                                                    | Số dòng bị trùng | Duy nhất? |
| --------------------------------------------------------------------------------------------- | -------------------- | ---------- |
| `year, month, day, carrier, flight, origin, sched_dep_time` (khóa đề xuất ở CLAUDE.md) | 0                    | Có        |
| Khóa trên + `dest` / + `tailnum` / + cả hai                                            | 0                    | Có        |
| `carrier, flight, origin, time_hour`                                                        | 0                    | Có        |
| `carrier, flight, time_hour`                                                                | 0                    | Có        |
| `year, month, day, carrier, flight` (bỏ sân bay đi và giờ)                             | 48 dòng, 24 nhóm   | Không     |

> **Điều này nghĩa là gì:** khóa 7 cột trong CLAUDE.md là đúng, không cần thêm `tailnum` hay `dest`. Có 24 cặp chuyến cùng hãng và số hiệu nhưng bay từ hai sân bay đi khác nhau, ở hai giờ khác nhau (48 dòng trùng khi bỏ cả sân bay đi và giờ), nên khóa bắt buộc phải có sân bay đi và giờ cất cánh theo lịch. Nên thêm dbt test `unique` trên bộ 7 cột này.

---

## 4. Trạng thái chuyến bay (mục 1.5 của outline)

Mục này xếp mỗi chuyến vào đúng 1 trong 4 trạng thái theo định nghĩa ở mục 1.5. Mốc 15 phút theo cách tính của Bộ Giao thông Mỹ: đến trễ dưới 15 phút vẫn tính là đúng giờ.

| Trạng thái                                 | Quy tắc                               | Số chuyến | Tỷ lệ trên tổng |
| -------------------------------------------- | -------------------------------------- | ----------- | ------------------- |
| Đúng giờ                                  | `arr_delay` < 15 phút               | 247.246     | 73,42%              |
| Trễ                                         | `arr_delay` ≥ 15 phút              | 80.100      | 23,78%              |
| Cất cánh nhưng không có dữ liệu đến | có `dep_time`, `arr_delay` là NA | 1.175       | 0,35%               |
| Hủy                                         | `dep_time` là NA                    | 8.255       | 2,45%               |

- **Mẫu số của tỷ lệ đúng giờ** (số chuyến có `arr_delay`) là 327.346 chuyến. Trên mẫu số này, tỷ lệ đúng giờ là **75,53%**.
- **Nhóm hủy nhất quán:** cả 8.255 chuyến hủy đều không có `dep_delay`, `arr_time`, `arr_delay`, `air_time`. 5.743 chuyến hủy vẫn có `tailnum`, tức máy bay đã được xếp lịch nhưng chuyến không bay.

### Nhóm "cất cánh nhưng không có dữ liệu đến" (1.175 chuyến)

| Đặc điểm      | Số chuyến | Tỷ lệ trong nhóm |
| ----------------- | ----------- | ------------------- |
| Có `dep_delay` | 1.175       | 100,00%             |
| Có `tailnum`   | 1.175       | 100,00%             |
| Có `arr_time`  | 717         | 61,02%              |
| Có `air_time`  | 0           | 0,00%               |

- **Theo hãng:** nhóm này rải khắp 14 hãng, tỷ lệ trên tổng chuyến của mỗi hãng từ 0,15% (F9) đến 0,66% (9E). Không có hãng nào nổi bật (bảng đầy đủ ở Phụ lục C).
- **Theo tháng:** nhiều nhất tháng 7 (192 chuyến), ít nhất tháng 10 (35 chuyến).

> **Điều này nghĩa là gì:** các chuyến này đã cất cánh nhưng không có thời gian bay. 717 chuyến còn có giờ đến mà vẫn không có độ trễ đến. Mô tả này khớp với chuyến bị chuyển hướng (hạ cánh ở sân bay khác), nhưng **dữ liệu không có cột nào xác nhận điều đó**. Báo cáo nên gọi nhóm này là "không có dữ liệu đến" và ghi là giả định ở mục 11.1, không gọi là "chuyển hướng".

---

## 5. Tính nhất quán của giờ và phân bố độ trễ

Mục này kiểm tra các cột giờ có hợp lệ và khớp nhau không, rồi xem độ trễ phân bố ra sao. Nếu giờ sai thì mọi KPI về độ trễ đều sai.

### 5.1 Định dạng giờ HHMM

| Cột               | Số giá trị | Không hợp lệ (giờ > 24 hoặc phút > 59) | Có giá trị `2400` |
| ------------------ | ------------- | -------------------------------------------- | ---------------------- |
| `dep_time`       | 328.521       | 0                                            | 29                     |
| `sched_dep_time` | 336.776       | 0                                            | 0                      |
| `arr_time`       | 328.063       | 0                                            | 150                    |
| `sched_arr_time` | 336.776       | 0                                            | 0                      |

> **Điều này nghĩa là gì:** không có giờ sai định dạng. Giá trị `2400` nghĩa là đúng nửa đêm (mục 5.2 xác nhận điều này). Khi đổi sang kiểu giờ, `2400` phải thành 00:00 của ngày hôm sau, vì kiểu TIME của SQL Server không nhận 24:00.

### 5.2 `dep_delay` có khớp `dep_time − sched_dep_time` không

| Kết quả so sánh                                               | Số chuyến | Tỷ lệ |
| ---------------------------------------------------------------- | ----------- | ------- |
| Khớp trực tiếp                                                | 327.314     | 99,63%  |
| Khớp khi cộng/trừ 24 giờ (chuyến cất cánh qua nửa đêm) | 1.207       | 0,37%   |
| Không khớp                                                     | 0           | 0,00%   |

- **Cột `hour`/`minute`:** khớp với `sched_dep_time` ở cả 336.776 chuyến.
- **Chuyến có `arr_time` nhỏ hơn `dep_time`:** 10.633 chuyến (3,24% số chuyến có cả hai giá trị).

> **Điều này nghĩa là gì:** nên dùng `dep_delay` có sẵn, không tự tính lại từ giờ. Nếu tự tính bằng phép trừ đơn giản thì 1.207 chuyến qua nửa đêm sẽ ra độ trễ sai khoảng 24 giờ.

### 5.3 `arr_time` là giờ nơi đi hay nơi đến?

Có thể kiểm tra bằng phép so sánh sau: lấy khoảng cách `arr_time − dep_time`, trừ đi thời gian bay `air_time`. Nếu `arr_time` là giờ New York, kết quả chỉ là thời gian lăn bánh, không phụ thuộc điểm đến.

| Múi giờ sân bay đến (so với UTC) | Số chuyến | Trung vị (`arr_time − dep_time`) − `air_time` (phút) |
| -------------------------------------- | ----------- | ------------------------------------------------------------ |
| −5 (giờ miền Đông, như New York) | 186.329     | 27                                                           |
| −6 (miền Trung)                      | 72.133      | −32                                                         |
| −7 (miền núi)                       | 14.771      | −95                                                         |
| −8 (Thái Bình Dương)              | 45.867      | −151                                                        |
| −9 (Alaska)                           | 8           | −216                                                        |
| −10 (Hawaii)                          | 701         | −331                                                        |

> **Điều này nghĩa là gì:** con số giảm khoảng 60 phút với mỗi múi giờ lùi về phía tây. Vậy `arr_time` là **giờ địa phương của sân bay đến**. Muốn tính thời điểm đến chính xác phải dùng múi giờ của sân bay đến (cột `tz`/`tzone` trong airports). 10.633 chuyến có `arr_time < dep_time` là do cả bay qua nửa đêm lẫn chênh múi giờ.

### 5.4 Phân bố độ trễ

- **Phân vị 95 (P95):** 95% số chuyến có độ trễ thấp hơn mức này. P99 tương tự với 99%.
- **Trung vị:** mức ở giữa, một nửa số chuyến thấp hơn, một nửa cao hơn.
- **Ngưỡng IQR trên:** quy tắc phổ biến để đánh dấu outlier (giá trị bất thường). Công thức là phân vị 75 + 1,5 × (phân vị 75 − phân vị 25).

| Chỉ số (phút)                | `dep_delay` (trễ cất cánh) | `arr_delay` (trễ khi đến) |
| ------------------------------- | ------------------------------- | ------------------------------ |
| Số chuyến có giá trị       | 328.521                         | 327.346                        |
| Trung bình                     | 12,64                           | 6,90                           |
| Trung vị                       | −2                             | −5                            |
| P95                             | 88                              | 91                             |
| P99                             | 191                             | 190                            |
| Nhỏ nhất (sớm nhất)         | −43                            | −86                           |
| Lớn nhất                      | 1.301                           | 1.272                          |
| Giá trị âm (sớm hơn lịch) | 183.575 (55,88%)                | 188.933 (57,72%)               |
| Ngưỡng IQR trên              | 35,0                            | 60,5                           |
| Vượt ngưỡng IQR             | 43.212 (13,15%)                 | 27.789 (8,49%)                 |
| ≥ 180 phút (3 giờ)           | 3.945 (1,20%)                   | 3.897 (1,19%)                  |
| ≥ 600 phút (10 giờ)          | 40 (0,01%)                      | 39 (0,01%)                     |

Chuyến trễ nhiều nhất là HA 51 (JFK → HNL) ngày 9/1, cất cánh trễ 1.301 phút và đến trễ 1.272 phút. 5 chuyến trễ nhất đều có `arr_delay` gần bằng `dep_delay`, nên các con số này trông như trễ thật chứ không phải lỗi nhập liệu.

> **Điều này nghĩa là gì:** phân bố lệch phải rất mạnh. Hơn nửa số chuyến đi và đến sớm, nhưng một số ít chuyến trễ hàng giờ kéo trung bình lên. Hệ quả:
>
> - KPI nên báo cáo trung vị và P95 bên cạnh trung bình.
> - Quy tắc IQR đánh dấu tới 13,15% số chuyến là outlier, quá nhiều để coi là lỗi. Mục 8.4 nên dùng ngưỡng cố định (ví dụ ≥ 180 phút) để nhận diện trễ nghiêm trọng, và **giữ lại** các chuyến này thay vì loại bỏ.

---

## 6. Khả năng ghép giữa các bảng

Mục này kiểm tra mỗi chuyến bay có tìm được thông tin tương ứng ở các bảng khác không. Nếu không, phép nối kiểu inner join (chỉ giữ dòng ghép được) sẽ âm thầm làm mất chuyến bay và làm sai mọi tổng số.

| Kiểm tra                                            | Số chuyến | Tỷ lệ trên tổng chuyến | Chi tiết                     |
| ---------------------------------------------------- | ----------- | --------------------------- | ----------------------------- |
| `tailnum` là NA                                   | 2.512       | 0,75%                       | —                            |
| `tailnum` không có trong planes                  | 50.094      | 14,87%                      | 721 số đăng ký khác nhau |
| `dest` không có trong airports                   | 7.602       | 2,26%                       | BQN, PSE, SJU, STT            |
| `origin` không có trong airports                 | 0           | 0,00%                       | —                            |
| `carrier` không có trong airlines                | 0           | 0,00%                       | —                            |
| (`origin`, `time_hour`) không có trong weather | 1.556       | 0,46%                       | 108 giờ khác nhau           |

### Máy bay không có trong planes, theo hãng

| Hãng | Số chuyến không ghép được | Tỷ lệ trên chuyến của hãng |
| ----- | -------------------------------- | -------------------------------- |
| MQ    | 25.395                           | 96,20%                           |
| AA    | 22.474                           | 68,67%                           |
| UA    | 1.007                            | 1,72%                            |
| B6    | 830                              | 1,52%                            |
| FL    | 187                              | 5,74%                            |
| F9    | 47                               | 6,86%                            |
| DL    | 110                              | 0,23%                            |
| US    | 36                               | 0,18%                            |
| WN    | 8                                | 0,07%                            |

Số chuyến tính được tuổi máy bay (ghép được planes và có năm sản xuất) là 278.864 / 336.776 (82,80%).

### Chuyến không ghép được weather

- **Theo sân bay đi:** EWR 642, JFK 546, LGA 368 chuyến.
- **932 chuyến** cất cánh sau giờ cuối cùng có dữ liệu thời tiết (2013-12-30 23:00 UTC, tức 18:00 ngày 30/12 giờ New York).
- **624 chuyến** còn lại rơi vào các giờ bị thiếu rải rác trong năm.

> **Điều này nghĩa là gì:**
>
> - **Tuổi máy bay:** gần như không có dữ liệu cho MQ và thiếu phần lớn của AA. So sánh độ trễ theo tuổi máy bay sẽ thực chất là so sánh giữa các hãng còn lại, nên phải ghi rõ độ phủ.
> - **4 điểm đến thiếu:** BQN, PSE, SJU, STT là các sân bay ở Puerto Rico và quần đảo Virgin thuộc Mỹ. Cần dòng "Unknown" trong dimension sân bay, hoặc bổ sung 4 sân bay này từ nguồn ngoài (nếu bổ sung thì phải ghi nguồn).
> - **Phép nối:** mọi phép nối từ fact sang dimension phải là left join, kèm khóa "Unknown".

---

## 7. weather

Mục này kiểm tra dữ liệu thời tiết có đủ mỗi giờ không và có giá trị vô lý không, vì thời tiết là một yếu tố chính trong phân tích nguyên nhân trễ (mục 9.4).

### 7.1 Giờ bị thiếu

Năm 2013 theo giờ New York có 8.760 giờ.

| Sân bay | Số dòng | Giờ thiếu | Tỷ lệ thiếu | Thiếu ở đầu năm | Thiếu ở cuối năm | Thiếu giữa năm | Đoạn thiếu liên tiếp dài nhất giữa năm |
| -------- | --------- | ----------- | -------------- | -------------------- | -------------------- | ----------------- | ----------------------------------------------- |
| EWR      | 8.703     | 57          | 0,65%          | 1 giờ               | 29 giờ              | 27 giờ           | 5 giờ                                          |
| JFK      | 8.706     | 54          | 0,62%          | 1 giờ               | 29 giờ              | 24 giờ           | 5 giờ                                          |
| LGA      | 8.706     | 54          | 0,62%          | 1 giờ               | 29 giờ              | 24 giờ           | 5 giờ                                          |

Dữ liệu thời tiết bắt đầu lúc 1:00 sáng 1/1 và kết thúc lúc 18:00 ngày 30/12 (giờ New York).

### 7.2 Khóa của bảng weather

- **Theo (`origin`, `time_hour`):** không có dòng trùng. Đây là khóa đúng.
- **Theo giờ New York (`origin`, `year`, `month`, `day`, `hour`):** có 6 dòng trùng, tức 2 dòng mỗi sân bay. Cả 6 đều là **1:00 sáng ngày 3/11/2013**, giờ bị lặp lại khi New York chuyển từ giờ mùa hè về giờ thường.
- **Đối chiếu:** `year/month/day/hour` khớp với `time_hour` đổi sang giờ New York ở cả 26.115 dòng.

> **Điều này nghĩa là gì:** phải nối flights với weather bằng (`origin`, `time_hour`) như CLAUDE.md ghi. Nối bằng giờ New York sẽ nhân đôi chuyến bay ở giờ đổi giờ.

### 7.3 Giá trị thiếu và bất thường

| Cột                       | NA     | % NA             | Nhỏ nhất | Trung vị | P99      | Lớn nhất         |
| -------------------------- | ------ | ---------------- | ---------- | --------- | -------- | ------------------ |
| `temp` (độ F)          | 1      | 0,00%            | 10,94      | 55,40     | 91,04    | 100,04             |
| `humid` (%)              | 1      | 0,00%            | 12,74      | 61,79     | 100,00   | 100,00             |
| `wind_dir` (độ)        | 460    | 1,76%            | 0          | 220       | 360      | 360                |
| `wind_speed` (dặm/giờ) | 4      | 0,02%            | 0          | 10,36     | 26,47    | **1.048,36** |
| `wind_gust` (dặm/giờ)  | 20.778 | **79,56%** | 16,11      | 24,17     | 43,73    | 66,75              |
| `precip` (inch)          | 0      | 0,00%            | 0          | 0         | 0,13     | 1,21               |
| `pressure` (millibar)    | 2.729  | **10,45%** | 983,8      | 1.017,6   | 1.036,32 | 1.042,1            |
| `visib` (dặm)           | 0      | 0,00%            | 0          | 10        | 10       | 10                 |

- **`wind_speed` 1.048,36 dặm/giờ:** chỉ có 1 dòng (EWR, 12/2/2013, 3 giờ sáng). Giá trị lớn tiếp theo là 42,58 dặm/giờ. Đây chắc chắn là lỗi đo hoặc lỗi ghi.
- **Các cột khác:** không có độ ẩm > 100% và không có hướng gió ngoài 0–360 độ.

> **Điều này nghĩa là gì:**
>
> - Từ chối dòng weather có `wind_speed` = 1.048,36 ở dbt (quy tắc R4), ghi vào `meta.dq_reject`; không có chuyến bay nào bị ảnh hưởng vì không có chuyến cất cánh lúc 3 giờ.
> - Không dùng `wind_gust` để phân tích vì thiếu gần 80%.
> - `pressure` thiếu 10,45%: dùng được nhưng phải ghi rõ độ phủ.
> - Các cột `precip`, `visib`, `wind_speed`, `temp` gần như đầy đủ, phù hợp cho mục 9.4.

---

## 8. planes và airlines

Mục này kiểm tra bảng máy bay và bảng hãng bay có đủ để làm dimension không.

**planes** (3.322 máy bay, `tailnum` không trùng):

| Cột                       | NA    | % NA   |
| -------------------------- | ----- | ------ |
| `year` (năm sản xuất) | 70    | 2,11%  |
| `speed`                  | 3.299 | 99,31% |

> **Điều này nghĩa là gì:** bỏ cột `speed` vì gần như rỗng. Đổi tên `year` thành `manufacture_year` để không nhầm với năm chuyến bay.

**airlines** (16 hãng, không trùng): có **cả** `AA` (American Airlines Inc.) và `US` (US Airways Inc.).

> **Điều này nghĩa là gì:** đủ để dùng làm ví dụ SCD (Slowly Changing Dimension, cách lưu thay đổi của thuộc tính dimension theo thời gian) ở mục 4.3. Hai hãng sáp nhập sau năm 2013; nếu dữ liệu mở rộng sang các năm sau thì dimension hãng bay cần SCD Type 2. Bản thân dataset không có thông tin về vụ sáp nhập; đây là kiến thức bên ngoài, cần trích nguồn trong báo cáo.

---

## 9. Chọn đơn vị batch cho Incremental Load

**Incremental Load** là nạp dữ liệu theo từng phần (batch) thay vì nạp lại toàn bộ. Dữ liệu là tĩnh, nên phải mô phỏng các batch theo thời gian. Mục này so sánh các cách chia.

| Cách chia                          | Số batch | Số chuyến mỗi batch                                                                                                                                                         |
| ----------------------------------- | --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Theo tháng                         | 12        | Nhỏ nhất 24.951 (tháng 2), lớn nhất 29.425 (tháng 7), trung bình 28.065                                                                                                 |
| Theo tuần (thứ Hai – Chủ nhật) | 53        | Tuần đủ 7 ngày: nhỏ nhất 6.034, lớn nhất 6.759, trung bình 6.468. Tuần đầu (từ 31/12/2012) chỉ có 5.166 chuyến, tuần cuối (30–31/12) chỉ có 1.744 chuyến |
| Theo ngày                          | 365       | Nhỏ nhất 634, lớn nhất 1.014                                                                                                                                               |

### Giờ New York (`year/month/day`) so với UTC (`time_hour`)

| So sánh                                                             | Số chuyến | Tỷ lệ |
| -------------------------------------------------------------------- | ----------- | ------- |
| `time_hour` đổi sang giờ New York khớp `year/month/day/hour` | 336.776     | 100,00% |
| Ngày theo UTC khác ngày theo giờ New York                        | 38.444      | 11,42%  |
| Tháng theo UTC khác tháng theo giờ New York                      | 1.218       | 0,36%   |
| Năm theo UTC khác năm (rơi sang 2014)                            | 88          | 0,03%   |

> **Điều này nghĩa là gì:**
>
> - **Đề xuất batch theo tháng:** 12 batch có cỡ đều nhau, dễ minh họa trong demo và dễ đối chiếu số dòng. Batch theo tuần bị lệch ở tuần đầu và cuối năm; batch theo ngày quá nhiều batch cho demo.
> - **Watermark** (mốc đánh dấu đã nạp tới đâu) phải dựa trên `year/month/day` (giờ New York). Nếu dựa trên `time_hour` thì 1.218 chuyến sẽ rơi sang tháng khác và 88 chuyến rơi sang năm 2014.

---

## 10. Tổng kết: vấn đề cần xử lý

### 10.1 Ở SSIS (nạp vào staging)

| Vấn đề                                | Cách xử lý đề xuất                                                                             |
| ---------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| NA được ghi bằng chữ `NA`         | Đổi `NA` thành NULL trước khi chuyển kiểu (Derived Column), nếu không cột số sẽ lỗi   |
| `time_hour` dạng chuỗi ISO có `Z` | Nạp vào cột `datetimeoffset` hoặc `datetime2` và ghi rõ là UTC                            |
| Giờ HHMM có giá trị `2400`         | Ở staging giữ nguyên dạng số nguyên; để dbt chuyển đổi                                    |
| Batch cho Incremental Load               | Chia theo tháng dựa trên `year/month` (giờ New York); watermark lưu ở bảng điều khiển    |
| Kiểm tra khi nạp                       | Đối chiếu số dòng với số liệu ở mục 1; kiểm tra khóa 7 cột không trùng sau mỗi batch |

### 10.2 Ở dbt (staging → warehouse)

| Vấn đề                                                            | Cách xử lý đề xuất                                                                                                                      |
| -------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| Trạng thái chuyến                                                 | Tạo cột trạng thái 4 giá trị theo mục 4; test `accepted_values`                                                                      |
| Khóa chuyến bay                                                    | Test `unique` trên khóa 7 cột; tạo khóa thay thế (surrogate key) cho fact                                                             |
| Giờ HHMM, `2400`                                                  | Chuyển sang giờ thật; `2400` thành 00:00 ngày hôm sau                                                                                 |
| `arr_time` là giờ nơi đến                                     | Nếu cần thời điểm đến chính xác, dùng múi giờ của sân bay đến; 4 điểm đến thiếu trong airports thì không có múi giờ |
| `dep_delay`                                                        | Dùng giá trị có sẵn, không tự tính lại                                                                                               |
| `tailnum` không có trong planes (14,87%), `tailnum` NA (0,75%) | Left join, khóa "Unknown" trong dimension máy bay; test `relationships` cho phép giá trị Unknown                                       |
| 4 `dest` không có trong airports                                 | Khóa "Unknown" hoặc bổ sung 4 sân bay (ghi nguồn)                                                                                        |
| Nối weather                                                         | Nối theo (`origin`, `time_hour`), không nối theo giờ New York; 1.556 chuyến không có thời tiết, để NULL                        |
| `wind_speed` = 1.048,36                                            | Từ chối dòng ở dbt, ghi vào `meta.dq_reject`                                                                                                    |
| `wind_gust` (79,56% NA), `planes.speed` (99,31% NA)              | Không đưa vào mô hình phân tích                                                                                                       |
| `planes.year`                                                      | Đổi tên thành `manufacture_year`                                                                                                        |

---

## 11. Điểm trong `report_outline.md` cần điều chỉnh theo số liệu thật

8 điểm dưới đây đã được áp dụng vào `report_outline.md`.

1. **Mục 1.5 (KPI):**
   - Bổ sung mẫu số cụ thể của tỷ lệ đúng giờ (chuyến có `arr_delay`).
   - Ghi rõ KPI độ trễ dùng trung vị và P95 bên cạnh trung bình, vì phân bố lệch mạnh (mục 5.4).
2. **Mục 2.4 (lưu ý thiết kế):**
   - Thêm: `arr_time`/`sched_arr_time` là giờ địa phương nơi đến; giá trị `2400`; khóa weather chỉ đúng với `time_hour` (giờ đổi mùa ngày 3/11 bị lặp).
   - Thay "khóa không khớp" bằng danh sách cụ thể: planes, 4 điểm đến, weather.
3. **Mục 4.3 (Dimensions):**
   - Ví dụ SCD AA/US dùng được, vì cả hai hãng đều có trong airlines.
   - Dimension sân bay cần xử lý 4 điểm đến thiếu.
   - Dimension máy bay cần khóa "Unknown" cho 14,87% chuyến.
4. **Mục 5.3 (Incremental Load):** ghi đơn vị batch là tháng theo giờ New York, kèm lý do ở mục 9.
5. **Mục 8.4 (Outlier):**
   - Đổi cách nhận diện outlier từ quy tắc IQR sang ngưỡng cố định, vì IQR đánh dấu 13,15% số chuyến.
   - Thêm outlier của weather (`wind_speed`).
6. **Mục 9.4 (Diagnostic):**
   - Ghi độ phủ của yếu tố tuổi máy bay (82,80% chuyến) và việc thiếu gần hết MQ, phần lớn AA, nên phải so sánh trong từng hãng.
   - Thêm `pressure` (thiếu 10,45%) vào danh sách cột cần ghi độ phủ.
7. **Mục 11.1 (Giả định):** nhóm 1.175 chuyến "không có dữ liệu đến" có 717 chuyến có giờ đến nhưng không có độ trễ đến và không chuyến nào có thời gian bay. Ghi là giả định, không gọi là chuyển hướng.
8. **Mục 11.2 (Hạn chế):** thay các cụm "thiếu một số giờ quan trắc", "nhiều chuyến không ghép được" bằng số cụ thể. Weather thiếu 29 giờ cuối năm, làm 932 chuyến cuối năm không có dữ liệu thời tiết.

---

## Phụ lục A. Cách chạy lại

```bash
python3 scripts/profiling.py > profiling_output.md
```

- **Đọc file:** script đọc 5 file trong `data/` với `na_values=["NA"]` và `keep_default_na=False`, tức chỉ chữ `NA` được coi là thiếu, các chuỗi khác giữ nguyên. Script không ghi gì vào `data/`.
- **Môi trường đã chạy:** Python 3.13.5, pandas 3.0.2.
- **Kiểm tra dữ liệu không bị sửa:** dùng `md5` để so mã băm trước và sau khi chạy.

## Phụ lục B. Kiểu dữ liệu và khoảng giá trị từng cột

Kiểu dữ liệu là kiểu pandas suy ra sau khi đổi `NA` thành thiếu:

- `int64`: số nguyên;
- `float64`: số thực. Một cột số nguyên có NA sẽ thành số thực, ví dụ `dep_time`;
- `str`: chuỗi;
- `datetime64[UTC]`: thời điểm theo UTC.

Không cột nào có chuỗi rỗng.

**flights**

| Cột           | Kiểu           | NA    | % NA  | Nhỏ nhất       | Lớn nhất       | Số giá trị khác nhau |
| -------------- | --------------- | ----- | ----- | ---------------- | ---------------- | ------------------------ |
| year           | int64           | 0     | 0,00% | 2013             | 2013             | 1                        |
| month          | int64           | 0     | 0,00% | 1                | 12               | 12                       |
| day            | int64           | 0     | 0,00% | 1                | 31               | 31                       |
| dep_time       | float64         | 8.255 | 2,45% | 1                | 2400             | 1.318                    |
| sched_dep_time | int64           | 0     | 0,00% | 106              | 2359             | 1.021                    |
| dep_delay      | float64         | 8.255 | 2,45% | −43             | 1.301            | 527                      |
| arr_time       | float64         | 8.713 | 2,59% | 1                | 2400             | 1.411                    |
| sched_arr_time | int64           | 0     | 0,00% | 1                | 2359             | 1.163                    |
| arr_delay      | float64         | 9.430 | 2,80% | −86             | 1.272            | 577                      |
| carrier        | str             | 0     | 0,00% |                  |                  | 16                       |
| flight         | int64           | 0     | 0,00% | 1                | 8500             | 3.844                    |
| tailnum        | str             | 2.512 | 0,75% |                  |                  | 4.043                    |
| origin         | str             | 0     | 0,00% |                  |                  | 3                        |
| dest           | str             | 0     | 0,00% |                  |                  | 105                      |
| air_time       | float64         | 9.430 | 2,80% | 20               | 695              | 509                      |
| distance       | int64           | 0     | 0,00% | 17               | 4.983            | 214                      |
| hour           | int64           | 0     | 0,00% | 1                | 23               | 20                       |
| minute         | int64           | 0     | 0,00% | 0                | 59               | 60                       |
| time_hour      | datetime64[UTC] | 0     | 0,00% | 2013-01-01 10:00 | 2014-01-01 04:00 | 6.936                    |

**weather**

| Cột       | Kiểu           | NA     | % NA   | Nhỏ nhất       | Lớn nhất       | Số giá trị khác nhau |
| ---------- | --------------- | ------ | ------ | ---------------- | ---------------- | ------------------------ |
| origin     | str             | 0      | 0,00%  |                  |                  | 3                        |
| year       | int64           | 0      | 0,00%  | 2013             | 2013             | 1                        |
| month      | int64           | 0      | 0,00%  | 1                | 12               | 12                       |
| day        | int64           | 0      | 0,00%  | 1                | 31               | 31                       |
| hour       | int64           | 0      | 0,00%  | 0                | 23               | 24                       |
| temp       | float64         | 1      | 0,00%  | 10,94            | 100,04           | 173                      |
| dewp       | float64         | 1      | 0,00%  | −9,94           | 78,08            | 153                      |
| humid      | float64         | 1      | 0,00%  | 12,74            | 100,0            | 2.499                    |
| wind_dir   | float64         | 460    | 1,76%  | 0                | 360              | 37                       |
| wind_speed | float64         | 4      | 0,02%  | 0                | 1.048,36         | 36                       |
| wind_gust  | float64         | 20.778 | 79,56% | 16,11            | 66,75            | 37                       |
| precip     | float64         | 0      | 0,00%  | 0                | 1,21             | 59                       |
| pressure   | float64         | 2.729  | 10,45% | 983,8            | 1.042,1          | 468                      |
| visib      | float64         | 0      | 0,00%  | 0                | 10               | 20                       |
| time_hour  | datetime64[UTC] | 0      | 0,00%  | 2013-01-01 06:00 | 2013-12-30 23:00 | 8.714                    |

**planes**

| Cột         | Kiểu   | NA    | % NA   | Nhỏ nhất | Lớn nhất | Số giá trị khác nhau |
| ------------ | ------- | ----- | ------ | ---------- | ---------- | ------------------------ |
| tailnum      | str     | 0     | 0,00%  |            |            | 3.322                    |
| year         | float64 | 70    | 2,11%  | 1956       | 2013       | 46                       |
| type         | str     | 0     | 0,00%  |            |            | 3                        |
| manufacturer | str     | 0     | 0,00%  |            |            | 35                       |
| model        | str     | 0     | 0,00%  |            |            | 127                      |
| engines      | int64   | 0     | 0,00%  | 1          | 4          | 4                        |
| seats        | int64   | 0     | 0,00%  | 2          | 450        | 48                       |
| speed        | float64 | 3.299 | 99,31% | 90         | 432        | 13                       |
| engine       | str     | 0     | 0,00%  |            |            | 6                        |

**airports** (không cột nào có NA)

| Cột  | Kiểu   | Nhỏ nhất | Lớn nhất | Số giá trị khác nhau |
| ----- | ------- | ---------- | ---------- | ------------------------ |
| faa   | str     |            |            | 1.458                    |
| name  | str     |            |            | 1.440                    |
| lat   | float64 | 19,72      | 72,27      | 1.456                    |
| lon   | float64 | −176,65   | 174,11     | 1.458                    |
| alt   | int64   | −54       | 9.078      | 911                      |
| tz    | int64   | −10       | 8          | 7                        |
| dst   | str     |            |            | 3                        |
| tzone | str     |            |            | 10                       |

**airlines** (không cột nào có NA): `carrier` và `name` đều có 16 giá trị khác nhau.

## Phụ lục C. Nhóm "không có dữ liệu đến" theo hãng và tháng

| Hãng | Số chuyến | Tổng chuyến của hãng | Tỷ lệ |
| ----- | ----------- | ------------------------ | ------- |
| EV    | 248         | 54.173                   | 0,46%   |
| UA    | 197         | 58.665                   | 0,34%   |
| AA    | 146         | 32.729                   | 0,45%   |
| MQ    | 126         | 26.397                   | 0,48%   |
| 9E    | 122         | 18.460                   | 0,66%   |
| B6    | 120         | 54.635                   | 0,22%   |
| DL    | 103         | 48.110                   | 0,21%   |
| US    | 42          | 20.536                   | 0,20%   |
| WN    | 39          | 12.275                   | 0,32%   |
| VX    | 15          | 5.162                    | 0,29%   |
| FL    | 12          | 3.260                    | 0,37%   |
| AS    | 3           | 714                      | 0,42%   |
| YV    | 1           | 601                      | 0,17%   |
| F9    | 1           | 685                      | 0,15%   |

| Tháng      | 1  | 2  | 3  | 4  | 5   | 6   | 7   | 8  | 9   | 10 | 11 | 12 |
| ----------- | -- | -- | -- | -- | --- | --- | --- | -- | --- | -- | -- | -- |
| Số chuyến | 85 | 79 | 71 | 98 | 105 | 159 | 192 | 85 | 112 | 35 | 64 | 90 |

## Phụ lục D. Số chuyến theo tháng

| Tháng      | 1      | 2      | 3      | 4      | 5      | 6      | 7      | 8      | 9      | 10     | 11     | 12     |
| ----------- | ------ | ------ | ------ | ------ | ------ | ------ | ------ | ------ | ------ | ------ | ------ | ------ |
| Số chuyến | 27.004 | 24.951 | 28.834 | 28.330 | 28.796 | 28.243 | 29.425 | 29.327 | 27.574 | 28.889 | 27.268 | 28.135 |
