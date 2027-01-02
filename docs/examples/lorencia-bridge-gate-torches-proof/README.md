# Lorencia bridge and gate torch art proof

This source-only draft demonstrates the approved Lorencia art change: the 16
bridge records reuse a railing model with two iron sconces instead of the two
old bowls, and all four city gates have a matching pair. The two gate torches
at the west entrance were already present in the reference fixture. The three
other gates gain the same meshes and two emitters each. The walking surface,
shadow mesh, original object placements, terrain and collision files are
unchanged.

## Reproduce the geometry

Use Blender 4.5.17 LTS and the exact pre-change files named and hashed in
[pinned-inputs.json](pinned-inputs.json). Place these inputs in one scratch
folder (even though the originating logical paths differ):

- Bridge01.bmd: the original bridge railing model.
- Carriage03.bmd: the integrated **west gate with the already approved pair**.
- StoneWall05.bmd: the corresponding three-gate shared mesh without torches.
- EncTerrain1.obj: the corresponding pre-change Lorencia placement file.
- Torch.glb: Mint's CC0 Wall Torch Sconce, obtained from the pinned source.

    blender --background --factory-startup --python-exit-code 1 --python build-geometry.py -- PREVIEW_INPUTS NEW_OUTPUT

The builder refuses changed inputs and existing destinations. It generates and
verifies the bridge model, the shared gate model, and the six added emitter
records. It does not install any files. The paired integrated fixture (including
its temporary model aliases), asset binaries and the original game data are
not shipped in this draft; the proof cannot be rebuilt from stock client data
alone.

## Flame and client limitations

The Windows preview used a matched pair of local test builds. It reused the
existing iron diffuse texture and a 64-frame atlas derived from the CC0
**JangaFX Small Camp Fire** OpenVDB sequence (24 rendered samples with
interpolation). The runtime draws the atlas rather than calculating an OpenVDB
volume; the exact paired test textures are listed by hash, not committed.
The bridge effect anchors are at local (49.23, -198.11, 68) and
(49.23, 201.89, 68) before sprite lift. The gate emitter records use the
same optional marker as the west-gate pilot.

Stock-client support still needs a data-driven, supported location/fixture
configuration and the approved texture pipeline. This draft intentionally
does not add hard-coded art locations to production C++.

## Verification

- Two fresh Blender replays reproduced all three payloads byte for byte.
- Windows x64 Release, isolated local OpenMU demo: five aligned screenshots,
  west/east/south/north gates and north bridge, 1920 × 1080.
- Ordinary walking across each of the four gate-and-bridge paths in both
  directions; stock blocked wall tile remained blocked.
- No stock-client, public server, macOS/Linux, or performance validation.
