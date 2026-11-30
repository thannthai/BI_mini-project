/* TV4: schema `mining` chứa kết quả data mining (câu hỏi Q9, mục tiêu M7; báo cáo mục 3.2 và 8.6-8.9).
   - Python (mining/day_clusters.py, mining/delay_classifier.py) ghi vào đây; Power BI và AI đọc từ đây.
   - KHÔNG ghi vào schema dw: mọi bảng dw do dbt nạp. Kết quả mô hình nằm riêng để không lẫn với dw.
   - 5 bảng, mỗi bảng ứng với một tệp trong mining/output/:
       mining.day_cluster        <- day_cluster.csv         (mỗi ngày thuộc nhóm nào)
       mining.cluster_profile    <- cluster_profile.csv     (đặc điểm từng nhóm)
       mining.k_selection        <- k_selection.csv         (số nhóm ↔ silhouette)
       mining.model_metrics      <- model_metrics.csv       (AUC của mô hình phân loại)
       mining.feature_importance <- feature_importance.csv  (mức quan trọng của từng yếu tố)
   - Cách nạp: truncate-and-load (xóa hết rồi nạp lại), nên chạy lại script không sinh dòng trùng.
   - Chạy lại được nhiều lần (idempotent): IF OBJECT_ID ... IS NULL.
   - Nối với Power BI: mining.day_cluster.full_date nối với dw.dim_date.full_date (quan hệ nhiều-một theo ngày).
   - Tên database theo quy ước chung (schema staging, dw, meta nằm cùng một database NYCFlightsBI).
     Nếu máy bạn để dw ở database khác (ví dụ NYCFlightsBI_dw), đổi dòng USE bên dưới.
   Thứ tự: 23 (tệp này) trước, rồi chạy script Python để nạp kết quả. */
USE NYCFlightsBI;
GO

IF SCHEMA_ID(N'mining') IS NULL
    EXEC (N'CREATE SCHEMA mining');
GO

/* ---------- Mỗi ngày thuộc nhóm nào (364 hoặc 365 dòng; ngày 31/12 không có thời tiết nên có thể vắng) ---------- */
IF OBJECT_ID(N'mining.day_cluster', N'U') IS NULL
CREATE TABLE mining.day_cluster (
    full_date    DATE     NOT NULL CONSTRAINT PK_mining_day_cluster PRIMARY KEY,
    flights      INT      NOT NULL,                 -- số chuyến trong ngày
    cancel_rate  FLOAT    NOT NULL,                 -- mẫu số: mọi chuyến (Mục 1.5 báo cáo)
    late_rate    FLOAT    NOT NULL,                 -- mẫu số: chuyến có arr_delay
    rain_share   FLOAT    NOT NULL,                 -- tỷ lệ giờ có mưa (precip > 0)
    visib_mean   FLOAT    NOT NULL,                 -- tầm nhìn trung bình (dặm)
    wind_mean    FLOAT    NOT NULL,                 -- tốc độ gió trung bình (dặm/giờ)
    q8_anomaly   BIT      NOT NULL,                 -- 1 nếu là ngày bất thường theo Q8 (hủy >= 10% hoặc đúng giờ < 50%)
    cluster_id   TINYINT  NOT NULL,                 -- nhóm, đánh số 0 (nhẹ nhất) ... K-1 (hủy nhiều nhất)
    run_id       NVARCHAR(50) NULL,                 -- mã lần chạy, khớp meta.event_log.run_id
    loaded_at    DATETIME2(0) NOT NULL CONSTRAINT DF_mining_day_cluster_loaded DEFAULT SYSUTCDATETIME()
);

/* ---------- Hồ sơ từng nhóm (tỷ lệ gộp theo số chuyến, không lấy trung bình của tỷ lệ ngày) ---------- */
IF OBJECT_ID(N'mining.cluster_profile', N'U') IS NULL
CREATE TABLE mining.cluster_profile (
    cluster_id       TINYINT NOT NULL CONSTRAINT PK_mining_cluster_profile PRIMARY KEY,
    days             INT     NOT NULL,
    flights          INT     NOT NULL,
    cancel_rate      FLOAT   NOT NULL,
    late_rate        FLOAT   NOT NULL,
    ontime_rate      FLOAT   NOT NULL,
    rain_share_mean  FLOAT   NOT NULL,              -- trung bình theo ngày của tỷ lệ giờ có mưa
    visib_mean       FLOAT   NOT NULL,
    wind_mean        FLOAT   NOT NULL,
    q8_anomaly_days  INT     NOT NULL,              -- số ngày của nhóm trùng với ngày bất thường Q8
    share_flights    FLOAT   NOT NULL,
    is_heavy_cluster BIT     NULL,                  -- 1 nếu tỷ lệ trễ >= 1,5 lần mức cả năm (quy tắc đặt sau khi xem kết quả, chỉ để so với Q8)
    run_id           NVARCHAR(50) NULL,
    loaded_at        DATETIME2(0) NOT NULL CONSTRAINT DF_mining_cluster_profile_loaded DEFAULT SYSUTCDATETIME()
);

/* ---------- Chọn số nhóm k ---------- */
IF OBJECT_ID(N'mining.k_selection', N'U') IS NULL
CREATE TABLE mining.k_selection (
    k           TINYINT NOT NULL CONSTRAINT PK_mining_k_selection PRIMARY KEY,
    inertia     FLOAT   NOT NULL,
    silhouette  FLOAT   NOT NULL,
    is_chosen   BIT     NOT NULL,                   -- 1 nếu là k được chọn
    run_id      NVARCHAR(50) NULL,
    loaded_at   DATETIME2(0) NOT NULL CONSTRAINT DF_mining_k_selection_loaded DEFAULT SYSUTCDATETIME()
);

/* ---------- Độ đo của mô hình phân loại (tập kiểm tra: tháng 10-12) ---------- */
IF OBJECT_ID(N'mining.model_metrics', N'U') IS NULL
CREATE TABLE mining.model_metrics (
    model_name              NVARCHAR(100) NOT NULL CONSTRAINT PK_mining_model_metrics PRIMARY KEY,
    n_features              TINYINT NOT NULL,
    auc_test                FLOAT   NOT NULL,
    avg_precision_test      FLOAT   NOT NULL,
    baseline_late_rate_test FLOAT   NOT NULL,       -- tỷ lệ trễ ở tập kiểm tra (mức nền để so sánh)
    run_id                  NVARCHAR(50) NULL,
    loaded_at               DATETIME2(0) NOT NULL CONSTRAINT DF_mining_model_metrics_loaded DEFAULT SYSUTCDATETIME()
);

/* ---------- Mức quan trọng của từng yếu tố (AUC giảm khi xáo trộn yếu tố đó) ---------- */
IF OBJECT_ID(N'mining.feature_importance', N'U') IS NULL
CREATE TABLE mining.feature_importance (
    feature        NVARCHAR(100) NOT NULL CONSTRAINT PK_mining_feature_importance PRIMARY KEY,
    feature_group  NVARCHAR(50)  NOT NULL,          -- lịch bay / hãng/sân bay / thời tiết / nhóm
    auc_drop       FLOAT NOT NULL,
    auc_drop_sd    FLOAT NOT NULL,
    run_id         NVARCHAR(50) NULL,
    loaded_at      DATETIME2(0) NOT NULL CONSTRAINT DF_mining_feature_importance_loaded DEFAULT SYSUTCDATETIME()
);
GO

/* ---------- Đăng ký 2 script mining vào meta.package (để ghi meta.event_log mỗi lần chạy, mục 5.6) ----------
   Cùng cách với sql/15 (dbt_nyc_flights). Bỏ qua nếu schema meta chưa có (máy chưa chạy sql/01).
   event_category của các lần chạy ghi là 'manual' (chạy tay), vì CHECK của meta.event_log chỉ nhận ETL, DQ, mart, manual. */
IF OBJECT_ID(N'meta.package', N'U') IS NOT NULL
BEGIN
    INSERT INTO meta.package (package_name, description)
    SELECT v.n, v.d
    FROM (VALUES
        ('mining_day_clusters.py',     N'Phân cụm 365 ngày vận hành (k-means); ghi mining.day_cluster, cluster_profile, k_selection'),
        ('mining_delay_classifier.py', N'Phân loại chuyến trễ và mức quan trọng của yếu tố; ghi mining.model_metrics, feature_importance')
    ) AS v(n, d)
    WHERE NOT EXISTS (SELECT 1 FROM meta.package p WHERE p.package_name = v.n);
END;
GO
