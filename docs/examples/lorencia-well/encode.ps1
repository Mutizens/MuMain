param(
    [Parameter(Mandatory)][string] $Bitmap,
    [Parameter(Mandatory)][string] $OutputFile
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$quality = 94L
$prefixLength = 24
$codec = [Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() |
    Where-Object MimeType -eq 'image/jpeg'
$image = [Drawing.Bitmap]::new($Bitmap)
$stream = [IO.MemoryStream]::new()
$options = [Drawing.Imaging.EncoderParameters]::new(1)
try {
    $options.Param[0] = [Drawing.Imaging.EncoderParameter]::new(
        [Drawing.Imaging.Encoder]::Quality, $quality)
    $image.Save($stream, $codec, $options)
    $jpeg = $stream.ToArray()
    $output = [IO.File]::Open($OutputFile, [IO.FileMode]::CreateNew)
    try {
        $output.Write($jpeg, 0, $prefixLength)
        $output.Write($jpeg, 0, $jpeg.Length)
    } finally {
        $output.Dispose()
    }
} finally {
    $options.Dispose()
    $stream.Dispose()
    $image.Dispose()
}
