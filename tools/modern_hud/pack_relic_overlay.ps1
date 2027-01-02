param([string]$Source,[string]$Destination,[int]$Left=0,[int]$Top=0,[int]$Width=0,[int]$Height=0,[int]$OutputWidth=240,[int]$OutputHeight=120)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$w=$OutputWidth; $h=$OutputHeight
if($w -lt 8 -or $h -lt 8 -or $w -gt 1024 -or $h -gt 1024){throw 'Native texture limit: dimensions must be 81024 pixels.'}
$bmp=[Drawing.Bitmap]::new((Resolve-Path -LiteralPath $Source).Path)
$px=[Drawing.Bitmap]::new($w,$h,[Drawing.Imaging.PixelFormat]::Format32bppArgb)
$draw=[Drawing.Graphics]::FromImage($px)
$draw.CompositingMode=[Drawing.Drawing2D.CompositingMode]::SourceCopy
$draw.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$draw.PixelOffsetMode=[Drawing.Drawing2D.PixelOffsetMode]::HighQuality
if($Width -eq 0){$Width=$bmp.Width-$Left}
if($Height -eq 0){$Height=$bmp.Height-$Top}
if($Left -lt 0 -or $Top -lt 0 -or $Width -lt 1 -or $Height -lt 1 -or $Left+$Width -gt $bmp.Width -or $Top+$Height -gt $bmp.Height){throw 'Source rectangle exceeds the supplied alpha artwork.'}
$draw.DrawImage($bmp,[Drawing.Rectangle]::new(0,0,$w,$h),[Drawing.Rectangle]::new($Left,$Top,$Width,$Height),[Drawing.GraphicsUnit]::Pixel)
$draw.Dispose()
$bits=$px.LockBits([Drawing.Rectangle]::new(0,0,$w,$h),[Drawing.Imaging.ImageLockMode]::ReadOnly,[Drawing.Imaging.PixelFormat]::Format32bppArgb)
$memory=[byte[]]::new($w*$h*4)
[Runtime.InteropServices.Marshal]::Copy($bits.Scan0,$memory,0,$memory.Length)
$px.UnlockBits($bits)
[int]$transparent=0; [int]$opaque=0; [int]$floor=0
for($i=3;$i -lt $memory.Length;$i+=4){
    if($memory[$i] -le 3){$transparent++}
    if($memory[$i] -ge 240){$opaque++; if($i -ge ($h-1)*$w*4){$floor++}}
}
if($opaque -lt $w){throw "The selected source area lacks a visible frame."}
$fs=[IO.File]::Open([IO.Path]::GetFullPath($Destination,$PWD.Path),[IO.FileMode]::Create)
$writer=[IO.BinaryWriter]::new($fs)
try{
    $writer.Write([byte[]]@(0,0,2,0, 0,0,2,0,0,0,0,0,0,0,0,0))
    $writer.Write([uint16]$w); $writer.Write([uint16]$h)
    $writer.Write([byte]32); $writer.Write([byte]8)
    for($row=$h-1;$row -ge 0;$row--){$writer.Write($memory,$row*$w*4,$w*4)}
    $writer.Write([uint64]0)
    $writer.Write([Text.Encoding]::ASCII.GetBytes("TRUEVISION-XFILE." + [char]0))
}finally{$writer.Dispose();$fs.Dispose();$bmp.Dispose();$px.Dispose()}
"Packed $w x $h, $transparent clear / $opaque opaque pixels, opaque heel $floor/$w."
