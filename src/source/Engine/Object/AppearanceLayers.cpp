#include "stdafx.h"

#include "Engine/Object/AppearanceLayers.h"

#include <algorithm>
#include <utility>
#include <vector>

namespace Engine::Characters
{
namespace
{
using Entry = std::pair<int, AppearanceLayer>;

// Filled by static initialisers of other files, so it is made on first use.
std::vector<Entry>& Layers()
{
    static std::vector<Entry> layers;
    return layers;
}
} // namespace

int AddAppearanceLayer(const AppearanceLayer& layer)
{
    static int lastId = 0;
    Layers().emplace_back(++lastId, layer);
    return lastId;
}

void RemoveAppearanceLayer(int id)
{
    std::erase_if(Layers(), [id](const Entry& entry) { return entry.first == id; });
}

void NotifyAppearanceRead(CHARACTER& character, std::span<const unsigned char> appearance)
{
    for (const auto& [id, layer] : Layers())
    {
        if (layer.appearanceRead != nullptr)
            layer.appearanceRead(character, appearance);
    }
}

void NotifyAppearanceItemChanged(CHARACTER& character, const AppearanceItemChange& change)
{
    for (const auto& [id, layer] : Layers())
    {
        if (layer.itemChanged != nullptr)
            layer.itemChanged(character, change);
    }
}

int DrawnWingModel(const CHARACTER& character, int model)
{
    for (const auto& [id, layer] : Layers())
    {
        if (layer.wingModel != nullptr)
            model = layer.wingModel(character, model);
    }
    return model;
}
} // namespace Engine::Characters
