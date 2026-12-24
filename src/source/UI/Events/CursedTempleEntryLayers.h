#pragma once

// A server which runs one Illusion Temple for every level can say so here, and the entrance window then offers that
// one entrance instead of the six level bands, without editing the window itself.
namespace UI::CursedTemple
{
struct SingleEntrance
{
    int temple;              // the number sent with the enter request
    int minimumLevel;        // masters are always let in
    const wchar_t* levels;   // who may enter, e.g. "Level 220-400 and Master Level"
};

// Returns the single entrance, or null when this layer has nothing to say. Both the pointer and its text must stay
// valid after the call. Called every frame the window shows, so it must be cheap.
using SingleEntranceLayer = const SingleEntrance* (*)();

// Layers are asked in the order they were added; the first entrance wins. Returns the number to remove it with.
int AddSingleEntranceLayer(SingleEntranceLayer layer);
void RemoveSingleEntranceLayer(int id);

// The first layer's entrance, or null.
const SingleEntrance* FindSingleEntrance();
} // namespace UI::CursedTemple
