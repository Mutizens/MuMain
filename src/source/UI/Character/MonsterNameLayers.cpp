#include "stdafx.h"

#include "UI/Character/MonsterNameLayers.h"

#include <utility>
#include <vector>

namespace UI::Character
{
namespace
{
using Entry = std::pair<int, MonsterNameLayer>;

// Filled by static initialisers of other files, so it is made on first use.
std::vector<Entry>& Layers()
{
    static std::vector<Entry> layers;
    return layers;
}
} // namespace

int AddMonsterNameLayer(MonsterNameLayer layer)
{
    static int lastId = 0;
    Layers().emplace_back(++lastId, layer);
    return lastId;
}

void RemoveMonsterNameLayer(int id)
{
    std::erase_if(Layers(), [id](const Entry& entry) { return entry.first == id; });
}

const wchar_t* FindLayerMonsterName(const CHARACTER& monster)
{
    for (const auto& [id, layer] : Layers())
    {
        if (layer == nullptr)
            continue;
        if (const wchar_t* name = layer(monster))
            return name;
    }
    return nullptr;
}
} // namespace UI::Character
