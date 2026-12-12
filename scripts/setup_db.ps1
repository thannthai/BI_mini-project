param(
    [string]$Server = '.\BI_LAB',
    [string]$SqlcmdPath = 'sqlcmd'
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
# Install schema, seed metadata, then install the audit procedure.
$setupFiles = @(
    '01_create_staging_meta.sql',
    '03_create_incremental_buffers.sql',
    '09_incremental_error_handler.sql',
    '17_meta_extension_ddl.sql',
    '18_meta_seed.sql',
    '12_quality_audit_v2.sql',
    '25_etl_source_control.sql',
    '04_incremental_procedures.sql',
    '22_sync_reference_data.sql'
)
foreach ($setupFile in $setupFiles) {
    Write-Host "Installing $setupFile"
    $catalog = if ($setupFile -eq "01_create_staging_meta.sql") { "master" } else { "NYCFlightsBI" }
    & $SqlcmdPath -S $Server -E -C -d $catalog -b -f 65001 -i (Join-Path $projectRoot "sql\$setupFile")
    if ($LASTEXITCODE -ne 0) { throw "SQL setup failed: $setupFile" }
}
Write-Host 'Database NYCFlightsBI is ready. Source CSVs have not been loaded yet.'
Write-Host 'Configure SSIS Connection Managers, then run 01_FullLoad.dtsx.'
