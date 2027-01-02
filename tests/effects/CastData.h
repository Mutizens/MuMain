#pragma once

#include "Data/GameData/ItemData/ItemStructs.h"

#include <span>

namespace PinnedWorld
{
struct World;
}

// The shipped data a skill cast recording plays with (docs/effect-system.md, cast recordings), read once: the start-up
// tables, which an armed character's stance and its skills read, and the models drawn from their files: the player's
// skeleton and actions, the class bodies and the weapons. Their bones place what a cast spawns, so they are shared into
// the recording's model slots; every other slot keeps the recorders' stand-ins.
namespace CastData
{
// Loads, once, the shipped start-up data a character's play reads (the items, the buffs, the skills, the master skills
// and the skill casts, as OpenBasicDataSteps loads them; the sound files and events), makes the buff system as WinMain
// does and creates the game's windows, auto attack off (the hero's press reads them). Returns the item table the item
// data filled, for ItemAttribute while a recording plays. A file that does not load fails the test.
ITEM_ATTRIBUTE* LoadStartUpData();
// Loads, once, the shipped monster list, model list and sound sets, as OpenMonsterData loads them, for the monster
// casts (EffectRecorder::RecordMonsterCast).
void LoadMonsterData();
// Opens the models the monster's entry names on the server map and stage (its model there and its random variants'),
// as its creation opens them (Setup::OpenModel), with the models of a monster the game cannot show as itself
// (Unknown::Create), and shares them into the world's slots, so the creation finds them open. One monster's models
// stay opened at a time: opening another's releases them.
void ShareMonsterInto(PinnedWorld::World& world, int number, int map, int stage);
// Makes the monster as the server's 0x13 does (CreateMonster), its files read from the client folder.
CHARACTER* MakeMonster(int number, int tileX, int tileY, int key);

// Shares into the world's model slots the player model (MODEL_PLAYER, set up as OpenPlayers does), the body parts of
// `baseClass` at every stage and the models of `itemTypes` (Data::Items::MakeItemType; -1 is skipped), opening each
// file on first use. A file that does not open fails the test.
void ShareInto(PinnedWorld::World& world, int baseClass, std::span<const int> itemTypes);
} // namespace CastData
