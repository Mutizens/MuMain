#include "stdafx.h"

#include "Render/Drawing/WorldDrawLayers.h"

#include <utility>
#include <vector>

namespace Render::Drawing
{
namespace
{
using Entry = std::pair<int, WorldDrawLayer>;

// Filled by static initialisers of other files, so it is made on first use.
std::vector<Entry>& Layers()
{
    static std::vector<Entry> layers;
    return layers;
}
} // namespace

int AddWorldDrawLayer(WorldDrawLayer layer)
{
    static int lastId = 0;
    Layers().emplace_back(++lastId, layer);
    return lastId;
}

void RemoveWorldDrawLayer(int id)
{
    std::erase_if(Layers(), [id](const Entry& entry) { return entry.first == id; });
}

void DrawWorldLayers()
{
    if (Layers().empty())
        return;
    EffectDrawing::EffectDrawer& out = EffectDrawing::ActiveEffectDrawer();
    // A copy, as a layer may remove itself while it draws; kept, so a frame allocates nothing.
    static std::vector<Entry> layers;
    layers.assign(Layers().begin(), Layers().end());
    bool drew = false;
    for (const auto& [id, layer] : layers)
    {
        if (layer == nullptr)
            continue;
        layer(out);
        drew = true;
    }
    if (drew)
        out.SetState({.depthTest = EffectDrawing::Toggle::On, .additiveTexture = EffectDrawing::Toggle::Off});
}
} // namespace Render::Drawing
