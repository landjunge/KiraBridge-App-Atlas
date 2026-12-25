# Windows Notepad. The target is bound by its file name, which must not be open yet.
$path=[string]$p.file
if(-not (Test-Path -LiteralPath $path -PathType Leaf)){ Reply @{ok=$false; error='file does not exist'}; return }
if((Get-Item -LiteralPath $path).Length -gt 200000){ Reply @{blocked='file too large'}; return }
$name=Split-Path -Leaf $path
function Tabs($w){ @($w.FindAll('Descendants',(New-Object Windows.Automation.PropertyCondition($A::ControlTypeProperty,[Windows.Automation.ControlType]::TabItem)))) }
foreach($x in Tops 'Notepad'){ foreach($t in Tabs $x){ if($t.Current.Name.StartsWith("$name.")){ Reply @{blocked='target_not_unique: a file of this name is already open'}; return } } }
Start-Process notepad.exe -ArgumentList "`"$path`""
# The window title drops characters such as '&'; the selected tab keeps the whole name.
function Selected($x){ @(Tabs $x | ?{ $_.Current.Name.StartsWith("$name.") -and $_.GetCurrentPattern([Windows.Automation.SelectionItemPattern]::Pattern).Current.IsSelected }) }
$w=Await 20 { $m=@(Tops 'Notepad' | ?{ @(Selected $_).Count -eq 1 }); if($m.Count -eq 1){ $m[0] } }
if(-not $w){ Reply @{blocked='no window for this file'}; return }
$doc=Await 10 { $w.FindFirst('Descendants',(New-Object Windows.Automation.PropertyCondition($A::ControlTypeProperty,[Windows.Automation.ControlType]::Document))) }
$tab=@(Selected $w)
if(-not $doc -or $tab.Count -ne 1){ Reply @{blocked='target tab is not the selected one'}; return }
function Read-Doc { $doc.GetCurrentPattern([Windows.Automation.TextPattern]::Pattern).DocumentRange.GetText(-1) }
function Close-Own {
  $b=ById $tab[0] 'CloseButton'
  if($b){ Press $b; [void](Await 5 { -not (@(Tops 'Notepad' | %{ Tabs $_ }) | ?{ $_.Current.Name.StartsWith("$name.") }) }) }
}
if($p.op -eq 'read_text'){
  $text=Read-Doc; Close-Own; Reply @{ok=$true; value=$text; seen=$w.Current.Name}; return
}
$new=([string]$p.text) -replace "`n","`r"
$doc.GetCurrentPattern([Windows.Automation.ValuePattern]::Pattern).SetValue($new)
Start-Sleep -Milliseconds 200
(ById $w 'File').GetCurrentPattern([Windows.Automation.ExpandCollapsePattern]::Pattern).Expand()
$save=Await 5 { @($w.FindAll('Descendants',(New-Object Windows.Automation.PropertyCondition($A::ControlTypeProperty,[Windows.Automation.ControlType]::MenuItem)))) | ?{ $_.Current.Name -cmatch '^Speichern(\s|$)' -and $_.Current.Name -notmatch 'unter|alle' } | Select-Object -First 1 }
if(-not $save){ Reply @{ok=$false; error='no save menu item'}; return }
Press $save
$saved=Await 10 { $tab[0].Current.Name -match 'Unver.ndert' }
if(-not $saved){ Reply @{ok=$false; error="tab not reported as saved: $($tab[0].Current.Name)"}; return }
Close-Own; Reply @{ok=$true; value='saved'; seen=$w.Current.Name}
