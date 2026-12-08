# Bàn giao phiên làm việc: phần AI và `meta` của TV4

> **Cập nhật 08/12/2026:** phần nguồn dữ liệu bên dưới (đọc SQL từ `dw`) đã lỗi thời. AI nay đọc số liệu qua Power BI `executeQueries` (mẫu DAX T1–T8, T10; đã xóa T9 và toàn bộ mẫu SQL, `db.py`, `query_builder.py`; bản sao lưu trước khi xóa: `Business Intelligence/ai_sao_luu_truoc_khi_bo_SQL_2026-12-08.tar.gz`). Xem `ai/README.md` và `docs/PHAM_VI_AI_POWERBI.md`.

Dùng để mở phiên Claude Code mới mà không mất ngữ cảnh. Cuối phiên trước (18/11/2026): **369 test xanh**, app chạy được trên Chrome thật. **Chưa commit** phần AI.

## 1. Bối cảnh
- **Dự án:** BI mini project (nhóm 4 người, sinh viên). Dữ liệu NYC flights 2013. Luồng: CSV → SSIS → `staging` → dbt → `dw` (SQL Server) → Power BI + AI (Gemini).
- **Người dùng là TV4:** thiết kế bảng `meta` mở rộng và làm **phần AI**. TV1 = SSIS/staging/meta tối thiểu, TV2 = dbt/dw, TV3 = EDA/Power BI.
- **Thư mục:** `/Users/thaichithanh/Documents/Business Intelligence/mini_project`. Máy Mac (Apple Silicon). Đọc `CLAUDE.md` đầu phiên (quy ước: trả lời và viết chú thích tiếng Việt; tên biến/bảng/cột tiếng Anh; không sửa `data/`; số trong báo cáo phải đến từ code/truy vấn; đề xuất kế hoạch rồi mới tạo code).
- **Đề (mục 3.5):** dùng LLM để tóm tắt KPI, giải thích biến động, kết quả bám số đã tính và kiểm chứng được; hỏi đáp là khuyến khích; cách tích hợp tự chọn (app Python riêng là hợp lệ, không cần nhúng Power BI).

## 2. Hạ tầng trên máy của TV4
- **Docker:** container `sqlserver-dev` (Azure SQL Edge 15.0 ARM64, cổng 1433). Bật: `docker start sqlserver-dev`. Mật khẩu SA lấy từ `docker inspect sqlserver-dev` (biến môi trường của container); không ghi vào repo.
- **Database trong container:**
  - `NYCFlightsBI`: `meta` (TV1 + phần TV4 đã chạy sql/17, 18, 21) và `staging`/`dw` **rỗng**.
  - `NYCFlightsBI_dw`: `dw` **đã nạp đủ** từ CSV TV2 xuất (8 bảng, `fact_flight` 336.776 dòng, 2 view sân bay do `sql/13` tạo). Nạp bằng `scripts/load_dw_csv.py` (đọc `~/Downloads/SQL_Export/dw.<bảng>.csv`).
  - `BI_Source`, `BI_DDS`, `CNTT_GiaoVu_Source`: của việc khác, **không đụng**.
- **File `.bak` của TV2 không dùng được** (SQL Server 2022 vs Azure SQL Edge 2019, lại tách 2 media). Bản sao còn ở `/var/opt/mssql/backup/NYCFlightsBI_tv2.bak` trong container (có thể xóa).
- **Tài khoản chỉ đọc `ai_reader`:** `SELECT` trên schema `dw` của `NYCFlightsBI_dw` và trên `meta.business_rule` của `NYCFlightsBI`.
- **Python:** `.venv` (Python 3.13): `pymssql`, `google-genai`, `python-dotenv`, `streamlit`, `pytest`. **Không dùng `pyodbc`/ODBC**: driver Microsoft lỗi OpenSSL trên máy này (Homebrew `openssl` trỏ OpenSSL 4). Command Line Tools đã cài sau khi lên macOS 26.7.3.
- **`.env`** (gitignored, không in ra): `GEMINI_API_KEY`, `LLM_PROVIDER=gemini`, `LLM_MODEL=gemini-3.5-flash-lite`, `LLM_FALLBACK_MODEL=gemini-3.5-flash,gemini-2.5-flash`, `SQL_SERVER`, `SQL_DATABASE=NYCFlightsBI_dw`, `SQL_META_DATABASE=NYCFlightsBI`, `SQL_READONLY_USER/PASSWORD`. **`.env` luôn thắng biến môi trường** (đã sửa vì terminal từng `source .env` giữ giá trị cũ).
- **Lưu ý API key:** key đầu tiên từng lộ trong ảnh chụp màn hình; đã khuyên thu hồi và tạo lại, chưa rõ bạn đã làm chưa.

## 3. Các lệnh hay dùng
```bash
docker start sqlserver-dev
cd "/Users/thaichithanh/Documents/Business Intelligence/mini_project"
.venv/bin/python -m pytest ai/tests -q                    # 369 test (một số cần SQL Server, tự bỏ qua nếu không có)
.venv/bin/streamlit run ai/app.py                          # chạy app (Ctrl+C rồi chạy lại để đọc .env mới)
.venv/bin/python -m ai.evaluate tong-hop                   # bảng các vòng đánh giá
.venv/bin/python -m ai.evaluate chay --model gemini-3.5-flash-lite --gioi-han 200   # chạy tiếp bộ đánh giá
SQL_PASSWORD=... .venv/bin/python scripts/load_dw_csv.py --csv-dir ~/Downloads/SQL_Export   # nạp lại dw
```
Chạy SQL bằng `sqlcmd` (Homebrew, bản Go): `sqlcmd -S localhost,1433 -U sa -P "$SA_PW" -C -i file.sql`.

## 4. Phần `meta` (đã commit `e3cb86f`)
- `sql/17_meta_extension_ddl.sql` (9 bảng mới + 3 cột `event_log`), `sql/18_meta_seed.sql` (R1–R5, 9 `business_rule`, danh mục `ds_*`, `event_type` 10–13), `sql/21_check_meta_extension.sql` (19 phép kiểm tra, đã PASS hai lần trên container). Tài liệu bàn giao: `docs/BAN_GIAO_META_TV4.md`.
- **Chưa làm:** `sql/19` (nạp `ds_table`, `ds_column`), `sql/20` (`data_mapping`; phần staging→dw cần TV2 xác nhận), ERD, bảng mô tả cột cho mục 5.6.
- **Chờ TV1/TV2:** TV1 chạy lại 17/18/21 trên database của họ (bắt buộc) và gắn `rule_key` vào `usp_quality_audit`; TV2 ghi `dq_reject` cho R4, đọc `business_rule` thay ngưỡng cứng, ghi audit dbt. Bốn điểm cần xác nhận (tên khóa `<bảng>_key`, `target_table` NULL cho R1–R3, UNIQUE của `dq_reject`, `risk_level`). **Chưa `git push`.**
- **Đã nói với TV2 (soạn ghi chú):** hai view `dim_origin_airport`/`dim_dest_airport` mới ở `sql/13`, chưa là model dbt.

## 5. Phần AI: thiết kế
**Nguyên tắc: "code tính, LLM kể".** SQL/Python tính mọi con số; Gemini chỉ diễn đạt facts và hiểu câu hỏi tự do. Gemini không viết SQL.

Luồng: `router` (luật từ khóa trước, Gemini khi không chắc) → kiểm tra tham số theo danh sách cho phép → `templates` T1–T8 hoặc `query_builder` T9 (SQL chỉ đọc) → `facts` (kèm chuỗi `hien_thi` kiểu Việt, mẫu số, caveat) + `insights` (nhận xét do code tính) → `llm.generate()` → `verify` → `app.py`.

| File trong `ai/` | Việc |
|---|---|
| `config.py` | Đọc `.env` (che khóa); `cac_model` = model chính + dự phòng |
| `db.py` | `pymssql` chỉ đọc, chặn từ khóa ghi |
| `thresholds.py` | Ngưỡng từ `meta.business_rule`; mặc định nếu không đọc được (ghi rõ nguồn) |
| `facts.py`, `insights.py` | Facts (kind `metric`/`context`/`insight`; đơn vị `ratio`, `pp`, `times`…); nhận xét: cực trị, chênh lệch, gấp bao nhiêu lần, yếu tố nổi bật, tương quan |
| `templates.py` | T1 KPI cả năm, T2 theo tháng, T3 hãng theo sân bay, T4 theo giờ/buổi, T5 điểm đến trễ cao nhất, T6 thời tiết, T7 tuổi máy bay, T8 ngày bất thường |
| `query_builder.py` | T9: LLM chỉ điền bản mô tả `{measure, group_by (≤2), filter, sort, limit}`; code kiểm tra whitelist rồi dựng SQL tham số hóa; chiều vừa nhóm vừa lọc thì lọc thắng |
| `router.py` | Luật + ngữ cảnh hội thoại ("Còn LGA thì sao?"); chiều thông tin ngoài phạm vi mẫu thì chuyển Gemini; T3 thiếu sân bay hỏi Gemini trước rồi mới hỏi lại; từ chối câu tương lai/năm khác 2013/dữ liệu không có |
| `llm.py` | `generate()`: cache theo hash(model+system+prompt+schema), thử lại 429/5xx, nhiều model dự phòng, 404/403 thì bỏ qua model, bộ đếm lượt/ngày, chế độ phát lại. Bắt buộc API `v1beta` |
| `answer.py`, `prompts/*.txt` | Prompt: `system_vi`, `tom_tat`, `giai_thich`, `hoi_dap`, `dinh_tuyen` |
| `verify.py` | V1 số (hiểu `1.234,5` và `75.53%`; làm tròn hợp lệ; mẫu số của fact đã dẫn; chênh lệch âm nêu bằng "thấp hơn"), V2 mã/ngày lạ, V3 từ chỉ nguyên nhân (phủ định "không chứng minh nguyên nhân (gây ra)" hợp lệ), V4 caveat, V5 câu có số không dẫn fact, V6 từ chối đúng, V7 so sánh mạnh ("nhất", "gấp", "vượt trội") phải dẫn fact nhận xét |
| `pipeline.py` | `xu_ly()`: các bước thật (`dinh_tuyen`, `truy_van`, `viet`, `kiem_chung`) có thời gian đo |
| `app.py` | Streamlit: khung chat, 2 nút bấm, câu gợi ý, tiến trình thật, chữ chạy dần (chỉ hiệu ứng), bảng kiểm chứng, facts, SQL, phát lại cache. **`st.chat_input` phải gọi sau khi vẽ lịch sử** (đã sửa lỗi ô nhập nổi giữa trang, đã kiểm tra bằng Chrome) |
| `evaluate.py` + `eval/` | Bộ đánh giá 10.6 (mục 6) |

**Quirk cần nhớ:**
- Đổi **prompt hệ thống** làm mất cache của **mọi** câu (khóa cache gồm system). Đổi prompt riêng một loại chỉ ảnh hưởng loại đó.
- `dim_date.day_of_week` đánh số kiểu ISO (1 = thứ Hai … 7 = Chủ nhật); mình từng gán nhầm 1 = Chủ nhật.
- Model hay viết "75.53%" (dấu chấm) và bọc số trong dấu ngoặc kép; verify nhận cả hai kiểu, prompt dặn không bọc.
- Test giao diện luôn bật chế độ phát lại để không gọi Gemini thật.

## 6. Kết quả đánh giá (`ai/eval/TONG_HOP.md`, đọc từ file kết quả đã lưu)
| Vòng | Câu | Đạt | Số AI nêu khớp facts | Số chuẩn xuất hiện |
|---|---:|---:|---:|---:|
| Bộ chính, vòng 1 (trước khi sửa) | 35 | **25 (71,4%)** | 164/171 | 38/41 |
| Bộ chính, sau khi sửa | 35 | 35 | 172/172 | 40/40 |
| Tập giữ lại, trước khi sửa | 15 | **8 (53,3%)** | 49/51 | 10/15 |
| Tập giữ lại, sau khi sửa | 15 | 15 | 67/67 | 15/15 |

- **Dùng 71,4% và 53,3% làm số trung thực**; hai dòng "sau khi sửa" lạc quan (sửa theo đúng các lỗi vừa thấy). Tập giữ lại đã hết giá trị "chưa từng thấy".
- Định tuyến chỉ bằng luật đúng 26/33 câu (bộ chính), có Gemini 33/33; Gemini cứu các câu kết hợp nhiều chiều. Không có câu nào có số bịa; câu bẫy bị từ chối đúng 6/6 (bộ chính).
- **Lỗi nghiêm trọng nhất tìm được (H03):** "Điểm đến nào ít bị trễ nhất?" từng bị gửi sang T5 (trễ nhiều nhất) rồi Gemini trả lời ngược chiều. Số đúng nhưng kết luận sai và `verify` không bắt được (bằng chứng cho giới hạn "chỉ kiểm số").
- Số chuẩn (gold) tính **độc lập bằng pandas** từ `data/*.csv`. Kết quả từng câu: `ai/eval/ket_qua/<thư mục>/<id>.json`; báo cáo: `BAO_CAO_VONG1.md`, `BAO_CAO_DANH_GIA.md`, `BAO_CAO_GIU_LAI_TRUOC_SUA.md`, `BAO_CAO_GIU_LAI.md`.
- **Giới hạn phải nêu trong báo cáo:** mỗi câu chạy một lần (chưa đo độ lặp lại); cỡ mẫu nhỏ; chưa đọc kiểm tay; ngữ nghĩa câu (như "mức đi cùng nhau vừa phải") không được kiểm.

## 7. Gemini và quota
- Gói miễn phí, project `bi-flights-nyc`, "Free level". Đã biết: `gemini-2.5-flash` 5 RPM, 20 RPD; `gemini-2.5-flash-lite` **không còn dùng được** (404). Model chính hiện tại `gemini-3.5-flash-lite` (nhanh: 2–3 giây so với 7–40 giây của 2.5 flash); bộ đánh giá đã chạy trên 100+ lượt trong ngày mà không bị chặn.
- Bộ đếm cục bộ mặc định 20 lượt/ngày/model là **ước lượng không đúng với model 3.5**; làm app nghĩ model chính "hết lượt". Ý tưởng chưa làm: biến `LLM_GIOI_HAN_NGAY` trong `.env` (CLI `--gioi-han` đã có cho bộ đánh giá).
- Bộ đánh giá chạy **một model cố định**, không dùng dự phòng, dừng khi hết lượt và chạy tiếp được.

## 8. Trạng thái git
- Commit gần nhất: `e3cb86f feat(meta): ...`.
- **Chưa commit:** `ai/` (gồm `ai/eval/` và kết quả), `requirements.txt`, `.env.example`, `scripts/load_dw_csv.py`, `docs/ke_hoach_AI.md`, `docs/BAN_GIAO_PHIEN_AI_TV4.md` (file này), sửa `.gitignore` (thêm `ai/cache/`). Thư mục `.agents/` và `.claude/` (có skill Streamlit) cũng đang untracked; chưa rõ nên commit hay không.
- `.env`, `.venv/`, `ai/cache/` đã bị `.gitignore` chặn.

## 9. Việc còn lại (theo thứ tự đề xuất)
1. **M10:** `ai/README.md` (cách chạy, nội dung mục 12.2); cập nhật `docs/ke_hoach_AI.md` (đang cũ: còn ghi `pyodbc`, tên model cũ, "chờ duyệt"); đưa số liệu đánh giá vào Chương 10; điền mục "nguyên nhân và cách xử lý" và bảng đọc kiểm tay trong các báo cáo đánh giá.
2. **Commit** phần AI (đề xuất commit riêng, không đẩy `.env`); cân nhắc `git push` để TV1/TV2/TV3 thấy.
3. **Đối chiếu KPI với DAX của TV3** (tuần 9): KPI của AI phải khớp dashboard (đề viết "giải thích… trên dashboard").
4. Cập nhật `CLAUDE.md` (trạng thái dự án đã cũ: đã có dbt/dw, meta mở rộng, phần AI).
5. Việc phụ: `LLM_GIOI_HAN_NGAY`; xóa bản sao `.bak` trong container; viết thêm một tập câu hỏi **mới** để có ước lượng trung thực lần nữa; đo độ lặp lại (chạy lại vài câu bỏ cache); `sql/19`, `sql/20`, ERD cho mục 5.6.
6. Kế hoạch tổng thể đã duyệt: `~/.claude/plans/kind-foraging-widget.md` (Phần A–H). T9, giao diện, nhớ ngữ cảnh, nhận xét do code tính đều đã làm xong.

## 10. Cách làm việc với người dùng này
- Trả lời tiếng Việt, giải thích dễ hiểu; thích hiểu "vì sao" và luồng hoạt động trước khi code.
- Báo cáo trung thực: nêu lỗi, giới hạn, chỗ chưa kiểm chứng; không nói quá. Đã nhiều lần phát hiện lỗi thật nhờ đối chiếu độc lập (pandas) và đọc kết quả chạy thật.
- Người dùng tự chạy các lệnh cần quyền (cài đặt hệ thống, mật khẩu); không yêu cầu họ dán khóa/mật khẩu vào chat.
