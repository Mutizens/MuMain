# Lorencia market stall orientation study

This opt-in review recipe moves the open bakery stall to the right of the smithy in
the Lorencia test scene, with the bread counter in front of the canopy. It rotates
and translates only the three static meshes for the stall. The forge, rig,
materials, map placements, gameplay and default client are unchanged.

## Reproduce the local preview

This is a **source-only art study**, not a stock installation or a content pack.
It requires the locally assembled open-canopy `House03.bmd` study and its existing
textures (`MuStallWeave`, `LhztOak`, and `MuStallGoods`). The input is not the stock
`House03.bmd`; the prerequisite scene is not published by this change. The script
refuses all other inputs and refuses to overwrite a file.

```sh
python build-preview.py path/to/local/open-canopy/House03.bmd path/to/new/House03.bmd
```

The command verifies that the generated model matches the approved preview
byte-for-byte. In a separate local test client with the same preview assets, use
the result as `Data/Object1/House03.bmd`. Removing the local replacement restores
the preceding study. Neither model nor texture files are distributed here.

## Verified on Windows

Both captures are 1920 × 1080 at Lorencia (115,142), same camera and character,
with the earlier art overlays present on both sides. The immediate before image
has the stall already on the right, but facing the other way. The after image is
the 180-degree turn. The market approach (131,134) ↔ (131,138) and smithy approach
(119,142) ↔ (116,141) worked both ways; original test assets were restored.
No stock-only test, standalone asset pack, other platform or public-server test.
