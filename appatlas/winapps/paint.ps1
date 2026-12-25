# Paint functions. Image edits use System.Drawing without opening Paint; 'open' shows Paint.
function Fail($m){ Reply @{ok=$false; error=$m} }
if($p.op -eq 'open'){
  if(-not (Test-Path -LiteralPath $p.file -PathType Leaf)){ Fail 'file does not exist'; return }
  $name=Split-Path -Leaf $p.file
  # The Win32 title keeps '&'; Explorer's settings decide whether it shows the extension.
  $titles=@("$name - Paint","$([IO.Path]::GetFileNameWithoutExtension($name)) - Paint")
  function Shown { @(Get-Process mspaint -EA SilentlyContinue | ?{ $titles -ccontains $_.MainWindowTitle }) }
  if((Shown).Count){ Reply @{blocked='target_not_unique: a file of this name is already open'}; return }
  Start-Process mspaint.exe -ArgumentList "`"$($p.file)`""
  $w=Await 20 { Shown }
  if($w){ Reply @{ok=$true; value=$p.file} } else { Fail 'Paint does not show the file' }
  return
}
if(-not (Test-Path -LiteralPath $p.source -PathType Leaf)){ Fail 'source image does not exist'; return }
if(Test-Path -LiteralPath $p.target){ Fail 'target already exists'; return }
Add-Type -AssemblyName System.Drawing
$formats=@{'.png'='Png';'.bmp'='Bmp';'.jpg'='Jpeg'}
$kind=$formats[[IO.Path]::GetExtension($p.target).ToLowerInvariant()]
if(-not $kind){ Fail 'target must end in .png, .bmp or .jpg'; return }
$stream=New-Object IO.MemoryStream(,[IO.File]::ReadAllBytes($p.source))
try { $image=New-Object Drawing.Bitmap($stream) } catch { Fail 'source is not a readable image'; return }
$out=$image
switch($p.op){
  'rotate_right' { $image.RotateFlip('Rotate90FlipNone') }
  'flip_horizontal' { $image.RotateFlip('RotateNoneFlipX') }
  'resize' {
    $out=New-Object Drawing.Bitmap([int]$p.width,[int]$p.height)
    $g=[Drawing.Graphics]::FromImage($out); $g.InterpolationMode='HighQualityBicubic'; $g.PixelOffsetMode='HighQuality'
    $wrap=New-Object Drawing.Imaging.ImageAttributes; $wrap.SetWrapMode('TileFlipXY')
    $g.DrawImage($image,(New-Object Drawing.Rectangle(0,0,$out.Width,$out.Height)),0,0,$image.Width,$image.Height,'Pixel',$wrap); $g.Dispose() }
  'crop' {
    $r=New-Object Drawing.Rectangle([int]$p.x,[int]$p.y,[int]$p.width,[int]$p.height)
    if($r.Right -gt $image.Width -or $r.Bottom -gt $image.Height){ Fail 'area lies outside the image'; return }
    $out=$image.Clone($r,$image.PixelFormat) }
  'convert' { }
}
$out.Save($p.target,[Drawing.Imaging.ImageFormat]::$kind)
$size=@{file=$p.target; width=$out.Width; height=$out.Height}
$out.Dispose(); $image.Dispose()
Reply @{ok=(Test-Path -LiteralPath $p.target); value=$size}
