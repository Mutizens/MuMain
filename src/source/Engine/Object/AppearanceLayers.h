#pragma once

#include <span>

class CHARACTER;

// A place to change how characters look from what the server sends: for servers which put more into the appearance
// data (costumes, wing looks, ...), without editing the packet handlers or the character drawing.
namespace Engine::Characters
{
// One equipment slot of a character that changed (packet 0x25), as the server sent it. Group 0xFF: the slot is empty.
struct AppearanceItemChange
{
    int slot;
    int group;
    int number;
    int level;
};

// Every member is optional.
struct AppearanceLayer
{
    // The extended appearance of a character was read (it came into view, the character list, a preview). The
    // character already has what the game itself takes from these bytes.
    void (*appearanceRead)(CHARACTER& character, std::span<const unsigned char> appearance) = nullptr;
    // One equipment slot of a character changed; the game has applied it.
    void (*itemChanged)(CHARACTER& character, const AppearanceItemChange& change) = nullptr;
    // The model the character's wings are drawn and animated with; -1 for none. The game's rules (speed, flying,
    // cloth) keep reading the type of the part. Called while drawing: it must be cheap.
    int (*wingModel)(const CHARACTER& character, int model) = nullptr;
};

// Layers are told in the order they were added; each wing model is the one the layer before returned. A layer must
// not add or remove layers while it is called. Returns the number to remove it with.
int AddAppearanceLayer(const AppearanceLayer& layer);
void RemoveAppearanceLayer(int id);

void NotifyAppearanceRead(CHARACTER& character, std::span<const unsigned char> appearance);
void NotifyAppearanceItemChanged(CHARACTER& character, const AppearanceItemChange& change);
int DrawnWingModel(const CHARACTER& character, int model);
} // namespace Engine::Characters
