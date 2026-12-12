# Called by the Execute Process Task. Only one JSON document goes to stdout.
param(
    [Parameter(Mandatory)][string]$DataRoot,
    [Parameter(Mandatory)][string]$CacheRoot
)
$ErrorActionPreference = 'Stop'
$headers = [ordered]@{
    airlines = 'carrier,name'
    airports = 'faa,name,lat,lon,alt,tz,dst,tzone'
    planes = 'tailnum,year,type,manufacturer,model,engines,seats,speed,engine'
    weather = 'origin,year,month,day,hour,temp,dewp,humid,wind_dir,wind_speed,wind_gust,precip,pressure,visib,time_hour'
    flights = 'year,month,day,dep_time,sched_dep_time,dep_delay,arr_time,sched_arr_time,arr_delay,carrier,flight,tailnum,origin,dest,air_time,distance,hour,minute,time_hour'
}

function Get-SourceDigest([string]$Path) {
    $stream = [IO.File]::OpenRead($Path)
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        return [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-', '')
    } finally {
        $stream.Dispose()
        $sha.Dispose()
    }
}

function Split-MonthlySource([string]$Path, [string]$TableName) {
    # These two NYC files have one record per line and plain integer year/month fields.
    $reader = [IO.File]::OpenText($Path)
    $writers = @{}
    try {
        $header = $reader.ReadLine()
        for ($month = 1; $month -le 12; $month++) {
            $output = Join-Path $CacheRoot "nyc_$($TableName)_$month.csv"
            $writer = [IO.StreamWriter]::new($output, $false, [Text.UTF8Encoding]::new($false))
            $writers[$month] = $writer
            $writer.NewLine = [string][char]10
            $writer.WriteLine($header)
        }
        $pattern = if ($TableName -eq 'weather') { '^[^,]+,2013,([1-9]|1[012]),' } else { '^2013,([1-9]|1[012]),' }
        $lineNumber = 1
        while ($null -ne ($line = $reader.ReadLine())) {
            $lineNumber++
            if ($line -notmatch $pattern) { throw "Invalid year/month at $TableName row $lineNumber" }
            $writers[[int]$Matches[1]].WriteLine($line)
        }
    } finally {
        $reader.Dispose()
        foreach ($writer in $writers.Values) { $writer.Dispose() }
    }
}

try {
    [void][IO.Directory]::CreateDirectory($CacheRoot)
    $cacheIndex = Join-Path $CacheRoot 'cache.json'
    $previous = $null
    if (Test-Path -LiteralPath $cacheIndex) {
        try { $previous = Get-Content -LiteralPath $cacheIndex -Raw | ConvertFrom-Json } catch { $previous = $null }
    }
    $manifest = [ordered]@{}
    foreach ($table in $headers.Keys) {
        $name = "nyc_$table.csv"
        $source = Join-Path $DataRoot $name
        $copy = Join-Path $CacheRoot $name
        $hash = Get-SourceDigest $source
        if (!(Test-Path -LiteralPath $copy) -or (Get-SourceDigest $copy) -ne $hash) {
            [IO.File]::Copy($source, $copy, $true)
            if ((Get-SourceDigest $copy) -ne $hash) { throw "Source changed while copying $name" }
        }
        $header = Get-Content -LiteralPath $copy -Encoding UTF8 -TotalCount 1
        if ($header -cne $headers[$table]) { throw "Schema drift in $name. Expected $($headers[$table]). Received $header" }
        $manifest[$table] = $hash
        if ($table -in 'flights','weather') {
            $reuse = $previous.$table -eq $hash
            foreach ($month in 1..12) {
                $key = "$($table)_$month"
                $slice = Join-Path $CacheRoot "nyc_$key.csv"
                if (!$reuse -or !(Test-Path -LiteralPath $slice) -or (Get-SourceDigest $slice) -ne $previous.$key) {
                    $reuse = $false
                    break
                }
            }
            if (!$reuse) { Split-MonthlySource $copy $table }
            foreach ($month in 1..12) {
                $key = "$($table)_$month"
                $manifest[$key] = if ($reuse) { $previous.$key } else { Get-SourceDigest (Join-Path $CacheRoot "nyc_$key.csv") }
            }
        }
    }
    $json = $manifest | ConvertTo-Json -Compress
    [IO.File]::WriteAllText($cacheIndex, $json)
    $json
} catch {
    # The next SQL task raises this message so the SSIS OnError handler records the cause.
    @{error = $_.Exception.Message.Substring(0, [Math]::Min(1000, $_.Exception.Message.Length))} | ConvertTo-Json -Compress
}
