param(
    [ValidateSet('Full','Incremental','All')][string]$Mode = 'All',
    [string]$DtexecPath = 'C:\Program Files\Microsoft SQL Server\170\DTS\Binn\DTExec.exe'
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$packageRoot = Join-Path $projectRoot 'ssis\NYCFlights_ETL\NYCFlights_ETL'
$logRoot = Join-Path $projectRoot 'evidence\runs'
New-Item -ItemType Directory -Path $logRoot -Force | Out-Null
$packages = switch ($Mode) {
    'Full' { @('01_FullLoad.dtsx') }
    'Incremental' { @('02_IncrementalLoad.dtsx') }
    'All' { @('01_FullLoad.dtsx','02_IncrementalLoad.dtsx') }
}
$results = @()
foreach ($packageName in $packages) {
    $packagePath = Join-Path $packageRoot $packageName
    if (-not (Test-Path -LiteralPath $packagePath)) { throw "Missing package: $packagePath" }
    $stamp = (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ')
    $logPath = Join-Path $logRoot "$stamp-$packageName.log"
    $startedAt = (Get-Date).ToUniversalTime().ToString('o')
    & $DtexecPath /FILE $packagePath /REPORTING EW 2>&1 | Tee-Object -FilePath $logPath
    $nativeExitCode = $LASTEXITCODE
    $results += [pscustomobject]@{
        package = $packageName
        started_at_utc = $startedAt
        finished_at_utc = (Get-Date).ToUniversalTime().ToString('o')
        exit_code = $nativeExitCode
        log_file = "evidence/runs/$stamp-$packageName.log"
    }
    $results | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $logRoot 'latest_run.json') -Encoding utf8
    if ($nativeExitCode -ne 0) { throw "Package failed: $packageName. See $logPath" }
}
Write-Host 'Requested SSIS packages completed successfully.'
Write-Host 'Full replaces all five staging tables; Incremental resumes from stored checkpoints.'
Write-Host 'This runner never resets Incremental checkpoints or the 12-month demo.'
