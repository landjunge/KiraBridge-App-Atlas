$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'
Add-Type -AssemblyName System.Drawing,PresentationCore,WindowsBase,Microsoft.VisualBasic
$d="$env:USERPROFILE\AppAtlas-Test\bench"; Remove-Item -Recurse -Force $d -EA SilentlyContinue; New-Item -ItemType Directory -Force $d | Out-Null
$shell=New-Object -ComObject Shell.Application
$bytes=New-Object byte[] 2000000; (New-Object Random 7).NextBytes($bytes); [IO.File]::WriteAllBytes("$d\src.bin",$bytes)
$bmp=New-Object Drawing.Bitmap 1600,1200; $g=[Drawing.Graphics]::FromImage($bmp); $g.Clear([Drawing.Color]::Teal); $g.Dispose(); $bmp.Save("$d\src.png",[Drawing.Imaging.ImageFormat]::Png); $bmp.Dispose()
function Time($name,[scriptblock]$run,[scriptblock]$ok){
  $ms=@(); foreach($i in 1..3){ $w=[Diagnostics.Stopwatch]::StartNew()
    try { & $run $i; while(-not (& $ok $i)){ if($w.Elapsed.TotalSeconds -gt 10){throw 'no result'}; Start-Sleep -Milliseconds 5 }; $ms+=$w.Elapsed.TotalMilliseconds }
    catch { "$name|fail|$($_.Exception.Message)"; return } }
  "$name|$([math]::Round(($ms|Sort-Object)[1],1))|ok"
}
function Full($p){ (Test-Path -LiteralPath $p) -and (Get-Item -LiteralPath $p).Length -eq 2000000 }
Time 'copy/dotnet' { param($i) [IO.File]::Copy("$d\src.bin","$d\a$i.bin",$false) } { param($i) Full "$d\a$i.bin" }
Time 'copy/shell' { param($i) New-Item -ItemType Directory -Force "$d\s$i"|Out-Null; $shell.NameSpace("$d\s$i").CopyHere("$d\src.bin",1044) } { param($i) Full "$d\s$i\src.bin" }
Time 'move/dotnet' { param($i) [IO.File]::Move("$d\a$i.bin","$d\m$i.bin") } { param($i) Full "$d\m$i.bin" }
Time 'move/shell' { param($i) $shell.NameSpace($d).MoveHere("$d\s$i\src.bin",1044) } { param($i) Full "$d\src.bin" -and -not (Test-Path "$d\s$i\src.bin") }
Time 'mkdir/dotnet' { param($i) [void][IO.Directory]::CreateDirectory("$d\n$i") } { param($i) Test-Path "$d\n$i" }
Time 'mkdir/shell' { param($i) $shell.NameSpace($d).NewFolder("o$i") } { param($i) Test-Path "$d\o$i" }
Time 'list/dotnet' { @((New-Object IO.DirectoryInfo $d).EnumerateFileSystemInfos()|%{$_.Name}).Count|Out-Null } { $true }
Time 'list/shell' { @($shell.NameSpace($d).Items()|%{$_.Name}).Count|Out-Null } { $true }
Time 'recycle/visualbasic' { param($i) [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile("$d\m$i.bin",'OnlyErrorDialogs','SendToRecycleBin') } { param($i) -not (Test-Path "$d\m$i.bin") }
Time 'recycle/shell' { param($i) [IO.File]::Copy("$d\src.bin","$d\r$i.bin",$true); $shell.NameSpace(10).MoveHere("$d\r$i.bin",1044) } { param($i) -not (Test-Path "$d\r$i.bin") }
Time 'rotate/systemdrawing' { param($i) $m=New-Object IO.MemoryStream(,[IO.File]::ReadAllBytes("$d\src.png")); $b=[Drawing.Image]::FromStream($m); $b.RotateFlip('Rotate90FlipNone'); $b.Save("$d\g$i.png",[Drawing.Imaging.ImageFormat]::Png); $b.Dispose() } { param($i) Test-Path "$d\g$i.png" }
Time 'rotate/wic' { param($i) $f=[Windows.Media.Imaging.BitmapFrame]::Create([Uri]"$d\src.png",'None','OnLoad'); $t=New-Object Windows.Media.Imaging.TransformedBitmap($f,(New-Object Windows.Media.RotateTransform 90)); $e=New-Object Windows.Media.Imaging.PngBitmapEncoder; $e.Frames.Add([Windows.Media.Imaging.BitmapFrame]::Create($t)); $s=[IO.File]::Create("$d\w$i.png"); $e.Save($s); $s.Close() } { param($i) Test-Path "$d\w$i.png" }
foreach($w in @($shell.Windows())){ if($w.Document.Folder.Self.Path -like "$d*"){$w.Quit()} }
Get-ChildItem -LiteralPath $d -Recurse | Out-Null
foreach($x in @($shell.NameSpace(10).Items())){ if($x.Name -match '^(m|r)\d\.bin$'){ Remove-Item -LiteralPath $x.Path -Force } }
Remove-Item -Recurse -Force $d
"paint $((Get-AppxPackage Microsoft.Paint|Sort-Object Version -Descending|Select-Object -First 1).Version)"
"explorer $((Get-Item $env:WINDIR\explorer.exe).VersionInfo.ProductVersion)"
$k=Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'; "os $($k.CurrentBuild).$($k.UBR)"
