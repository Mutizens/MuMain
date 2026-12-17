# Optional Lorencia gate masonry preview

A local art study for all four Lorencia gates. It replaces three wall-face
textures and remaps only those faces to three original 2048 × 2048 patterns.
It does not replace the portcullis, bridge, paving, or any map object, spawn
or collision data. The shipped client and its data are unchanged.

- Expected stock model: `Data/Object1/StoneMuWall01.bmd`, SHA-256
  `b689bb0eea842b5c3fcbeecc02040c0091cedda1e83682da8669d56cb49a1037`.
- On a **disposable offline client copy**, with the game shut down, back up
  that model (outside Data), check that `gateAsh1.OZJ`, `gateAsh2.OZJ` and
  `gateAsh3.OZJ` do not already exist, then copy the four example files from
  `Data/Object1` into that copy's `Data/Object1`. There is no global overwrite
  of the shared wall textures and no overlay loader requirement.
- To restore, close the test client, restore the stock model from the backup
  and remove only the three added textures if their hashes still match
  `SHA256.txt`. Do not reuse the example on a modified model or install it on
  a shared live client.
- Regenerate into a **new** output directory using Blender 4.5.17:
  `blender -b -t 4 --factory-startup --python-exit-code 1 -P build.py -- <stock Data/Object1> <new output folder>`.
  The generator checks the stock hash and compares all five meshes' vertices,
  normals and topology plus the full rig. It also checks that the bridge and
  paving meshes are byte-for-byte unchanged.

## Tested

On Windows x64, used the same exact-main Release client at
`4f3c7324463f6d8ccd17af19bef7e39f9c3111a5` for the default and optional assets.
A separate local OpenMU demo was connected by loopback. Matched camera captures
were taken at (115,128), (134,109), (134,148) and (153,128) at 3440 × 1440.
A Dark Knight went through the west gate from (115,128) to (110,128) and
returned in both cases. Teleport was used only to stage camera positions.
The normal game installation and the test map remained unchanged. No
full runtime scenario suite, other platform, performance benchmark, or
walking test at the other three gates was performed. The ringwall preview
is a separate visual study, not required for this one.
