#pragma once

#include "Render/Effects/EffectDraw.h"

// A place for a server to draw its own things in the world (a fence of light round an event's ground, a marker over a
// spot), without editing the world pass. A layer is a function the pass calls once a frame, after the effects and
// before the sprites, with the world's camera, matrices and depth buffer: what it draws is hidden by the terrain,
// the objects and the characters in front of it, as an effect is.
//
// The contract of a layer:
//  - it draws through `out` (Render::EffectDrawing): so it is also recorded when the pass is drawn later;
//  - it sets the state it needs first (an EffectState: blend, depth mask, texture), as an effect does, and may leave
//    the blend, the depth mask, the cull face and the bound texture changed, as an effect may;
//  - it leaves the matrices as it found them, and turns the depth test off or the additive texture on only for its
//    own draws: DrawWorldLayers turns the depth test back on and the texture back to modulating after the layers;
//  - it is cheap: no file or network work, and the vertices it hands over may be gone once the call returns.
// Nothing changes without a layer: DrawWorldLayers then makes no call at all.
namespace Render::Drawing
{
using WorldDrawLayer = void (*)(Render::EffectDrawing::EffectDrawer& out);

// Layers draw in the order they were added. Returns the number to remove it with.
int AddWorldDrawLayer(WorldDrawLayer layer);
void RemoveWorldDrawLayer(int id);

// The world pass: every layer, then the state they may have changed back (see above).
void DrawWorldLayers();
} // namespace Render::Drawing
