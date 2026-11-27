param(
    [ValidatePattern('^(?:[01]\d|2[0-3]):[0-5]\d$')][string]$At = '07:00',
    [string]$Server = '.\BI_LAB',
    [ValidatePattern('^[A-Za-z0-9_]+$')][string]$Database = 'NYCFlightsBI',
    [string]$DataRoot
)
$ErrorActionPreference = 'Stop'
$project = Split-Path -Parent $PSScriptRoot
if (-not $DataRoot) { $DataRoot = Join-Path $project 'data' }
$DataRoot = (Resolve-Path -LiteralPath $DataRoot).Path
$runner = Join-Path $PSScriptRoot 'run_incremental_etl.ps1'
$taskName = "NYCFlightsBI ETL - $Database"
$user = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$arguments = '-NoLogo -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "{0}" -Server "{1}" -Database {2} -DataRoot "{3}"' -f $runner,$Server,$Database,$DataRoot
$action = New-ScheduledTaskAction -Execute (Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe') -Argument $arguments -WorkingDirectory $project
$trigger = New-ScheduledTaskTrigger -Daily -At ([DateTime]::ParseExact($At, 'HH:mm', [Globalization.CultureInfo]::InvariantCulture))
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName $taskName -Description 'Synchronize reference data and run the NYC Flights SSIS incremental package' -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Force
