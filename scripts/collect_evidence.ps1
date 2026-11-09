param(
    [string]$Server = '.\BI_LAB',
    [string]$SqlcmdPath = 'sqlcmd',
    [string]$PythonPath = 'python'
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$evidenceRoot = Join-Path $projectRoot 'evidence'
New-Item -ItemType Directory -Path $evidenceRoot -Force | Out-Null
foreach ($entry in @(
    @('10_collect_handoff_evidence.sql','sql_handoff_raw.json'),
    @('07_validate_incremental_demo.sql','incremental_validation.txt')
)) {
    & $SqlcmdPath -S $Server -E -C -b -f 65001 -y 0 -w 65535 `
        -i (Join-Path $projectRoot "sql/$($entry[0])") `
        -o (Join-Path $evidenceRoot $entry[1])
    if ($LASTEXITCODE -ne 0) { throw "Export failed: $($entry[0])" }
}
# Audit chạy thật và ghi thêm 5 VALIDATION event; không sửa dữ liệu staging.
& $SqlcmdPath -S $Server -E -C -b -f 65001 -y 0 -w 65535 `
    -Q "USE NYCFlightsBI; EXEC meta.usp_quality_audit @PackageName='01_FullLoad.dtsx', @EmitJson=1;" `
    -o (Join-Path $evidenceRoot 'quality_audit_raw.json')
if ($LASTEXITCODE -ne 0) { throw 'Quality audit failed.' }
& $PythonPath (Join-Path $PSScriptRoot 'collect_evidence.py')
if ($LASTEXITCODE -ne 0) { throw 'Evidence validation failed.' }
Write-Host 'Evidence exported and validated. Requires complete 12-month demo with snapshot.'
