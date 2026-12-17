param([Parameter(Mandatory)][string]$Folder)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$codec = [Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object MimeType -eq 'image/jpeg'

function Get-Jpeg([Drawing.Image]$Image, [long]$Quality) {
    $settings = [Drawing.Imaging.EncoderParameters]::new(1)
    $stream = [IO.MemoryStream]::new()
    try {
        $settings.Param[0] = [Drawing.Imaging.EncoderParameter]::new([Drawing.Imaging.Encoder]::Quality, $Quality)
        $Image.Save($stream, $codec, $settings)
        return ,$stream.ToArray()
    } finally {
        $settings.Dispose()
        $stream.Dispose()
    }
}

# Preserve both passes of the original Windows texture workflow.
foreach ($name in 'slate', 'ashlar', 'door', 'oak') {
    $image = [Drawing.Image]::FromFile("$Folder/$name.bmp")
    try { $base = Get-Jpeg $image 94 } finally { $image.Dispose() }
    $stream = [IO.MemoryStream]::new($base)
    $source = [Drawing.Image]::FromStream($stream)
    $bitmap = [Drawing.Bitmap]::new(2048, 2048)
    $graphics = [Drawing.Graphics]::FromImage($bitmap)
    $attributes = [Drawing.Imaging.ImageAttributes]::new()
    try {
        $lift = [Drawing.Imaging.ColorMatrix]::new()
        $lift.Matrix40 = .055
        $lift.Matrix41 = .050
        $lift.Matrix42 = .044
        $attributes.SetColorMatrix($lift)
        $graphics.DrawImage($source, [Drawing.Rectangle]::new(0,0,2048,2048), 0,0,2048,2048,
            [Drawing.GraphicsUnit]::Pixel, $attributes)
        $jpeg = Get-Jpeg $bitmap 95
        $header = [byte[]](77,85,88,2) + $base[4..23]
        [IO.File]::WriteAllBytes("$Folder/lh1_$name.OZJ", [byte[]]($header + $jpeg))
    } finally {
        $attributes.Dispose()
        $graphics.Dispose()
        $bitmap.Dispose()
        $source.Dispose()
        $stream.Dispose()
    }
}
