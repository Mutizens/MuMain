# Lorencia well preview

This optional example replaces the single static well at (147,117), slot 107.
It uses worn stone, an oak frame, a slate roof and a bucket with iron hoops.
The example is outside the shipped Data tree. It has no map, collision,
lighting, gameplay or server changes. Slot 106 is untouched.

## Verify or rebuild

Run from this directory in PowerShell. Checking the two files against the
native-tested SHA-256 values and running the tests requires Python 3.12.
Rebuilding also needs Windows, PowerShell 7 with System.Drawing and the
original Well02.bmd in the checkout. Tested with Python 3.12.10 and pwsh 7.7.
The generator reads the stock static rig and produces the geometry and the
1024 × 1024 atlas procedurally. A different JPEG encoder may fail the exact
hash check. Only use output that passes verification.

```powershell
python -B well.py --check .
python -B -m unittest -v
$out = Join-Path $env:TEMP ("well-" + [guid]::NewGuid())
python -B well.py --generate $out
python -B well.py --check $out
```

Generation requires a new directory outside the checkout. Use a fresh name
if interrupted. No build or installation runs automatically.

## Try it in a disposable client copy

Close the copy first. Set $client to the directory containing the copied
Main.exe. Use an independent copy without links to another installation.
Run these commands from this example directory. Keep the same PowerShell
session for restoration.

```powershell
$ErrorActionPreference = 'Stop'
python -B well.py --check .
if ($LASTEXITCODE) { throw 'Preview verification failed' }
$objects = Join-Path $client 'Data/Object1'
$model = Join-Path $objects 'Well02.bmd'
$atlas = Join-Path $objects 'AgWell107B.OZJ'
$stock = '1B5649C5B2F49010AB4621A11ED322D8DBDC10D2CFD811B0E3129FD3AC8C92B8'
if ((Get-FileHash $model).Hash -ne $stock -or (Test-Path $atlas)) {
    throw 'Start with an unmodified client copy'
}
$backup = Join-Path $env:TEMP ("well-" + [guid]::NewGuid() + ".bmd")
Copy-Item -LiteralPath $model -Destination $backup
Write-Output "Backup saved at $backup"
Copy-Item -LiteralPath './Data/Object1/AgWell107B.OZJ' -Destination $atlas
Copy-Item -LiteralPath './Data/Object1/Well02.bmd' -Destination $model
```

Start the copy and visit Lorencia. To restore, close it and run the following.
If setup stopped partway through, discard the disposable copy.

```powershell
if ((Get-FileHash $backup).Hash -ne $stock) { throw 'Check backup' }
foreach ($file in @($model, $atlas)) {
    $expected = Join-Path './Data/Object1' (Split-Path $file -Leaf)
    if ((Get-FileHash $file).Hash -ne (Get-FileHash $expected).Hash) {
        throw "File changed since installation: $file"
    }
}
Copy-Item -LiteralPath $backup -Destination $model
if ((Get-FileHash $model).Hash -ne $stock) { throw 'Restore failed' }
Remove-Item -LiteralPath $atlas
```

## Native test and limits

The same Windows x64 Release executable from MuMain
`4f3c7324463f6d8ccd17af19bef7e39f9c3111a5` ran both cases at 3440 × 1440
against one local OpenMU demo. A Dark Knight viewed the well from (149,115)
and (145,119). The stone rim and bucket were visible, though deep shadow
still limits fine detail. A regular Dark Knight walked from (145,119) to
(145,115), (149,115), (149,119) and back to (145,119) in both cases.
The client reported arrival at each corner. This checks that route only.

The model has 3,540 triangles in 11 meshes versus 123 triangles in the
original. Frame time, other platforms and other camera settings were not
tested. The original model was restored and its hash checked after the run.
