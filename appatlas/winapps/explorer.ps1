# Explorer: file functions through .NET (no window needed), showing through the Windows shell.
function Fail($m){ Reply @{ok=$false; error=$m} }
function Exists($x){ Test-Path -LiteralPath $x }
function IsFile($x){ Test-Path -LiteralPath $x -PathType Leaf }
function IsFolder($x){ Test-Path -LiteralPath $x -PathType Container }
function Windows-Of($folder){ @((New-Object -ComObject Shell.Application).Windows() | ?{ try { $_.Document.Folder.Self.Path -ieq $folder } catch { $false } }) }
switch($p.op){
 'create_folder' {
   if(Exists $p.target){ Fail 'target already exists'; return }
   if(-not (IsFolder (Split-Path -Parent $p.target))){ Fail 'parent folder does not exist'; return }
   [void][IO.Directory]::CreateDirectory($p.target); Reply @{ok=(IsFolder $p.target); value=$p.target} }
 { $_ -in 'copy','move' } {
   if(-not (IsFile $p.source)){ Fail 'source file does not exist'; return }
   if(Exists $p.target){ Fail 'target already exists'; return }
   if($p.op -eq 'copy'){ [IO.File]::Copy($p.source,$p.target,$false) } else { [IO.File]::Move($p.source,$p.target) }
   Reply @{ok=(IsFile $p.target); value=$p.target} }
 'rename' {
   if(-not (IsFile $p.file)){ Fail 'file does not exist'; return }
   $new=Join-Path (Split-Path -Parent $p.file) $p.name
   if(Exists $new){ Fail 'target already exists'; return }
   [IO.File]::Move($p.file,$new); Reply @{ok=(IsFile $new); value=$new} }
 'recycle' {
   if(-not (IsFile $p.file)){ Fail 'file does not exist'; return }
   Add-Type -AssemblyName Microsoft.VisualBasic
   [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile($p.file,'OnlyErrorDialogs','SendToRecycleBin')
   Reply @{ok=(-not (Exists $p.file)); value=$p.file} }
 'list' {
   if(-not (IsFolder $p.folder)){ Fail 'folder does not exist'; return }
   $all=@((New-Object IO.DirectoryInfo $p.folder).GetFileSystemInfos() | Sort-Object Name)
   if($all.Count -gt 500){ Reply @{blocked='more than 500 entries'}; return }
   $rows=@($all | %{ $dir=$_ -is [IO.DirectoryInfo]; @{name=$_.Name; kind=$(if($dir){'folder'}else{'file'}); size=$(if($dir){0}else{$_.Length})} })
   Reply @{ok=$true; value=$rows} }
 'open_folder' {
   if(-not (IsFolder $p.folder)){ Fail 'folder does not exist'; return }
   Invoke-Item -LiteralPath $p.folder
   $w=Await 15 { Windows-Of $p.folder }
   if($w){ Reply @{ok=$true; value=$p.folder} } else { Fail 'no window shows the folder' } }
 'reveal' {
   if(-not (IsFile $p.file)){ Fail 'file does not exist'; return }
   $folder=Split-Path -Parent $p.file
   Add-Type -TypeDefinition 'using System; using System.Runtime.InteropServices;
public static class Atlas {
 [DllImport("shell32.dll",CharSet=CharSet.Unicode,PreserveSig=false)] static extern void SHParseDisplayName(string n,IntPtr b,out IntPtr id,uint i,out uint o);
 [DllImport("shell32.dll",PreserveSig=false)] static extern void SHOpenFolderAndSelectItems(IntPtr folder,uint count,IntPtr[] items,uint flags);
 public static void Reveal(string folder,string file){ IntPtr d,f; uint o; SHParseDisplayName(folder,IntPtr.Zero,out d,0,out o); SHParseDisplayName(file,IntPtr.Zero,out f,0,out o);
  try { SHOpenFolderAndSelectItems(d,1,new IntPtr[]{f},0); } finally { Marshal.FreeCoTaskMem(d); Marshal.FreeCoTaskMem(f); } } }'
   [Atlas]::Reveal($folder,$p.file)
   $hit=Await 15 { Windows-Of $folder | ?{ @($_.Document.SelectedItems() | ?{ $_.Path -ieq $p.file }).Count -eq 1 } }
   if($hit){ Reply @{ok=$true; value=$p.file} } else { Fail 'file is not shown as selected' } }
}
