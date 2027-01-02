#include "stdafx.h"
#include "doctest.h"

#include "DrawRecorder.h"
#include "EffectRecorder.h"
#include "EffectTestData.h"
#include "LifetimeBaseline.h"
#include "PinnedWorld.h"

#include "Data/GameData/ItemData/ItemType.h"
#include "GameLogic/Skills/SkillManager.h"

#include "json.hpp"

#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <functional>
#include <string>
#include <string_view>
#include <vector>

// Skill casts recorded whole (docs/effect-system.md, cast recordings): the server's packet, the caster's action and
// everything the cast draws until it is over. A skill's look moving into effect systems and cues keeps these
// recordings, the proof the effect lifetimes give single effect types.
using namespace EffectRecorder;

namespace
{
constexpr const char* CastDrawsHeader =
    "# What each skill cast draws (tests/effects/test_skill_casts.cpp): one line per cast, its description, a tab,\n"
    "# then the digest of every draw of every frame, the caster's meshes with them (EffectRecorder::RecordCast).\n"
    "# MU_EFFECT_RECORDER_WRITE=1 writes it anew from the current code.\n";
constexpr const char* CastStateHeader =
    "# What each skill cast does to its caster and its target, and the sounds it plays, frame by frame\n"
    "# (tests/effects/test_skill_casts.cpp): one line per cast, its description, a tab, then the digest of the "
    "record.\n"
    "# MU_EFFECT_RECORDER_WRITE=1 writes it anew from the current code.\n";
const LifetimeBaseline::File DrawsBaseline{MU_SKILL_CAST_DRAWS_BASELINE, CastDrawsHeader};
const LifetimeBaseline::File StateBaseline{MU_SKILL_CAST_STATE_BASELINE, CastStateHeader};

// A class as Skills.json's classRequirements name it, and its client class at each stage (1 to 3). A class without a
// stage of its own keeps the one before.
struct ClassStages
{
    std::string_view key;
    std::array<CLASS_TYPE, 3> stages;
    // The weapons it casts with: one it can hold at its first stage (the shipped item data), right hand first.
    std::array<int, 2> weapons;
};

constexpr int Item(int group, int number)
{
    return Data::Items::MakeItemType(group, number);
}

const std::array<ClassStages, MAX_CLASS> Classes{{
    {"darkWizard", {CLASS_WIZARD, CLASS_SOULMASTER, CLASS_GRANDMASTER}, {Item(5, 0), -1}},  // Skull Staff
    {"darkKnight", {CLASS_KNIGHT, CLASS_BLADEKNIGHT, CLASS_BLADEMASTER}, {Item(0, 0), -1}}, // Kris
    {"fairyElf", {CLASS_ELF, CLASS_MUSEELF, CLASS_HIGHELF}, {Item(4, 15), Item(4, 0)}},     // Arrow, Short Bow
    {"magicGladiator", {CLASS_DARK, CLASS_DARK, CLASS_DUELMASTER}, {Item(0, 0), -1}},       // Kris
    {"darkLord", {CLASS_DARK_LORD, CLASS_DARK_LORD, CLASS_LORDEMPEROR}, {Item(2, 8), -1}},  // Battle Scepter
    {"summoner", {CLASS_SUMMONER, CLASS_BLOODYSUMMONER, CLASS_DIMENSIONMASTER}, {Item(5, 14), Item(5, 21)}}, // stick,
                                                                                                             // book
    {"rageFighter", {CLASS_RAGEFIGHTER, CLASS_RAGEFIGHTER, CLASS_TEMPLENIGHT}, {Item(0, 32), -1}}, // Sacred Glove
}};

// A weapon or shield with a skill of its own (the item data's "skill"): the hand its slot names and the classes that
// may hold it, each from a stage.
struct SkillWeapon
{
    int type;
    int skill;
    size_t hand;
    nlohmann::json classes;
};

// The weapon and shield groups' items with a skill, in item order.
std::vector<SkillWeapon> SkillWeapons()
{
    std::vector<std::filesystem::path> files;
    for (const auto& file : std::filesystem::directory_iterator(std::filesystem::path(MU_TEST_DATA_DIR) / "Items"))
    {
        const std::string name = file.path().filename().string();
        if (name.size() > 7 && name.starts_with("Group0") && name[6] <= '6')
            files.push_back(file.path());
    }
    std::sort(files.begin(), files.end());
    std::vector<SkillWeapon> weapons;
    for (const std::filesystem::path& path : files)
    {
        std::ifstream file(path);
        REQUIRE(file);
        const nlohmann::json group = nlohmann::json::parse(file);
        for (const nlohmann::json& item : group["items"])
        {
            if (item.value("skill", 0) == 0)
                continue;
            weapons.push_back({Item(group["group"].get<int>(), item["number"].get<int>()), item["skill"].get<int>(),
                               item.value("slot", "") == "offHand" ? size_t{1} : size_t{0},
                               item.value("classRequirements", nlohmann::json::object())});
        }
    }
    return weapons;
}

// The class's weapons, but for a weapon's skill they do not have: then the first weapon with it the class may hold at
// the stage, in its hand. The game casts a weapon's skill (a master skill's by the skill it strengthens) only from a
// weapon that has it (SkillWarrior).
std::array<int, 2> WeaponsFor(const ClassStages& entry, int stage, int skill, const std::vector<SkillWeapon>& all)
{
    const int base = gSkillManager.MasterSkillToBaseSkillIndex(static_cast<ActionSkillType>(skill));
    std::array<int, 2> weapons = entry.weapons;
    const auto grants = [&](int type)
    {
        return std::any_of(all.begin(), all.end(),
                           [&](const SkillWeapon& weapon) { return weapon.type == type && weapon.skill == base; });
    };
    if (grants(weapons[0]) || grants(weapons[1]))
        return weapons;
    const std::string key(entry.key);
    for (const SkillWeapon& weapon : all)
    {
        if (weapon.skill == base && weapon.classes.contains(key) && weapon.classes[key].get<int>() <= stage)
        {
            weapons[weapon.hand] = weapon.type;
            break;
        }
    }
    return weapons;
}

// Every skill that names a class and is cast (not a passive master tree node), cast by the first class Skills.json
// names for it at the stage it needs, with that class's weapons (WeaponsFor), at the monster or, for a buff or a
// friendly skill, on the caster itself: by another player through both packets, and by the hero.
std::vector<CastCall> AllCasts()
{
    std::ifstream file(std::filesystem::path(MU_TEST_DATA_DIR) / "Skills" / "Skills.json");
    REQUIRE(file);
    const nlohmann::json skills = nlohmann::json::parse(file)["skills"];
    const std::vector<SkillWeapon> skillWeapons = SkillWeapons();
    std::vector<CastCall> casts;
    for (const nlohmann::json& skill : skills)
    {
        // A master tree node that is not cast is a passive bonus: the server never sends it.
        if (!skill.contains("classRequirements") || skill.value("useType", "") == "masterTree")
            continue;
        // A buff or a friendly skill is cast on a player: the caster itself.
        const std::string type = skill.value("type", "");
        const CastTarget target = type == "buff" || type == "friendly" ? CastTarget::Caster : CastTarget::Monster;
        const nlohmann::json& required = skill["classRequirements"];
        for (const ClassStages& entry : Classes)
        {
            if (!required.contains(std::string(entry.key)))
                continue;
            const int stage = std::clamp(required[std::string(entry.key)].get<int>(), 1, 3);
            CastCall call;
            call.skill = skill["number"].get<int>();
            call.casterClass = entry.stages[static_cast<size_t>(stage - 1)];
            call.weapons = WeaponsFor(entry, stage, call.skill, skillWeapons);
            call.target = target;
            for (const CastPacket packet : {CastPacket::Magic, CastPacket::Area})
            {
                call.packet = packet;
                casts.push_back(call);
            }
            // The hero casting it: the press, its requests and the server's echo of them.
            call.packet = CastPacket::Magic;
            call.caster = CastCaster::Hero;
            casts.push_back(call);
            break;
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

// A second attack and magic speed of the hero, at frame factor 1: the actions play faster, so what a cast times by its
// caster's animation frame keeps to the swing (docs/effect-system.md, cast recordings).
constexpr int SecondAttackSpeed = 150;

void ForEachCast(int part, int parts,
                 const std::function<void(const std::string&, const CastCall&, const Conditions&)>& visit)
{
    const auto record = [&visit](const CastCall& call, const Conditions& conditions)
    {
        const std::string description = Describe(call, conditions);
        // Named in what a failure reports, and with MU_SKILL_CAST_PROGRESS=1 as it starts: a crash names no cast.
        INFO(description);
        if (std::getenv("MU_SKILL_CAST_PROGRESS") != nullptr)
            std::fprintf(stderr, "recording %s\n", description.c_str());
        visit(description, call, conditions);
    };
    const std::vector<CastCall> casts = AllCasts();
    for (size_t index = static_cast<size_t>(part); index < casts.size(); index += static_cast<size_t>(parts))
    {
        for (const Conditions& conditions : CastConditions())
        {
            record(casts[index], conditions);
            if (conditions.frameFactor == 1.f)
            {
                CastCall faster = casts[index];
                faster.attackSpeed = SecondAttackSpeed;
                record(faster, conditions);
            }
        }
    }
}

CastCall DeathStab()
{
    CastCall call;
    call.skill = AT_SKILL_DEATHSTAB;
    call.casterClass = CLASS_BLADEKNIGHT;
    call.weapons = {Item(0, 0), -1};
    return call;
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

// Phoenix Shot draws a model the recording does not load: its stand-in has no actions, so nothing poses it and its
// bones are whatever the draws before left in the buffer. The recording does not take those for the draw's.
TEST_CASE("A cast gives the same draws after other casts [effects][casts]")
{
    EffectTestData::BuildShippedRegistry();
    CastCall phoenixShot;
    phoenixShot.skill = AT_SKILL_PHOENIX_SHOT;
    phoenixShot.casterClass = CLASS_RAGEFIGHTER;
    phoenixShot.weapons = {Item(0, 0), Item(0, 35)};
    Record firstDraws;
    RecordCast(phoenixShot, Conditions{}, &firstDraws);
    RecordCast(DeathStab(), Conditions{});
    Record againDraws;
    RecordCast(phoenixShot, Conditions{}, &againDraws);
    CHECK(ToText(Compare(firstDraws, againDraws)).empty());
    CHECK(std::ranges::any_of(firstDraws, [](const RecordedValue& draw)
                              { return draw.value.find("bones=unposed") != std::string::npos; }));
}

TEST_CASE("A cast recording plays the caster's skill action and ends when the caster stands again [effects][casts]")
{
    EffectTestData::BuildShippedRegistry();
    Record draws;
    const Record record = RecordCast(DeathStab(), Conditions{}, &draws);
    INFO(ToText(record).substr(0, 4000));
    const auto frames = Find(record, "frames");
    REQUIRE(frames.has_value());
    CHECK(std::stoi(*frames) > 10);
    CHECK_FALSE(Find(record, "truncated").has_value());
    CHECK_FALSE(PathsWith(record, "caster.Object.CurrentAction").empty());
    CHECK_FALSE(draws.empty());
    // The caster is in view: its meshes are drawn with what the cast draws.
    CHECK(std::ranges::any_of(draws, [](const RecordedValue& draw) { return draw.value.starts_with("mesh"); }));
}

TEST_CASE("A hero's cast sends its request, plays the skill's action and ends when the hero stands again "
          "[effects][casts]")
{
    EffectTestData::BuildShippedRegistry();
    CastCall call = DeathStab();
    call.caster = CastCaster::Hero;
    Record draws;
    const Record record = RecordCast(call, Conditions{}, &draws);
    INFO(ToText(record).substr(0, 4000));
    CHECK(Find(record, "cast: executed") == "1");
    CHECK_FALSE(PathsWith(record, "sent.").empty());
    CHECK_FALSE(Find(record, "truncated").has_value());
    CHECK_FALSE(PathsWith(record, "caster.Object.CurrentAction").empty());
    CHECK(std::ranges::any_of(draws, [](const RecordedValue& draw) { return draw.value.starts_with("mesh"); }));
}

TEST_CASE("A cast recording gives the same record when it is repeated [effects][casts]")
{
    EffectTestData::BuildShippedRegistry();
    for (const CastCall& call : {DeathStab()})
    {
        Record firstDraws;
        Record secondDraws;
        const Record first = RecordCast(call, Conditions{}, &firstDraws);
        const Record second = RecordCast(call, Conditions{}, &secondDraws);
        CHECK(ToText(Compare(first, second)).empty());
        CHECK(ToText(Compare(firstDraws, secondDraws)).empty());
    }
}

// The baselines are written in one run and checked in parts: a cast draws the same whatever was cast before it (the
// bone palette an earlier model left, the player's action speeds an earlier class changed).
TEST_CASE("A cast recording gives the same record after another class's cast [effects][casts]")
{
    EffectTestData::BuildShippedRegistry();
    CastCall knight;
    knight.skill = 44; // Crescent Moon Slash: it draws an effect model the recording has no file for, which skins with
                       // the bone palette as the models before it left it
    knight.casterClass = CLASS_KNIGHT;
    knight.weapons = {Item(0, 0), -1};
    CastCall wizard;
    wizard.skill = 1; // Poison
    wizard.casterClass = CLASS_WIZARD;
    wizard.weapons = {Item(5, 0), -1};
    Record firstDraws;
    const Record first = RecordCast(knight, Conditions{}, &firstDraws);
    Record wizardDraws;
    RecordCast(wizard, Conditions{}, &wizardDraws);
    Record againDraws;
    const Record again = RecordCast(knight, Conditions{}, &againDraws);
    CHECK(ToText(Compare(first, again)).empty());
    CHECK(ToText(Compare(firstDraws, againDraws)).empty());
}

// The same for the hero: what its press aims at (the terrain pick of a press with nothing selected) and the counters
// it sends with (the area requests' serial, the skill's delay) start where the client starts them.
TEST_CASE("A hero's cast recording gives the same record after another hero cast [effects][casts]")
{
    EffectTestData::BuildShippedRegistry();
    CastCall barrier;
    barrier.skill = AT_SKILL_SOUL_BARRIER; // on itself: the press picks the ground under the cursor
    barrier.casterClass = CLASS_WIZARD;
    barrier.weapons = {Item(5, 0), -1};
    barrier.target = CastTarget::Caster;
    barrier.caster = CastCaster::Hero;
    CastCall poison = barrier;
    poison.skill = AT_SKILL_POISON;
    poison.target = CastTarget::Monster;
    CastCall evilSpirit = poison;
    evilSpirit.skill = AT_SKILL_EVIL_SPIRIT; // an area request with a serial
    for (const CastCall& cast : {barrier, evilSpirit})
    {
        INFO(cast.skill);
        const Record first = RecordCast(cast, Conditions{});
        RecordCast(poison, Conditions{});
        RecordCast(evilSpirit, Conditions{});
        const Record again = RecordCast(cast, Conditions{});
        CHECK(ToText(Compare(first, again)).empty());
    }
}

// MU_EFFECT_RECORDER_WRITE=1 writes the baselines anew from the current code.
TEST_CASE("The skill cast baselines have one line per recorded cast [effects][casts]")
{
    if (std::getenv("MU_EFFECT_RECORDER_WRITE") != nullptr)
    {
        EffectTestData::BuildShippedRegistry();
        std::vector<std::pair<std::string, std::string>> drawLines;
        std::vector<std::pair<std::string, std::string>> stateLines;
        ForEachCast(0, 1,
                    [&](const std::string& description, const CastCall& call, const Conditions& conditions)
                    {
                        Record draws;
                        const Record record = RecordCast(call, conditions, &draws);
                        stateLines.emplace_back(description, LifetimeBaseline::ValueOf(record));
                        drawLines.emplace_back(description, LifetimeBaseline::ValueOf(draws));
                    });
        DrawsBaseline.Write(drawLines);
        StateBaseline.Write(stateLines);
        return;
    }
    std::vector<std::string> casts;
    ForEachCast(0, 1, [&casts](const std::string& description, const CastCall&, const Conditions&)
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

void CheckCasts(int part)
{
    if (std::getenv("MU_EFFECT_RECORDER_WRITE") != nullptr)
        return;
    EffectTestData::BuildShippedRegistry();
    LifetimeBaseline::Checker drawsChecker(DrawsBaseline);
    LifetimeBaseline::Checker stateChecker(StateBaseline);
    ForEachCast(part, CastParts,
                [&](const std::string& description, const CastCall& call, const Conditions& conditions)
                {
                    Record draws;
                    const std::uint64_t unnamed = PinnedWorld::UnnamedDrawKeys();
                    const Record record = RecordCast(call, conditions, &draws);
                    drawsChecker.Check(description, draws);
                    stateChecker.Check(description, record);
                    CHECK_MESSAGE(PinnedWorld::UnnamedDrawKeys() == unnamed,
                                  description << " drew random values keyed by an object the recording cannot name");
                });
}
} // namespace

#define MU_SKILL_CAST_PART(part)                                                                                       \
    TEST_CASE("Skill casts of part " #part " of 16 draw as recorded [effects][casts]")                                 \
    {                                                                                                                  \
        CheckCasts(part - 1);                                                                                          \
    }

MU_SKILL_CAST_PART(1)
MU_SKILL_CAST_PART(2)
MU_SKILL_CAST_PART(3)
MU_SKILL_CAST_PART(4)
MU_SKILL_CAST_PART(5)
MU_SKILL_CAST_PART(6)
MU_SKILL_CAST_PART(7)
MU_SKILL_CAST_PART(8)
MU_SKILL_CAST_PART(9)
MU_SKILL_CAST_PART(10)
MU_SKILL_CAST_PART(11)
MU_SKILL_CAST_PART(12)
MU_SKILL_CAST_PART(13)
MU_SKILL_CAST_PART(14)
MU_SKILL_CAST_PART(15)
MU_SKILL_CAST_PART(16)
