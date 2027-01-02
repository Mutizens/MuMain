# Lorencia House01 preview

This optional art example adds a shallow slate roof, open timber gables,
masonry and warm windows to the two houses near (143,147) and (152,147).
It leaves the shipped Data tree, map, collision and lighting settings alone.
The four stock meshes retain their geometry and UVs. They use private
textures. Two additional meshes bring the total from 176 to 724 triangles
per house. The horizontal bounds stay the same. Height increases from
315.22 to 386.80 model units.

## Verify and reproduce

Run from this directory. Checking the native-tested SHA-256 values, testing
and installation need only Python 3.11 or 3.12. Rebuilding also needs the
stock House01.bmd from this checkout, NumPy 1.26.4, Windows with PowerShell
7 (pwsh) and System.Drawing. The reference build used Python 3.11.15.
JPEG encoders and numerical libraries may vary. Use only output that
passes the hash check. Keep the interpreter's assertions enabled.

```powershell
python -B house.py check .
python -B -m unittest -v
$output = Join-Path $env:TEMP ("house01-" + [guid]::NewGuid())
python -B house.py generate $output
python -B house.py check $output
```

Generation requires a fresh directory outside the checkout. It recreates
the model and all four 2048 × 2048 OZJ files from the stock model and
procedural materials. Nothing is installed during generation.

## Try it in a disposable client copy

Use an independent, closed client copy with no links to other installations.
Set $client to the folder containing its Main.exe. Run one command at a
time and stop on any error.

```powershell
python -B house.py install $client
python -B house.py check $client
```

Start that copy, visit Lorencia and walk past both entrances. Close it before
restoring the original model and removing the four preview textures.

```powershell
python -B house.py restore $client
```

The installer keeps the stock model beside the preview as House01.bmd.stock.
Restoration checks the backup and all five installed files before making
changes. If an operation is interrupted or a hash fails, preserve any local
edits and start from a fresh copy.

## Native check

A Windows x64 Release client at `4f3c7324463f6d8ccd17af19bef7e39f9c3111a5`
ran the original and preview at 3440 × 1440 on a local OpenMU demo.
A Dark Knight started at (144,144) and walked to (147,144), (151,144),
(147,144) and back to (144,144). Both runs reached every waypoint.
An additional view at (149,144) showed the second entrance from the side.
No new obstruction or visible intersection with the stock wall appeared
in these views. Deep shadows still obscure some facade detail.

This checks one route and the stock wall. A redesigned wall, other camera
settings, other platforms and frame times remain untested. Measure frame
times in a representative town scene before optimizing the art.
