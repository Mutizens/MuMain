#pragma once

class CHARACTER;

// A place for servers which tell the client more about their monsters (a level, a rank) to say it with the name of the
// selected monster, without editing the name window.
namespace UI::Character
{
// Returns the text to show instead of the monster's name, or null to leave it to the next layer. The text must stay
// valid after the call (a literal, or a string the layer keeps). Called every frame the name shows, so it must be
// cheap.
using MonsterNameLayer = const wchar_t* (*)(const CHARACTER& monster);

// Layers are asked in the order they were added; the first text wins. Returns the number to remove it with.
int AddMonsterNameLayer(MonsterNameLayer layer);
void RemoveMonsterNameLayer(int id);

// The first layer's text for this monster, or null.
const wchar_t* FindLayerMonsterName(const CHARACTER& monster);
} // namespace UI::Character
