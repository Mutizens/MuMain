#pragma once

// A place for a server to give a map the falling weather of another of the game's maps (Devias' snow over Lorencia in
// winter), without editing the weather itself. It changes only what falls: the leaves, the snow and their textures.
namespace World::MapInfra
{
struct MapWeather
{
    // The map whose weather is shown. Negative: this layer leaves the map as it is.
    int map = -1;
    // How much falls, against what falls on that map itself (2: twice as much). The game's limit of pieces still holds.
    float amount = 1.f;
    // How large each piece of snow is drawn, against that map's own.
    float size = 1.f;
};

// Asked when the map loads (the textures) and on every frame (the particles): it must be cheap, and its answer for a
// map must not change while the player is in it.
using MapWeatherLayer = MapWeather (*)(int mapId);

// Layers are asked in the order they were added; the first answer wins. Returns the number to remove it with.
int AddMapWeatherLayer(MapWeatherLayer layer);
void RemoveMapWeatherLayer(int id);

// The weather mapId shows: the first layer's answer, or mapId's own (as much and as large as it is).
MapWeather WeatherOf(int mapId);
// The map of WeatherOf(mapId).
int WeatherMapOf(int mapId);
} // namespace World::MapInfra
