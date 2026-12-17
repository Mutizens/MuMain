# Lorencia paving v4

Optional visual overlay for World1. Two original 512 x 512 procedural textures only.
Use Python 3.10+ from this unpacked directory in PowerShell.

    python overlay.py
    python overlay.py --install ..\Lorencia-v4-overlay

The first command checks the embedded SHA-256 values. The second checks both
inputs before creating a new folder under an existing trusted parent, writes only
the two Data/World1 files with exclusive creation and verifies the result.
Existing destinations are refused. If interrupted, discard the incomplete overlay.
This produces a staging directory. To preview, use a throwaway copy of the
client, with the original maps installed. Copy only the two staged OZJ files to
that copy's Data/World1. Do not copy them into the normal game installation.
Deleting the throwaway copy or restoring its two original OZJ files reverts the
preview. No default game assets, terrain height, attributes or collision are
changed by this example. The script never configures or starts the client.

## Reproduce and compare

With Blender 4.5.17 LTS Windows x64 on PATH, run

    blender -b --factory-startup --python-exit-code 1 -P reproduce.py

This regenerates both JPEG payloads in temporary storage with fixed seeds 401
and 402, adds the 24-byte format prefixes, and checks exact byte equality.
No game files are required. Other JPEG encoder builds may produce different bytes.
