# Nhận và chạy bộ bàn giao TV1

## Các file đã có ở đâu?

Repo nhóm: https://github.com/thannthai/BI_mini-project . Code TV1 nằm ngay ở gốc repo: `sql/`, `ssis/`, `scripts/`, `evidence/`; tài liệu chương 5 nằm trong `docs/report/`. Năm CSV gốc đã có sẵn trong `data/`, không cần tải riêng khi clone hoặc Download ZIP GitHub.

1. Clone repo hoặc dùng Code → Download ZIP, giải nén.
2. Đọc `HUONG_DAN_SETUP_VA_CHAY.md`, tạo DB bằng `scripts/setup_db.ps1`.
3. Mở solution SSIS, sửa server của cả hai SQL Connection Managers nếu có, sửa đường dẫn Flat File về thư mục `data` của máy mình, Save All.
4. Chạy Full Load. Quality Audit tự chạy trước Log Success.
5. Kiểm tra số dòng bằng `sql/02_check_staging.sql`. Nếu chạy Incremental trên dữ liệu đã Full Load, số dòng mới bằng 0 là hợp lệ.

## Nếu nhận thêm ZIP bàn giao đầy đủ

ZIP v2 `TV1_BAN_GIAO_AUDITV2_20261109.zip` tạo bởi `scripts/package_handoff.py`, chứa code theo commit, năm CSV, tài liệu/bằng chứng, manifest SHA-256 và backup `handoff/NYCFlightsBI_TV1_AUDITV2_20261109.bak`. Dùng bản v2 này thay ZIP ban đầu. Không có `.git`, mật khẩu, cache VS, bản build hoặc database/CSV lỗi thử.

Backup là database **TV1 staging/meta và snapshot demo**, được tạo bằng COPY_ONLY + CHECKSUM và RESTORE VERIFYONLY thành công. Không coi đây là DW/dbt hoàn chỉnh. SQL Server nguồn là 2025 (17.x); máy nhận phải dùng phiên bản SQL Server hỗ trợ restore backup này. Nếu máy dùng SQL Server cũ hơn, dựng DB từ SQL/CSV và chỉnh TargetServerVersion SSIS theo môi trường thay vì restore BAK.

Trong SSMS trên máy nhận: Databases → Restore Database → Device → chọn file BAK → kiểm tra tên DB đích; trang Files chọn vị trí MDF/LDF phù hợp máy nhận. Ưu tiên restore thành DB mới để tránh ghi đè DB đang dùng. Sau restore, chỉnh connection SSIS về đúng server và DB đó; script SQL hiện cố định tên `NYCFlightsBI`, cần thống nhất tên trước khi chạy script. Backup đã có checkpoint hoàn tất năm 2013, nên Incremental tiếp theo là no-op.

`RESTORE VERIFYONLY` kiểm tra backup đọc được và cấu trúc hợp lệ, không thay cho một lần restore thật và nghiệm thu trên máy teammate.

## Những gì để ngoài Git

| File/nhóm | Gửi bằng cách nào | Lý do |
|---|---|---|
| `NYCFlightsBI_TV1_AUDITV2_20261109.bak` | Trong ZIP v2 cục bộ, gửi Drive/OneDrive | Database binary có procedure v2, có thể tái tạo từ SQL/CSV; `.bak` được git-ignore |
| ZIP bàn giao | Gửi một lần qua kho file nhóm | Tránh lưu bản sao code/data/backup trong lịch sử Git |
| `.vs`, `bin`, `obj`, `.dtproj.user` | Không cần gửi | Cache/build/cấu hình cá nhân; VS tự tạo lại |
| `evidence/*_raw.json`, `tmp` | Không cần gửi | Đã có JSON chuẩn hóa và kết quả kiểm chứng |
| Mật khẩu, API key, `.env` | Không gửi lên Git | Thành viên tự cấu hình nếu phần của họ cần |

Không có `.pbix`, project dbt hay code AI trong phần TV1 để bàn giao; các sản phẩm đó do thành viên tương ứng bổ sung.

## Điều TV2 và TV4 cần đọc trước

- `docs/DOI_CHIEU_VOI_OUTLINE_NHOM.md`: audit v2 đã đúng mã/ngưỡng R1–R5; còn schema/status và rule_key cần tích hợp với TV4.
- `evidence/sql_handoff.json`: schema contract, số dòng, checkpoint, ledger 12 tháng và đối chiếu snapshot.
- `TOM_TAT_HIEN_TRANG.md`: phần đã kiểm chứng và việc còn mở. Suite lỗi/OnError/retry đã PASS; còn review và setup trên máy khác.

Để xuất lại bằng chứng sau khi đã có snapshot demo và đủ 12 tháng, chạy `scripts/collect_evidence.ps1` với `-Server`, `-SqlcmdPath`, `-PythonPath` phù hợp. Script tạo JSON thô cục bộ, chạy audit v2 (ghi thêm 7 VALIDATION event), chuẩn hóa JSON và kiểm tra tổng/tháng/checkpoint/EXCEPT/khóa trùng/ledger. JSON thô không cần commit; JSON chuẩn hóa được commit làm bằng chứng. Trên DB mới chỉ Full Load mà chưa demo, dùng kiểm tra cơ bản và audit trong hướng dẫn; script đối chiếu demo đầy đủ có thể chưa đạt.

Chạy lại suite lỗi trên clone mới bằng `python scripts/test_tv1_faults.py`; xem `docs/KIEM_THU_LOI_VA_AUDIT_V2.md` về quyền, dung lượng và giới hạn kiểm thử. Không sửa CSV gốc hay reset DB bàn giao để thực hiện bài thử.
