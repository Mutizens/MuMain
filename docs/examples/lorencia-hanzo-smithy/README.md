# Lorencia forge preview

Use Python 3.10+ and a clean local Data tree from MuMain
`4f3c7324463f6d8ccd17af19bef7e39f9c3111a5`. This offline example has no
automatic installation step. Run from this tool directory in PowerShell.
Set `$stock` to the clean Data directory, `$art` to the candidate Data
directory, `$lock` to its reviewed JSON manifest and `$work` to an existing
scratch directory outside Git and both inputs.

```powershell
$out = Join-Path $work "preview"
python forge.py --stock $stock --art $art --manifest $lock --output $out
python forge.py --stock $stock --art $art --manifest $lock --output $out --check
python -B test_forge.py $stock $art $lock $work
```

Generation requires a new output directory. If interrupted, use a fresh name.
Use only verified output. The test additionally needs the matching reference
World1 files in the candidate Data tree. Generation only takes Well01.bmd
and its lfNN.OZJ textures from Object1. The manifest contains
`formatVersion` 1 and a `files` object mapping exact asset filenames to
lowercase SHA-256 digests. V13 pins 26 textures at 2048 x 2048 and 23 at 1024 x 1024 in
`textureCounts`. The generator reads JPEG frame dimensions after the 24-byte
OZJ header and requires the first four bytes of each 2K file to be
`4D 55 58 02`. No image is re-encoded.

In the extracted V13 archive, set `$art` to the included Data folder and
`$lock` to v13.json at the archive root. The archive excludes both maps.
For the integration test use the original V13 reference Data tree instead.
To recreate the archive from this directory, run
`python -B package_candidate.py $art $lock (Join-Path $work "candidate.zip")`.
The V13 artwork is provisional. Review
artwork, hashes, model slot and alignment again when selecting a candidate.

The overlay replaces the unused Lorencia well model, adjusts nearby props
and effects, and suppresses grass on six tiles. It leaves collision data
unchanged. For a coordinated playtest, merge the generated Data tree into
a disposable copy of the clean client. Discard that copy to roll back.
Keep inputs, generated maps, scratch files and screenshots outside Git.
Attach matching before and after views to the PR description and record
build, gameplay, in-game scenarios, automated checks and remaining gaps.

## Separate OpenMU test setup

Hanzo's spawn belongs to the server. Use an isolated OpenMU configuration
and separate test database with Hanzo in Lorencia at **(114, 142)** facing
**East**. Record the original spawn and restore it after testing or discard
the isolated setup. This tool never connects to OpenMU or moves an NPC.
Check visibility, approach, shop interaction and effect alignment in game.
