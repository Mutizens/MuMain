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

## Raised canopy and animated oil lamp (optional fixture)

The original static example above still works as before. The separate
[lantern fixture](lantern/) recreates the later design: a narrower, raised
slate canopy and a small hanging oil lamp beside the bucket. No runtime or
default game data is changed by this PR.

### Build the local preview

Use an empty scratch folder, Python 3 and Blender 4.5.17 LTS for the tested
output. Obtain the 2K glTF files, BIN and sibling textures for
[Brass Diya Lantern](https://polyhaven.com/a/brass_diya_lantern) by Bhargav
Kubal, CC0, from the publisher. Place them in the scratch folder with the glTF
named brass_diya_lantern_2k.gltf and the original textures/ directory.
The cage and shortened chain are adapted from that model; its original glass
and flame cards are not used in-game.

The inputs in lantern/input-sha256.json identify the exact local client,
map and torch references; this repository does not redistribute them. From
the scratch folder, use absolute paths for the example scripts and inputs:

    blender -b --python <example>/lantern/extract.py -- <scratch>
    python <example>/lantern/build-model.py 1024 <stock Well02.bmd>
    blender -b --python <example>/lantern/textures.py -- <scratch> <base AgWell107B.OZJ>
    python <example>/lantern/bake-light.py <base TerrainLight.OZB> Preview/Data/World1/TerrainLight.OZB

Create Preview/Data/World1 before baking the light. The four outputs were
verified byte-for-byte against the Windows fixture:

| Preview file | SHA-256 |
| --- | --- |
| Object1/Well02.bmd | 73e1cc6cca0c0f5b87e6cd11f7194c7de737b191b8597dc82b94500a86cbb19a |
| Object1/AgOilLit.OZJ | 8ffee969a6f256b5737fa5eb808852c2305573d3dc2cab0804db4ce353b511db |
| Object1/AgWellWarm.OZJ | 673612da8f5cc7f330945acdd930fa04920f7fdbbf9c61f30df83a6be8c7d595 |
| World1/TerrainLight.OZB | 6f95c296c79e8dd315ce5a6cc1246c0f390ef22c7679d657b585630c94ef8897 |

### Runtime requirements and scope

The animated preview is not standalone or enabled on main. It was captured
with the local map ambient sprite/model-placement prototype used for the
torch work (#1373); the loader and approved atlas are not included here.
Keep the draft until that dependency and the intended map package can be
reviewed. Do not copy fixture files over a normal installation.

In that exact opt-in fixture, register numbered model slot 139 in Lorencia
in the scratch Maps/Maps.json, and stage the generated model as both
Well02.bmd and Object140.bmd with its textures and the baseline well atlas.
The included sidecar binds the approved 64-frame torch atlas to exactly one
guarded map record, at the wick. The prototype emits the moving sprite and
modest local warm light. Sidecars for different maps must not be overwritten;
if other rules are enabled on this map, reconcile the entries against their
actual placement records before testing the combined file.

Windows verification captured (145,119) and (149,115). Twelve consecutive
frames at the first location showed the flame changing. The loop
(145,119) -> (145,115) -> (149,115) -> (149,119) -> (145,119) was walked in
both previews. The test client, temporary assets and loopback server were
restored/closed after the run. No stock-only flame support, Linux/macOS test,
CI gameplay scenario, or performance claim.
