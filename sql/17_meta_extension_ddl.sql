/* TV4: mở rộng schema meta theo outline mục 5.6 (bài 4, slide 88-111).
   - Chỉ THÊM bảng và cột; không đổi tên, không xóa gì của TV1 (package, status, data_flow, event_log...).
   - Chạy lại được nhiều lần (idempotent): IF OBJECT_ID ... IS NULL, COL_LENGTH ... IS NULL.
   - Tên khóa theo quy ước của TV1: <bảng>_key (outline ghi chung là `key`).
   - Chạy thử trên bản sao database trước khi chạy trên database chung.
   Thứ tự chạy: 17 (cấu trúc) -> 18 (dữ liệu khởi tạo). */
USE NYCFlightsBI;
GO

/* ---------- Data structure (slide 95-98) ---------- */
IF OBJECT_ID(N'meta.ds_data_store', N'U') IS NULL
CREATE TABLE meta.ds_data_store (
    data_store_key INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_meta_ds_data_store PRIMARY KEY,
    data_store_name VARCHAR(50) NOT NULL CONSTRAINT UQ_meta_ds_data_store_name UNIQUE,
    description NVARCHAR(500) NULL
);
IF OBJECT_ID(N'meta.ds_table_type', N'U') IS NULL
CREATE TABLE meta.ds_table_type (
    table_type_key INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_meta_ds_table_type PRIMARY KEY,
    table_type VARCHAR(50) NOT NULL CONSTRAINT UQ_meta_ds_table_type UNIQUE,
    description NVARCHAR(500) NULL
);
IF OBJECT_ID(N'meta.ds_table', N'U') IS NULL
CREATE TABLE meta.ds_table (
    table_key INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_meta_ds_table PRIMARY KEY,
    table_name VARCHAR(150) NOT NULL CONSTRAINT UQ_meta_ds_table_name UNIQUE, -- dạng schema.bảng, CSV ghi tên tệp
    table_type_key INT NOT NULL CONSTRAINT FK_meta_ds_table_type REFERENCES meta.ds_table_type(table_type_key),
    data_store_key INT NOT NULL CONSTRAINT FK_meta_ds_table_store REFERENCES meta.ds_data_store(data_store_key),
    description NVARCHAR(500) NULL
);
IF OBJECT_ID(N'meta.ds_column_type', N'U') IS NULL
CREATE TABLE meta.ds_column_type (
    column_type_key INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_meta_ds_column_type PRIMARY KEY,
    column_type VARCHAR(50) NOT NULL CONSTRAINT UQ_meta_ds_column_type UNIQUE,
    description NVARCHAR(500) NULL
);
IF OBJECT_ID(N'meta.ds_column', N'U') IS NULL
CREATE TABLE meta.ds_column (
    column_key INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_meta_ds_column PRIMARY KEY,
    table_key INT NOT NULL CONSTRAINT FK_meta_ds_column_table REFERENCES meta.ds_table(table_key),
    column_name VARCHAR(128) NOT NULL,
    data_type VARCHAR(50) NOT NULL,
    is_pk BIT NOT NULL CONSTRAINT DF_meta_ds_column_pk DEFAULT 0,
    is_fk BIT NOT NULL CONSTRAINT DF_meta_ds_column_fk DEFAULT 0,
    is_nullable BIT NOT NULL CONSTRAINT DF_meta_ds_column_null DEFAULT 1,
    is_identity BIT NOT NULL CONSTRAINT DF_meta_ds_column_identity DEFAULT 0,
    column_type_key INT NULL CONSTRAINT FK_meta_ds_column_type REFERENCES meta.ds_column_type(column_type_key),
    CONSTRAINT UQ_meta_ds_column UNIQUE (table_key, column_name)
);
GO

/* ---------- Data definition & mapping (slide 91-94) ---------- */
-- Mỗi dòng nối một cột đích với một cột nguồn; các dòng nối thành chuỗi CSV -> staging -> dw.
IF OBJECT_ID(N'meta.data_mapping', N'U') IS NULL
CREATE TABLE meta.data_mapping (
    data_mapping_key INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_meta_data_mapping PRIMARY KEY,
    column_key INT NOT NULL CONSTRAINT FK_meta_data_mapping_target REFERENCES meta.ds_column(column_key),
    source_column_key INT NOT NULL CONSTRAINT FK_meta_data_mapping_source REFERENCES meta.ds_column(column_key),
    transformation NVARCHAR(500) NULL, -- cột thêm so với slide: mô tả phép biến đổi (ví dụ NA -> NULL)
    create_timestamp DATETIME2(0) NOT NULL CONSTRAINT DF_meta_data_mapping_create DEFAULT SYSUTCDATETIME(),
    update_timestamp DATETIME2(0) NOT NULL CONSTRAINT DF_meta_data_mapping_update DEFAULT SYSUTCDATETIME(),
    CONSTRAINT UQ_meta_data_mapping UNIQUE (column_key, source_column_key),
    CONSTRAINT CK_meta_data_mapping_self CHECK (column_key <> source_column_key)
);
GO

/* ---------- Data quality (slide 102-109) ---------- */
-- Năm bảng tra cứu của slide thay bằng cột mã có CHECK (xem 5.6 "Khác slide").
-- Mỗi phiên bản quy tắc là một dòng mới (valid_from/valid_to), rule_key mới.
IF OBJECT_ID(N'meta.dq_rule', N'U') IS NULL
CREATE TABLE meta.dq_rule (
    rule_key INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_meta_dq_rule PRIMARY KEY,
    rule_code VARCHAR(10) NOT NULL,                 -- R1..R5, dễ đọc trong báo cáo
    rule_name VARCHAR(100) NOT NULL,
    description NVARCHAR(500) NULL,
    rule_type CHAR(1) NOT NULL CONSTRAINT CK_meta_dq_rule_type CHECK (rule_type IN ('E','W')),         -- E lỗi, W cảnh báo
    rule_category CHAR(1) NOT NULL CONSTRAINT CK_meta_dq_rule_category CHECK (rule_category IN ('I','C')), -- I đầu vào, C đối chiếu chéo
    risk_level TINYINT NOT NULL CONSTRAINT CK_meta_dq_rule_risk CHECK (risk_level BETWEEN 1 AND 5),
    [status] CHAR(1) NOT NULL CONSTRAINT CK_meta_dq_rule_status CHECK ([status] IN ('A','D')),         -- A đang dùng, D tắt
    [action] CHAR(1) NOT NULL CONSTRAINT CK_meta_dq_rule_action CHECK ([action] IN ('R','A','F')),     -- R từ chối, A cho qua, F sửa
    target_table VARCHAR(150) NULL,                 -- NULL: quy tắc áp cho nhiều bảng, xem description
    target_column VARCHAR(128) NULL,
    threshold VARCHAR(50) NULL,                     -- ngưỡng (chuỗi, dbt ép kiểu khi đọc); NULL nếu không có
    valid_from DATE NOT NULL,
    valid_to DATE NULL,                             -- NULL: còn hiệu lực
    create_timestamp DATETIME2(0) NOT NULL CONSTRAINT DF_meta_dq_rule_create DEFAULT SYSUTCDATETIME(),
    update_timestamp DATETIME2(0) NOT NULL CONSTRAINT DF_meta_dq_rule_update DEFAULT SYSUTCDATETIME(),
    CONSTRAINT UQ_meta_dq_rule_version UNIQUE (rule_code, valid_from),
    CONSTRAINT CK_meta_dq_rule_valid CHECK (valid_to IS NULL OR valid_to > valid_from)
);
GO

-- event_log cần rule_key (FK tới dq_rule) nên bổ sung ở bước sau khi dq_rule đã có.
IF COL_LENGTH(N'meta.event_log', N'rule_key') IS NULL
    ALTER TABLE meta.event_log ADD rule_key INT NULL
        CONSTRAINT FK_meta_event_log_rule REFERENCES meta.dq_rule(rule_key);
GO
IF COL_LENGTH(N'meta.event_log', N'event_category') IS NULL
    ALTER TABLE meta.event_log ADD event_category VARCHAR(10) NULL
        CONSTRAINT CK_meta_event_log_category CHECK (event_category IN ('ETL','DQ','mart','manual'));
GO
IF COL_LENGTH(N'meta.event_log', N'duration_ms') IS NULL
    ALTER TABLE meta.event_log ADD duration_ms INT NULL;
GO

/* dq_reject: dòng vi phạm quy tắc có action R (data firewall, slide 108-109).
   Khác meta.ingest_error của TV1 (lỗi chuyển đổi lúc nạp). Staging vẫn giữ đủ dòng. */
IF OBJECT_ID(N'meta.dq_reject', N'U') IS NULL
CREATE TABLE meta.dq_reject (
    reject_key BIGINT IDENTITY(1,1) NOT NULL CONSTRAINT PK_meta_dq_reject PRIMARY KEY,
    rule_key INT NOT NULL CONSTRAINT FK_meta_dq_reject_rule REFERENCES meta.dq_rule(rule_key),
    table_name VARCHAR(100) NOT NULL,
    row_key NVARCHAR(400) NOT NULL,                 -- khóa tự nhiên của dòng, ví dụ EWR|2013-02-12T08:00:00Z
    row_content NVARCHAR(MAX) NULL,                 -- nội dung dòng (JSON hoặc chuỗi), giữ để điều tra
    run_id UNIQUEIDENTIFIER NOT NULL,
    event_log_key BIGINT NULL CONSTRAINT FK_meta_dq_reject_event REFERENCES meta.event_log(event_log_key),
    rejected_at_utc DATETIME2(0) NOT NULL CONSTRAINT DF_meta_dq_reject_at DEFAULT SYSUTCDATETIME(),
    -- Một dòng chỉ bị từ chối một lần cho mỗi quy tắc: dbt chạy lại không sinh dòng trùng.
    CONSTRAINT UQ_meta_dq_reject_row UNIQUE (rule_key, table_name, row_key)
);
GO

/* ---------- Quy tắc nghiệp vụ (mở rộng, không có trong slide) ---------- */
-- Tham số nghiệp vụ để đổi mà không sửa mô hình; mỗi lần đổi giá trị là một dòng mới.
IF OBJECT_ID(N'meta.business_rule', N'U') IS NULL
CREATE TABLE meta.business_rule (
    business_rule_key INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_meta_business_rule PRIMARY KEY,
    rule_name VARCHAR(100) NOT NULL,
    rule_value VARCHAR(100) NOT NULL,               -- chuỗi; dbt/DAX ép kiểu khi đọc
    description NVARCHAR(500) NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NULL,                             -- NULL: còn hiệu lực
    CONSTRAINT UQ_meta_business_rule_version UNIQUE (rule_name, valid_from),
    CONSTRAINT CK_meta_business_rule_valid CHECK (valid_to IS NULL OR valid_to > valid_from)
);
GO

SELECT s.name AS schema_name, t.name AS table_name
FROM sys.tables t JOIN sys.schemas s ON s.schema_id = t.schema_id
WHERE s.name = 'meta' ORDER BY t.name;
