$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'
$d="$env:USERPROFILE\AppAtlas-Test\show"; Remove-Item -Recurse -Force $d -EA SilentlyContinue
$shell=New-Object -ComObject Shell.Application
Add-Type -TypeDefinition @'
using System; using System.Runtime.InteropServices;
public static class Sel {
 [DllImport("shell32.dll",CharSet=CharSet.Unicode,PreserveSig=false)] static extern void SHParseDisplayName(string n,IntPtr b,out IntPtr pidl,uint i,out uint o);
 [DllImport("shell32.dll",PreserveSig=false)] static extern void SHOpenFolderAndSelectItems(IntPtr folder,uint c,IntPtr[] items,uint flags);
 public static void Show(string folder,string file){ IntPtr f,x; uint o; SHParseDisplayName(folder,IntPtr.Zero,out f,0,out o); SHParseDisplayName(file,IntPtr.Zero,out x,0,out o);
  SHOpenFolderAndSelectItems(f,1,new IntPtr[]{x},0); Marshal.FreeCoTaskMem(f); Marshal.FreeCoTaskMem(x); } }
'@
function Win($p){ foreach($w in @($shell.Windows())){ try { if($w.Document.Folder.Self.Path -ieq $p){ return $w } } catch {} } }
function Time($name,[scriptblock]$run,[switch]$select){
  $ms=@()
  foreach($i in 1..3){ $f="$d\$($name -replace '\W','')$i"; New-Item -ItemType Directory -Force $f|Out-Null; [IO.File]::WriteAllText("$f\x.txt",'x')
    $w=[Diagnostics.Stopwatch]::StartNew(); & $run $f
    while($true){ $h=Win $f; if($h -and (-not $select -or @($h.Document.SelectedItems()|?{$_.Path -ieq "$f\x.txt"}).Count)){break}; if($w.Elapsed.TotalSeconds -gt 30){ "$name|fail"; return }; Start-Sleep -Milliseconds 50 }
    $ms+=$w.Elapsed.TotalMilliseconds; (Win $f).Quit(); Start-Sleep -Milliseconds 800 }
  "$name|$([math]::Round(($ms|Sort-Object)[1],0))|$(($ms|%{[int]$_}) -join ',')"
}
Time 'open/explorer.exe' { param($f) Start-Process explorer.exe "`"$f`"" }
Time 'open/shellapp' { param($f) $shell.Open($f) }
Time 'open/invokeitem' { param($f) Invoke-Item -LiteralPath $f }
Time 'reveal/explorer-select' { param($f) Start-Process explorer.exe "/select,`"$f\x.txt`"" } -select
Time 'reveal/shopenfolder' { param($f) [Sel]::Show($f,"$f\x.txt") } -select
$w=[Diagnostics.Stopwatch]::StartNew(); $null=@($shell.Windows()).Count; "one window scan|$([int]$w.Elapsed.TotalMilliseconds)"
Remove-Item -Recurse -Force $d
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$A=[Windows.Automation.AutomationElement]
$t="$env:USERPROFILE\AppAtlas-Test\pt"; New-Item -ItemType Directory -Force $t|Out-Null
Add-Type -AssemblyName System.Drawing; $b=New-Object Drawing.Bitmap 40,30; $b.Save("$t\atlas-bild (1) & 'x'.png"); $b.Dispose()
Start-Process mspaint.exe "`"$t\atlas-bild (1) & 'x'.png`""; Start-Sleep 12
"--- windows"; $A::RootElement.FindAll('Children',[Windows.Automation.Condition]::TrueCondition)|%{"[$($_.Current.Name)] $($_.Current.ClassName)"}
Get-Process mspaint -EA SilentlyContinue|%{"mspaint $($_.Id) '$($_.MainWindowTitle)'"; $_|Stop-Process -Force}
Start-Sleep 1; Remove-Item -Recurse -Force $t
