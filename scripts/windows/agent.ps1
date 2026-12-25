# Test bridge inside the signed-in Windows session. Runs requests the host puts into
# in\ (writable only by SYSTEM and administrators) and exits after 30 idle minutes.
$ErrorActionPreference = 'Stop'; $ProgressPreference = 'SilentlyContinue'
$root = 'C:\ProgramData\kira-atlas'
$utf8 = New-Object Text.UTF8Encoding($false)
$idle = [Diagnostics.Stopwatch]::StartNew()
while ($idle.Elapsed.TotalMinutes -lt 30) {
    $go = Get-ChildItem "$root\in" -Filter *.go | Sort-Object Name |
        Where-Object { -not (Test-Path "$root\out\$($_.BaseName).done") } | Select-Object -First 1
    if (-not $go) { Start-Sleep -Milliseconds 300; continue }
    $name = $go.BaseName
    if ($name -eq 'stop') { break }
    try {
        $code = [IO.File]::ReadAllText("$root\in\$name.ps1", [Text.Encoding]::UTF8)
        $text = (& ([scriptblock]::Create($code)) | Out-String -Width 4000)
    } catch { $text = "KIRA-ERROR $($_.Exception.Message) @ $($_.InvocationInfo.PositionMessage)" }
    [IO.File]::WriteAllText("$root\out\$name.txt", $text, $utf8)
    [IO.File]::WriteAllText("$root\out\$name.done", 'ok', $utf8)
    $idle.Restart()
}
[IO.File]::WriteAllText("$root\out\agent.stopped", (Get-Date -Format o), $utf8)
