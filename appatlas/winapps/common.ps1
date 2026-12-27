$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$A=[Windows.Automation.AutomationElement]
$ALL=[Windows.Automation.Condition]::TrueCondition
$watch=[Diagnostics.Stopwatch]::StartNew()
function Reply($h){ $h.ms=[math]::Round($watch.Elapsed.TotalMilliseconds,1); $h | ConvertTo-Json -Compress -Depth 4 }
function Tops($class){ @($A::RootElement.FindAll('Children',(New-Object Windows.Automation.PropertyCondition($A::ClassNameProperty,$class)))) }
function ById($root,$id){ $root.FindFirst('Descendants',(New-Object Windows.Automation.PropertyCondition($A::AutomationIdProperty,$id))) }
function Press($e){ $e.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke() }
function Await($seconds,[scriptblock]$probe){
  $t=[Diagnostics.Stopwatch]::StartNew()
  do { $r=& $probe; if($r){return $r}; Start-Sleep -Milliseconds 100 } while($t.Elapsed.TotalSeconds -lt $seconds)
}
