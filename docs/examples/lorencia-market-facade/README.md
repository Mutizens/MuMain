# Optional Lorencia market facades

This source-only art example adds hewn-stone bases, dark timber, warm amber
lattice windows and open oak shutters to the existing market wall panels
(HouseWall01 and HouseWall04). The stock structural meshes and rig remain in
place. The default client, map placement, collision, roof, bridge, ring wall
and lighting are unchanged. No model or texture binary is committed.

## Reproduce the preview

Use Python 3.12 and Windows Blender 4.5.17 LTS (with its bundled NumPy).
Supply the original, hash-matching Data/Object1 from your own game data,
and choose a new output directory separate from the installation.

```powershell
python -B ./build-preview.py "C:/path/to/blender.exe" "C:/stock/Data/Object1" "C:/scratch/new-facade-preview"
```

The script verifies three stock inputs and matches six outputs to the
SHA-256 values of the native-tested files before writing them under the
new output directory. Other Blender or JPEG encoder versions may not
reproduce the pinned bytes.

To try the result, use an independent, closed client copy. Back up
HouseWall01.bmd and HouseWall04.bmd and check that the four lc-prefixed texture
filenames are not already used by another overlay. Copy the six files from the
output's Data/Object1 into the test copy's Data/Object1. After testing, close
the client, restore the two backups and remove only the four files you added.
