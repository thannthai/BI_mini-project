param(
    [string]$Server = '.\BI_LAB',
    [ValidatePattern('^[A-Za-z0-9_]+$')][string]$Database = 'NYCFlightsBI',
    [string]$DataRoot,
    [string]$DtexecPath = 'C:\Program Files\Microsoft SQL Server\170\DTS\Binn\DTExec.exe',
    [ValidateRange(1,12)][int]$ThroughMonth = 12
)
$ErrorActionPreference = 'Stop'
$project = Split-Path -Parent $PSScriptRoot
if (-not $DataRoot) { $DataRoot = Join-Path $project 'data' }
$DataRoot = (Resolve-Path -LiteralPath $DataRoot).Path
$package = Join-Path $project 'ssis\NYCFlights_ETL\NYCFlights_ETL\02_IncrementalLoad.dtsx'
$logRoot = Join-Path $project "logs\incremental\$Database"
New-Item -ItemType Directory -Path $logRoot -Force | Out-Null
$started = [DateTime]::UtcNow
$stamp = $started.ToString('yyyyMMddTHHmmssfffffffZ')
$log = Join-Path $logRoot "$stamp.log"

function Write-RunLog([string]$Message) {
    $Message | Tee-Object -FilePath $log -Append | Write-Host
}

$code = 1
$lock = $null
try {
    # Share the lock with manual invocations of this runner for the same database.
    $lock = [IO.File]::Open((Join-Path $logRoot '.lock'), 'OpenOrCreate', 'ReadWrite', 'None')
    Write-RunLog "Started $($started.ToString('o')) on $Server / $Database"

    $files = [ordered]@{
        FF_Airlines = 'nyc_airlines.csv'
        FF_Airports = 'nyc_airports.csv'
        FF_Planes = 'nyc_planes.csv'
        FF_Weather = 'nyc_weather.csv'
        FF_Flights = 'nyc_flights.csv'
    }
    foreach ($file in $files.Values) {
        if (-not (Test-Path -LiteralPath (Join-Path $DataRoot $file) -PathType Leaf)) {
            throw "Missing CSV: $file"
        }
    }
    if (-not (Test-Path -LiteralPath $DtexecPath -PathType Leaf)) { throw "Missing DTExec: $DtexecPath" }

    $sqlConnection = "Data Source=$Server;Initial Catalog=$Database;Provider=MSOLEDBSQL.1;Integrated Security=SSPI;Auto Translate=False;"
    $packageArgs = @('/FILE', $package, '/REPORTING', 'EW',
        '/SET', "\Package.Variables[User::ReferenceDataRoot].Properties[Value];$DataRoot",
        '/SET', "\Package.Variables[User::ThroughMonth].Properties[Value];$ThroughMonth")
    foreach ($manager in @('CM_NYCFlightsBI', 'CM_NYCFlightsBI 1')) {
        $packageArgs += @('/CONNECTION', "$manager;$sqlConnection")
    }
    foreach ($manager in $files.Keys) {
        $csvPath = Join-Path $DataRoot $files[$manager]
        $packageArgs += @('/CONNECTION', "$manager;$csvPath")
    }

    Write-RunLog "Run SSIS: synchronize three reference tables, then load weather and flights through month $ThroughMonth"
    & $DtexecPath @packageArgs | ForEach-Object { Write-RunLog $_ }
    if ($LASTEXITCODE -ne 0) { throw "Incremental SSIS package failed (DTExec: $LASTEXITCODE)." }

    $code = 0
    Write-RunLog 'Succeeded'
} catch {
    Write-RunLog "Failed: $($_.Exception.Message)"
} finally {
    if ($lock) {
        try {
            [pscustomobject]@{
                database = $Database
                through_month = $ThroughMonth
                started_at_utc = $started.ToString('o')
                finished_at_utc = [DateTime]::UtcNow.ToString('o')
                exit_code = $code
                log_file = $log
            } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $logRoot 'latest.json') -Encoding UTF8
        } finally { $lock.Dispose() }
    }
}
exit $code
