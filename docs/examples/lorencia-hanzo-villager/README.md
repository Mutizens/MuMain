# Optional Lorencia Hanzo preview

Preview of the Lorencia blacksmith character only. This example does not
change the default client, placement, collision, forge building, shop
inventory, server files, or lighting. The anvil, billet and hammer are parts
of the blacksmith model and move or stay put as appropriate.

## Try it locally

1. Build MuMain and make a separate disposable copy of its runtime.
2. Copy the three files under this example's `Data/NPC/` into that copy's
   `Data/NPC/`, replacing the copy of `Smith01.bmd`. Do not modify a normal
   installation. The files are self-contained; no other Lorencia art example
   or model alias is required.
   Run `python verify_preview.py` to check the packaged files or pass the
   disposable runtime's `Data/NPC/` directory to verify the installed copy.
3. On a local OpenMU server, visit Hanzo in Lorencia. Confirm the model and
   hammer are visible, watch a strike at the anvil, then click Hanzo to open
   his shop. Do not copy these files to a shared server or release.
4. Discard the disposable test copy to return to the unmodified client.

| File | Purpose |
| --- | --- |
| `Smith01.bmd` | Rebuilt character mesh, proportions, rig and worked-iron animation; existing action slots and strike effect point retained. |
| `fvbody.OZJ` | Original costume texture adapted to the runtime; 2048 × 2048, with the client's 2× MUX marker. |
| `fvprops.OZJ` | 256 × 256 prop material atlas. |

No changes to the executable are required. The matched captures in the PR
use the same isolated Windows Release client, OpenMU scenario, character,
camera, resolution and forge scenery. The built-in Hanzo from the PR base
is used for Before and these three files for After. The shared demo scenery
is not part of this example.

## Provenance

* [Fantasy Villager](https://sketchfab.com/3d-models/fantasy-villager-1154cacb04ef4057ba379138532bcb51)
  by Galaxy Abundant, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
  The source listing identifies the model as AI-generated. The adaptation
  removes the staff, cleans and reduces the mesh, adds rig weights, models the
  forging props, animates the strike, and converts the character and the
  texture to MuMain formats. The original source GLB is not included.
  The adapted character mesh and its texture are provided under CC BY 4.0.
* Skeleton naming and mapping were based on [Universal Base Characters](https://quaternius.com/packs/universalbasecharacters.html)
  by Quaternius ([CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)).
  No Quaternius character mesh is included.
