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

MountLook DrawnMountLook(const CHARACTER& character, int model)
{
    MountLook look{.model = model};
    for (const auto& [id, layer] : Layers())
    {
        if (layer.mountLook != nullptr)
            layer.mountLook(character, look);
    }
    return look;
}

float DrawnRiderLift(const CHARACTER& character)
{
    float lift = 0.f;
    for (const auto& [id, layer] : Layers())
    {
        if (layer.riderLift != nullptr)
            lift += layer.riderLift(character);
    }
    return lift;
}

float DrawnRiderSpeed(const CHARACTER& character, float speed)
{
    for (const auto& [id, layer] : Layers())
    {
        if (layer.riderSpeed != nullptr)
            speed = layer.riderSpeed(character, speed);
    }
    return speed;
}

const wchar_t* DrawnMountName(const CHARACTER& character)
{
    for (const auto& [id, layer] : Layers())
    {
        if (layer.mountName == nullptr)
            continue;
        if (const wchar_t* name = layer.mountName(character); name != nullptr)
            return name;
    }
    return nullptr;
}
} // namespace Engine::Characters
