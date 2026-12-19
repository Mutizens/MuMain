param([Parameter(Mandatory)][string]$InputLight,[Parameter(Mandatory)][string]$OutputLight)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$rawPath=$InputLight
$hash=(Get-FileHash -LiteralPath $rawPath).Hash
if($hash -ne '114BDABEF9588A461822A9BFF5CEBD442584558C5F6AEC19BAF59655570F11B7'){throw 'Unexpected stock lightmap'}
$raw=[IO.File]::ReadAllBytes($rawPath);$stream=[IO.MemoryStream]::new($raw,24,($raw.Length-24));$im=[Drawing.Bitmap]::new($stream)
if($im.Width -ne 256 -or $im.Height -ne 256){throw 'Unexpected map dimensions'}
$map=$OutputLight; $ms=[IO.MemoryStream]::new(); $bw=[IO.BinaryWriter]::new($ms)
$bw.Write([byte[]]@(0,0,0,0,66,77));$bw.Write([uint32](54+256*256*3));$bw.Write([uint32]0);$bw.Write([uint32]54)
$bw.Write([uint32]40);$bw.Write([int32]256);$bw.Write([int32]256);$bw.Write([uint16]1);$bw.Write([uint16]24)
$bw.Write([uint32]0);$bw.Write([uint32](256*256*3));for($i=0;$i -lt 4;$i++){$bw.Write([uint32]0)}
# West and east wall hotspots only. Nothing at the north/south gates or city's centre.
$patches=@(@(155.5,123.4,2.1,3.8,.40),@(155.5,132.5,2.0,3.7,.45),@(112.5,136.5,1.9,3.1,.25),@(112.5,119.5,1.8,2.6,.18))
$count=0
for($y=0;$y -lt 256;$y++){
 for($x=0;$x -lt 256;$x++){
  $c=$im.GetPixel($x,255-$y);$lum=.2126*$c.R+.7152*$c.G+.0722*$c.B;$fade=0.
  if($x -ge 110 -and $x -le 159 -and $y -ge 116 -and $y -le 141){foreach($spot in $patches){$a=(($x-$spot[0])/$spot[2]);$b=(($y-$spot[1])/$spot[3]);$rr=$a*$a+$b*$b;if($rr -lt 1){$fade=[Math]::Max($fade,$spot[4]*(1-$rr)*(1-$rr))}}}
  $factor=1-$fade*[Math]::Clamp(($lum-96)/85,0,1)
  $B=[byte][Math]::Round($c.B*$factor);$G=[byte][Math]::Round($c.G*$factor);$R=[byte][Math]::Round($c.R*$factor)
  if($R -ne $c.R -or $G -ne $c.G -or $B -ne $c.B){$count++}
  $bw.Write($B);$bw.Write($G);$bw.Write($R)
 }
}
if($count -ne 35 -or $ms.Length -ne (58+256*256*3)){throw "Unexpected shade patch size: $count"}
if(Test-Path -LiteralPath $map){throw 'Fresh output required'};[IO.File]::WriteAllBytes($map,$ms.ToArray());$bw.Dispose();$ms.Dispose();$im.Dispose();$stream.Dispose()

Write-Output "changed=$count"
