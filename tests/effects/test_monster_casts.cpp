#include "stdafx.h"
#include "doctest.h"

#include "CastData.h"
#include "EffectRecorder.h"
#include "EffectTestData.h"
#include "LifetimeBaseline.h"
#include "PinnedWorld.h"

#include "Data/GameData/MonsterData/MonsterAttacks.h"
#include "Data/GameData/MonsterData/MonsterDatabase.h"
#include "Data/GameData/MonsterData/MonsterDefinition.h"
#include "Data/GameData/MonsterData/MonsterKind.h"

#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <string>
#include <vector>

// Monster attacks and skills recorded whole (docs/effect-system.md, cast recordings): the server's packet, the
// monster's action and everything it draws until it stands again, as the skill casts record a player's. A monster's
// look moving into effect systems and cues keeps these recordings.
using namespace EffectRecorder;

namespace
{
constexpr const char* MonsterDrawsHeader =
    "# What each monster attack and skill draws (tests/effects/test_monster_casts.cpp): one line per cast, its\n"
    "# description, a tab, then the digest of every draw of every frame, the characters' meshes with them\n"
    "# (EffectRecorder::RecordMonsterCast). MU_EFFECT_RECORDER_WRITE=1 writes it anew from the current code.\n";
constexpr const char* MonsterStateHeader =
    "# What each monster attack and skill does to the monster and the hero, and the sounds it plays, frame by frame\n"
    "# (tests/effects/test_monster_casts.cpp): one line per cast, its description, a tab, then the digest of the\n"
    "# record. MU_EFFECT_RECORDER_WRITE=1 writes it anew from the current code.\n";
const LifetimeBaseline::File DrawsBaseline{MU_MONSTER_CAST_DRAWS_BASELINE, MonsterDrawsHeader};
const LifetimeBaseline::File StateBaseline{MU_MONSTER_CAST_STATE_BASELINE, MonsterStateHeader};

// What the server has each monster and trap do to the hero, on the first map its data names (Lorencia without one):
// its normal attack, each monster skill its attacks there name (0x69) and each player skill (0x19 and 0x1E). Grouped
// by monster, in number order.
std::vector<std::vector<MonsterCastCall>> MonsterCasts()
{
    CastData::LoadMonsterData();
    std::vector<const Data::Monsters::MonsterDefinition*> monsters = g_MonsterDatabase.GetAll();
    std::ranges::sort(monsters, {}, &Data::Monsters::MonsterDefinition::number);
    std::vector<std::vector<MonsterCastCall>> casts;
    for (const Data::Monsters::MonsterDefinition* monster : monsters)
    {
        if (monster->kind != Data::Monsters::MonsterKind::Monster && monster->kind != Data::Monsters::MonsterKind::Trap)
            continue;
        MonsterCastCall call;
        call.monster = monster->number;
        if (!monster->maps.empty())
        {
            call.map = monster->maps.front().map;
            call.stage = monster->maps.front().stage;
        }
        std::vector<MonsterCastCall>& its = casts.emplace_back();
        call.packet = MonsterPacket::Attack;
        its.push_back(call);
        const std::optional<Data::Monsters::MonsterAttacks>& attacks =
            Data::Monsters::GetAttacksOnMap(*monster, call.map, call.stage);
        if (!attacks)
            continue;
        for (const Data::Monsters::MonsterAttackEntry& entry : attacks->monsterSkills)
        {
            call.packet = MonsterPacket::MonsterSkill;
            call.skill = entry.first;
            its.push_back(call);
        }
        for (const Data::Monsters::MonsterAttackEntry& entry : attacks->skills)
        {
            call.skill = entry.first;
            for (const MonsterPacket packet : {MonsterPacket::Magic, MonsterPacket::Area})
            {
                call.packet = packet;
                its.push_back(call);
            }
        }
    }
    return casts;
}

// The frame factors 1.0 and 0.5 in slot pattern A: the casts start from empty pools.
std::vector<Conditions> CastConditions()
{
    std::vector<Conditions> conditions;
    for (const Conditions& each : AllConditions())
    {
        if (each.pattern == SlotPattern::A)
            conditions.push_back(each);
    }
    return conditions;
}

// The casts of every parts-th monster from the part's on, so a monster's model opens in one part.
void ForEachMonsterCast(int part, int parts,
                        const std::function<void(const std::string&, const MonsterCastCall&, const Conditions&)>& visit)
{
    const std::vector<std::vector<MonsterCastCall>> monsters = MonsterCasts();
    for (size_t index = static_cast<size_t>(part); index < monsters.size(); index += static_cast<size_t>(parts))
    {
        for (const MonsterCastCall& call : monsters[index])
        {
            for (const Conditions& conditions : CastConditions())
            {
                const std::string description = Describe(call, conditions);
                // Named in what a failure reports, and with MU_SKILL_CAST_PROGRESS=1 as it starts: a crash names no
                // cast.
                INFO(description);
                if (std::getenv("MU_SKILL_CAST_PROGRESS") != nullptr)
                    std::fprintf(stderr, "recording %s\n", description.c_str());
                visit(description, call, conditions);
            }
        }
    }
}

std::vector<std::string> PathsWith(const Record& record, std::string_view part)
{
    std::vector<std::string> paths;
    for (const RecordedValue& value : record)
    {
        if (value.path.find(part) != std::string::npos)
            paths.push_back(value.path + " = " + value.value);
    }
    return paths;
}
} // namespace

TEST_CASE("A monster's attack plays its attack action and ends when it stands again [effects][casts]")
{
    EffectTestData::BuildShippedRegistry();
    MonsterCastCall call;
    call.monster = 0; // Bull Fighter, on Lorencia
    Record draws;
    const Record record = RecordMonsterCast(call, Conditions{}, &draws);
    INFO(ToText(record).substr(0, 4000));
    CHECK_FALSE(Find(record, "truncated").has_value());
    CHECK_FALSE(PathsWith(record, "caster.Object.CurrentAction").empty());
    // The monster is in view: its meshes are drawn with what the attack draws.
    CHECK(std::ranges::any_of(draws, [](const RecordedValue& draw) { return draw.value.starts_with("mesh"); }));
}

TEST_CASE("A monster's attack gives the same record and draws after other monsters' attacks [effects][casts]")
{
    EffectTestData::BuildShippedRegistry();
    MonsterCastCall budgeDragon;
    budgeDragon.monster = 2; // on Lorencia
    MonsterCastCall gorgon;
    gorgon.monster = 18;
    gorgon.map = 1; // Dungeon
    MonsterCastCall stoneGolem;
    stoneGolem.monster = 32;
    stoneGolem.map = 3; // Noria
    for (const MonsterCastCall& cast : {budgeDragon, stoneGolem})
    {
        INFO(cast.monster);
        Record firstDraws;
        const Record first = RecordMonsterCast(cast, Conditions{}, &firstDraws);
        RecordMonsterCast(gorgon, Conditions{});
        RecordMonsterCast(stoneGolem.monster == cast.monster ? budgeDragon : stoneGolem, Conditions{});
        Record againDraws;
        const Record again = RecordMonsterCast(cast, Conditions{}, &againDraws);
        CHECK(ToText(Compare(first, again)).empty());
        CHECK(ToText(Compare(firstDraws, againDraws)).empty());
    }
}

// A monster model's sounds have numbers in the order the process first asked for their files: a recording names them
// by file, or a part run would record other numbers than the whole run.
TEST_CASE("A monster's attack records its model's sounds by their files [effects][casts]")
{
    EffectTestData::BuildShippedRegistry();
    MonsterCastCall darkKnight;
    darkKnight.monster = 10;
    darkKnight.map = 1; // Dungeon
    const Record record = RecordMonsterCast(darkKnight, Conditions{});
    const std::vector<std::string> sounds = PathsWith(record, "sounds");
    INFO(sounds.size());
    CHECK(std::ranges::any_of(sounds, [](const std::string& sound)
                              { return sound.find("= play data/sound/") != std::string::npos; }));
}

// A monster the game cannot show as itself glows, its glow pulsing on the unknown monsters' clock: the recording pins
// it, as the game's other clocks, so a recording does not depend on when it ran.
TEST_CASE("An unknown monster's attack draws the same when recorded again [effects][casts]")
{
    EffectTestData::BuildShippedRegistry();
    MonsterCastCall unknown;
    unknown.monster = 76; // Phoenix Darkness Shield: shown with the unknown monsters' look
    Record firstDraws;
    RecordMonsterCast(unknown, Conditions{}, &firstDraws);
    Record againDraws;
    RecordMonsterCast(unknown, Conditions{}, &againDraws);
    CHECK(ToText(Compare(firstDraws, againDraws)).empty());
}

// A model is drawn where its object stands, by the fight: an origin no code set reads what the stack held, which
// differs between runs and platforms (the Linux baselines of these two never held: the poison golem's stones).
TEST_CASE("An unknown monster's attack draws its models by the fight [effects][casts]")
{
    EffectTestData::BuildShippedRegistry();
    for (const auto& [number, map] : {std::pair{293, 31}, std::pair{303, 0}})
    {
        MonsterCastCall unknown;
        unknown.monster = number;
        unknown.map = map;
        Record draws;
        RecordMonsterCast(unknown, Conditions{}, &draws);
        for (const RecordedValue& draw : draws)
        {
            const std::size_t at = draw.value.find(" origin=");
            if (at == std::string::npos)
                continue;
            float x = 0.f;
            float y = 0.f;
            REQUIRE(std::sscanf(draw.value.c_str() + at + 8, "%g,%g", &x, &y) == 2);
            INFO("monster " << number << ", " << draw.path << ": " << draw.value);
            // Within 25 tiles of the hero, who stands two tiles from the monster.
            constexpr float Reach = 25.f * TERRAIN_SCALE;
            CHECK(std::abs(x - PinnedWorld::HeroTileX * TERRAIN_SCALE) < Reach);
            CHECK(std::abs(y - PinnedWorld::HeroTileY * TERRAIN_SCALE) < Reach);
        }
    }
}

// A model's textures have numbers in the order the process loaded them (from BITMAP_NONAMED_TEXTURES_BEGIN on): a
// recording names them by file, or a part run would record other numbers than the whole run.
TEST_CASE("A monster's attack records its model's textures by their files [effects][casts]")
{
    EffectTestData::BuildShippedRegistry();
    MonsterCastCall monster;
    monster.monster = 49;
    monster.map = 7; // Atlans
    Record draws;
    RecordMonsterCast(monster, Conditions{}, &draws);
    bool byFile = false;
    for (const RecordedValue& draw : draws)
    {
        INFO(draw.value);
        for (size_t at = draw.value.find(" texture="); at != std::string::npos;
             at = draw.value.find(" texture=", at + 1))
        {
            const std::string value = draw.value.substr(at + 9, draw.value.find(' ', at + 9) - (at + 9));
            if (!value.empty() && (std::isdigit(static_cast<unsigned char>(value[0])) || value[0] == '-'))
                CHECK(std::stoll(value) < BITMAP_NONAMED_TEXTURES_BEGIN);
            else
                byFile = true;
        }
    }
    CHECK(byFile);
}

// MU_EFFECT_RECORDER_WRITE=1 writes the baselines anew from the current code.
TEST_CASE("The monster cast baselines have one line per recorded cast [effects][casts]")
{
    if (std::getenv("MU_EFFECT_RECORDER_WRITE") != nullptr)
    {
        EffectTestData::BuildShippedRegistry();
        std::vector<std::pair<std::string, std::string>> drawLines;
        std::vector<std::pair<std::string, std::string>> stateLines;
        ForEachMonsterCast(
            0, 1,
            [&](const std::string& description, const MonsterCastCall& call, const Conditions& conditions)
            {
                Record draws;
                const Record record = RecordMonsterCast(call, conditions, &draws);
                stateLines.emplace_back(description, LifetimeBaseline::ValueOf(record));
                drawLines.emplace_back(description, LifetimeBaseline::ValueOf(draws));
            });
        DrawsBaseline.Write(drawLines);
        StateBaseline.Write(stateLines);
        return;
    }
    std::vector<std::string> casts;
    ForEachMonsterCast(0, 1, [&casts](const std::string& description, const MonsterCastCall&, const Conditions&)
                       { casts.push_back(description); });
    for (const LifetimeBaseline::File* file : {&DrawsBaseline, &StateBaseline})
    {
        const LifetimeBaseline::Lines expected = file->ReadBaseline();
        CHECK(expected.size() == casts.size());
        for (const std::string& cast : casts)
            CHECK_MESSAGE(expected.contains(cast), cast);
    }
}

namespace
{
// The baselines are checked in this many parts, each a test case of its own, so each stays within the test timeout.
constexpr int CastParts = 16;

void CheckMonsterCasts(int part)
{
    if (std::getenv("MU_EFFECT_RECORDER_WRITE") != nullptr)
        return;
    EffectTestData::BuildShippedRegistry();
    LifetimeBaseline::Checker drawsChecker(DrawsBaseline);
    LifetimeBaseline::Checker stateChecker(StateBaseline);
    ForEachMonsterCast(part, CastParts,
                       [&](const std::string& description, const MonsterCastCall& call, const Conditions& conditions)
                       {
                           Record draws;
                           const std::uint64_t unnamed = PinnedWorld::UnnamedDrawKeys();
                           const Record record = RecordMonsterCast(call, conditions, &draws);
                           drawsChecker.Check(description, draws);
                           stateChecker.Check(description, record);
                           CHECK_MESSAGE(PinnedWorld::UnnamedDrawKeys() == unnamed,
                                         description
                                             << " drew random values keyed by an object the recording cannot name");
                       });
}
} // namespace

#define MU_MONSTER_CAST_PART(part)                                                                                     \
    TEST_CASE("Monster casts of part " #part " of 16 draw as recorded [effects][casts]")                               \
    {                                                                                                                  \
        CheckMonsterCasts(part - 1);                                                                                   \
    }

MU_MONSTER_CAST_PART(1)
MU_MONSTER_CAST_PART(2)
MU_MONSTER_CAST_PART(3)
MU_MONSTER_CAST_PART(4)
MU_MONSTER_CAST_PART(5)
MU_MONSTER_CAST_PART(6)
MU_MONSTER_CAST_PART(7)
MU_MONSTER_CAST_PART(8)
MU_MONSTER_CAST_PART(9)
MU_MONSTER_CAST_PART(10)
MU_MONSTER_CAST_PART(11)
MU_MONSTER_CAST_PART(12)
MU_MONSTER_CAST_PART(13)
MU_MONSTER_CAST_PART(14)
MU_MONSTER_CAST_PART(15)
MU_MONSTER_CAST_PART(16)
