
# Lorencia ring-wall art reconstruction (optional proof)

Reconstructs the tested three stone variants, the shared dark wall palette, and a
local 35-sample lightmap correction without distributing the original or generated
game assets. The standalone preview deliberately omits the separate north-gate
piers, flags and grilles, and does not change gates, bridges, doors, collision,
NPCs, terrain elevations, or live light emitters.

**This is a proof builder, not an installer.** The exact art preview used
development-only model aliases 135–137. Upstream stock has two spare compatible
slots once the ordinary wall uses slot 106, but needs three for an exact match.
Do not install these outputs in an ordinary client, substitute them for any
shipped roof models, or combine this placement map with other map overlays.
A data-driven opt-in world-object registration capability is a separate
prerequisite before the exact set can be offered to unmodified main builds.

## Inputs and run

Use your own matching stock client Data, Python 3.12, PowerShell 7 with Windows
System.Drawing, and Blender 4.5.17 LTS for Windows x64. Obtain the pinned free
CC0 [Modular Fort 01](https://polyhaven.com/a/modular_fort_01) source mesh and
[Stone Tiles 02](https://polyhaven.com/a/stone_tiles_02) scan via the official
locations in official-scan-sources.json. Keep the GLTF and its companion BIN
and textures together. The scripts validate all input and expected output
SHA-256 hashes. A new nonexistent work path is mandatory. Do not run optimized
Python: some intermediate geometry validation uses assertions.

    python build-ring-proof.py --stock-data "path-to-stock-Data" --fort "folder-containing-fort-gltf" --stone "path-to-stone_tiles_02.jpg" --blender "path-to-blender.exe" --powershell "path-to-pwsh.exe" --work "new-empty-path"

The generated proof.json reports the three variant models, three base-model
bindings, four used textures, the local lightmap and the standalone ring
placement file. The eight distant stock wall records stay unchanged. Only the
visual type byte changes on 37 eligible wall records; 22 receive the three new
variants. The small light correction is four authored falloffs affecting
exactly 35 of 65,536 samples on the east/west moat, not a global filter.
A future validated isolated runtime must remove its own stock TerrainLight.OZJ
copy before using the reconstructed OZB. This builder does not do that.
All outputs are disposable; delete only the freshly generated proof workspace
to discard it. No change is applied to an installed client or server.

## Review evidence and limits

The geometry recipe, restrained material binding and isolated lightmap
are reproducible separately from the north-gate pilot. The prototype
client can be used to review the geometry and gameplay passage in an isolated
runtime. This does not constitute a clean-upstream loader validation. Native
before/after evidence for a render-facing review belongs in the PR body.

## Integrated ring: replace ornamental recesses with masonry

The optional revision in this folder infills the large decorative blind arches
and keeps the narrow, sealed arrow slits on their existing sections. It edits
only the wall meshes in three models. The west gate shares a file with one of
these wall sections; its gate meshes and the skeleton remain unchanged. No
terrain, object placement, bridge, collision, or lighting files are written.

Run with Blender 4.5.17 LTS on the three **pre-infill integrated test-fixture**
models, not the stock client or the standalone proof generated above:

    blender --background --factory-startup --python-exit-code 1 --python remove-blind-arches.py -- INTEGRATED_OBJECT1 NEW_OUTPUT

The integrated input fixture is not shipped with this example. The revision
pins all three input and output hashes and refuses stock or different inputs.
It does not add model aliases to the stock client or install any files.
