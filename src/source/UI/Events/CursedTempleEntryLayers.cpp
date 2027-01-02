#include "stdafx.h"

#include "UI/Events/CursedTempleEntryLayers.h"

#include <utility>
#include <vector>

namespace UI::CursedTemple
{
namespace
{
using Entry = std::pair<int, SingleEntranceLayer>;

// Filled by static initialisers of other files, so it is made on first use.
std::vector<Entry>& Layers()
{
    static std::vector<Entry> layers;
    return layers;
}
} // namespace

int AddSingleEntranceLayer(SingleEntranceLayer layer)
{
    static int lastId = 0;
    Layers().emplace_back(++lastId, layer);
    return lastId;
}

void RemoveSingleEntranceLayer(int id)
{
    std::erase_if(Layers(), [id](const Entry& entry) { return entry.first == id; });
}

const SingleEntrance* FindSingleEntrance()
{
    for (const auto& [id, layer] : Layers())
    {
        if (layer == nullptr)
            continue;
        if (const SingleEntrance* entrance = layer())
            return entrance;
    }
    return nullptr;
}
} // namespace UI::CursedTemple
