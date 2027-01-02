# Optional Lorencia north gate preview

This example adds only the north-gate details: two rounded stone piers and their mounted flags, two adjoining wall sections with recessed ironwork, and darker stone. No engine changes. Other gates, the rest of the ring wall, lights and terrain remain stock. It excludes later experiments with damaged walls and local light tuning.

Rebuild from your own matching stock client data, the pinned Poly Haven CC0 scans, Python 3.12 and Blender 4.5.17 LTS for Windows x64. No stock or generated game asset is distributed in this example. The two sources are [Modular Fort 01](https://polyhaven.com/a/modular_fort_01) and [Stone Tiles 02](https://polyhaven.com/a/stone_tiles_02). The exact download URLs and relative file names are in official-scan-sources.json.

Run from this directory in PowerShell, replacing each quoted path:

    python build-preview.py --stock-data "path-to-stock-Data" --fort "folder-containing-fort-gltf" --stone "path-to-stone_tiles_02.jpg" --blender "path-to-blender.exe" --work "new-work-path"

The work path must not exist. This checks every supplied input and reconstructs and verifies the 15 source art artifacts of the local test scene. It makes no edits to the client. Never install this proof intermediate, which contains additional local test assets. Use the second step to stage only the pieces belonging to this example:

    python stage-portable.py "same-work-path-after-build-preview"

This creates portable-preview/Data with seven art files and a placement map. Starting from the stock map, it changes only six records: two north piers, two north wall fields, and two flags. The two grille models use unused stock slot 100 (Carriage03.bmd) and the piers slot 73. The ring-wall and well slots are not changed.

Use only a separate, disposable stock-client copy for review. Do not copy over your normal client or combine with another preview that provides World1/EncTerrain1.obj (including the Hanzo smithy preview). Keep the stock files and drop the scratch copy to revert. This is not a change to the default game, a new runtime or a server update.
