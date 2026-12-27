# Windows Calculator, standard mode. One window, fixed automation ids.
function Calcs { @(Tops 'ApplicationFrameWindow' | ?{ ById $_ 'CalculatorResults' }) }
$w=@(Calcs)
if($w.Count -gt 1){ Reply @{blocked='target_not_unique: more than one calculator window'}; return }
if($w.Count -eq 0){
  Start-Process 'shell:AppsFolder\Microsoft.WindowsCalculator_8wekyb3d8bbwe!App'
  $w=@(Await 20 { Calcs })
  if($w.Count -ne 1){ Reply @{blocked='calculator window did not appear'}; return }
}
$w=$w[0]
$header=ById $w 'Header'
if(-not $header -or $header.Current.Name -cne 'Rechnermodus: Standard'){ Reply @{blocked='calculator is not in standard mode'}; return }
function Button($id){ $b=Await 5 { ById $w $id }; if(-not $b){ throw "no button $id" }; Press $b; Start-Sleep -Milliseconds 40 }
function Enter-Number($text){
  foreach($c in $text.TrimStart('-').ToCharArray()){ if($c -eq ','){ Button 'decimalSeparatorButton' } else { Button "num${c}Button" } }
  if($text.StartsWith('-')){ Button 'negateButton' }
}
Button 'clearButton'
Enter-Number $p.a
$binary=@{add='plusButton';subtract='minusButton';multiply='multiplyButton';divide='divideButton'}
$unary=@{square_root='squareRootButton';square='xpower2Button';reciprocal='invertButton'}
if($binary[$p.op]){ Button $binary[$p.op]; Enter-Number $p.b; Button 'equalButton' } else { Button $unary[$p.op] }
Start-Sleep -Milliseconds 250
$shown=(ById $w 'CalculatorResults').Current.Name
$expr=(ById $w 'CalculatorExpression').Current.Name
# Error texts appear in the same element as results: only a number counts as a result.
$value=$shown -replace '^Die Anzeige lautet ',''
if($value -cne $shown -and $value -match '^-?[\d.]+(,\d*)?(e[+-]\d+)?$'){ Reply @{ok=$true; value=$value; seen=$expr} }
else {
  # An error state (for example division by zero) disables keys; clear it again.
  Button 'clearButton'; Reply @{ok=$false; error=$shown; seen=$expr}
}
