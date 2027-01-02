#include "stdafx.h"

#include "World/MapInfra/MapWeatherLayers.h"

#include <utility>
#include <vector>

namespace World::MapInfra
{
namespace
{
using Entry = std::pair<int, MapWeatherLayer>;

// Filled by static initialisers of other files, so it is made on first use.
std::vector<Entry>& Layers()
{
    static std::vector<Entry> layers;
    return layers;
}
} // namespace

int AddMapWeatherLayer(MapWeatherLayer layer)
{
    static int lastId = 0;
    Layers().emplace_back(++lastId, layer);
    return lastId;
}

void RemoveMapWeatherLayer(int id)
{
    std::erase_if(Layers(), [id](const Entry& entry) { return entry.first == id; });
}

MapWeather WeatherOf(int mapId)
{
    for (const auto& [id, layer] : Layers())
    {
        if (layer == nullptr)
            continue;
        if (const MapWeather weather = layer(mapId); weather.map >= 0)
            return weather;
    }
    return {.map = mapId};
}

int WeatherMapOf(int mapId)
{
    return WeatherOf(mapId).map;
}
} // namespace World::MapInfra
