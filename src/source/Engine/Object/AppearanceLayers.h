#pragma once

#include <span>
#include <string_view>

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

// How a character's mount is drawn: the model it is drawn and animated with, and a render style and an effect of
// Data/Effects by name, as a monster's looks (docs/monster-data.md "Looks"). An empty name is none. The model must
// have the bones and actions of the mount's own: the game keeps moving, animating and riding it as its own type.
struct MountLook
{
    int model = -1;
    std::string_view renderStyle;
    std::string_view effect;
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
    // The look of the character's mount; `look.model` comes as the mount's own type, without looks. A layer changes
    // what it wants: the model, if changed, is drawn with the names given, in place of the mount's own drawing and
    // effects. Called while drawing and updating the mount: it must be cheap, and the names must outlive the call.
    void (*mountLook)(const CHARACTER& character, MountLook& look) = nullptr;
    // How far above its usual height the rider of the character's mount sits now (negative: lower), for a mount
    // look whose saddle is not where its own type's is. The mount stays on the ground. Called every frame: cheap.
    float (*riderLift)(const CHARACTER& character) = nullptr;
    // The speed the rider of the character's mount moves at, given the one its mount's type has (returned as it
    // is: no change). Called every frame: cheap.
    float (*riderSpeed)(const CHARACTER& character, float speed) = nullptr;
    // The name of the character's mount, for a mount look that is not its type's own (nullptr: no change). The
    // text must outlive the call.
    const wchar_t* (*mountName)(const CHARACTER& character) = nullptr;
};

// Layers are told in the order they were added; each wing model is the one the layer before returned. A layer must
// not add or remove layers while it is called. Returns the number to remove it with.
int AddAppearanceLayer(const AppearanceLayer& layer);
void RemoveAppearanceLayer(int id);

void NotifyAppearanceRead(CHARACTER& character, std::span<const unsigned char> appearance);
void NotifyAppearanceItemChanged(CHARACTER& character, const AppearanceItemChange& change);
int DrawnWingModel(const CHARACTER& character, int model);
MountLook DrawnMountLook(const CHARACTER& character, int model);
float DrawnRiderLift(const CHARACTER& character);
float DrawnRiderSpeed(const CHARACTER& character, float speed);
// The name a layer gives the character's mount (the first one that does), or nullptr.
const wchar_t* DrawnMountName(const CHARACTER& character);
} // namespace Engine::Characters
