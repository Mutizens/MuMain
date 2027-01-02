#pragma once

#include "Data/GameData/EffectData/EffectCreateParams.h"
#include "Core/Utilities/Random.h"
#include "PinnedWorld.h"

#include <array>
#include <cstdint>
#include <optional>
#include <span>
#include <string>
#include <string_view>
#include <vector>

// The effect recorder of the effect catalogue (D40 in
// docs/superpowers/specs/2026-10-02-effect-catalogue-design.md): records what
// one CreateEffect call changes, so that moving an effect's creation from code
// into data can be compared with the old code.
//
// A record holds every field that changed in every slot of the effect pools
// (effects, skill effects, sprites, particles, joints), in the hero and the
// monster owner and in the call's own position, angle and light, plus how many
// values Random::Rand() and Random:: gave. The world is pinned (the seeds, the frame
// factor, WorldTime, the scene, the map, the hero), and every pool slot starts
// from pattern A or pattern B, so a case that keeps or reads an old value of a
// slot shows up.
//
// A phase that moves cases records them with the old cases still in the code
// (EffectTestData::BuildShippedRegistry without the new rows) and with the
// rows of the catalogue, in the same build, and compares the records; then it
// deletes the cases.
namespace EffectRecorder
{
enum class Owner
{
    None,
    Hero,
    Monster,
    // A joint, passed as an object the way a joint that creates an effect passes itself: some effects' creation reads
    // their owner as the joint that made them.
    Joint,
};

enum class SlotPattern
{
    A,
    B,
};

// One CreateEffect call. Position, angle and light default to uneven values,
// so a case that copies one of them into another field shows which one it
// copied; the other arguments default to the game's default arguments.
struct EffectCall
{
    int type = 0;
    int subType = 0;
    Owner owner = Owner::None;
    std::array<float, 3> position{13120.25f, 12480.5f, 140.75f};
    std::array<float, 3> angle{11.f, 22.f, 33.f};
    std::array<float, 3> light{0.9f, 0.8f, 0.7f};
    short pkKey = -1;
    std::uint16_t skillIndex = 0;
    std::uint16_t skill = 0;
    std::uint16_t skillSerialNum = 0;
    float scale = 0.f;
    short targetIndex = -1;
};

struct Conditions
{
    float frameFactor = 1.f;
    SlotPattern pattern = SlotPattern::A;
    // The seed of both random sequences. The baselines record with PinnedWorld::RecordSeed; another seed shows which
    // values a recording draws at random.
    unsigned seed = PinnedWorld::RecordSeed;
};

// The frame factors 1.0 and 0.5, each with pattern A and B.
std::span<const Conditions> AllConditions();

// Each sub type with each owner (none, the hero, a monster), once with the
// game's default arguments and once with uneven values for the scale, the PK
// key, the skill values and the target index (so a case that keeps the
// caller's scale differs from one that sets the default scale).
std::vector<EffectCall> CallsFor(int type, std::span<const int> subTypes);

// The calls of CallsFor, plus, for each sub type without an owner, both
// argument sets with a second position, angle and light. Every component
// differs from the first set and from the values the cases set, so a row that
// copies one of them differs from a row that sets the copied value as a
// constant, and a row that sets single components from one that sets the
// whole vector.
std::vector<EffectCall> SecondGeometryCallsFor(int type, std::span<const int> subTypes);

// One CreateParticle call, owned by the hero by default: the move code of many particles reads its owner.
struct ParticleCall
{
    int type = 0;
    int subType = 0;
    Owner owner = Owner::Hero;
    std::array<float, 3> position{13120.25f, 12480.5f, 140.75f};
    std::array<float, 3> angle{11.f, 22.f, 33.f};
    std::array<float, 3> light{0.9f, 0.8f, 0.7f};
    float scale = 1.f;
};

// The most frames a lifetime recording moves: a particle or an effect still alive then is recorded as truncated.
constexpr int LifetimeFrameLimit = 2000;
// Frames a lifetime recording moves on after the particle or the effect died, for what its death leaves behind.
constexpr int FramesAfterDeath = 2;

struct RecordedValue
{
    std::string path;
    std::string value;

    bool operator==(const RecordedValue&) const = default;
};

// The values that differ from before the call, in pool, slot and field order,
// after the draw counts ("draws.rand", "draws.Random").
using Record = std::vector<RecordedValue>;

struct Difference
{
    std::string path;
    std::string expected; // "unchanged" when only the other record has the path
    std::string actual;
};

Record RecordCall(const EffectCall& call, const Conditions& conditions);

// Creates the particle once, then runs MoveParticles frame by frame in the same pinned world until the particle
// dies and FramesAfterDeath more, at most LifetimeFrameLimit frames ("frames"; "truncated" when the limit cut it). Each
// frame (and the creation) records the draws so far, everything that differs from before the call, the terrain light
// and the sounds of that frame, its paths starting with "create: " or "frame <n>: ". Each frame draws after it moves,
// as in the game (DrawRecorder::DrawFrame); `draws` (when not null) gets what it drew.
Record RecordParticleLifetime(const ParticleCall& call, const Conditions& conditions, Record* draws = nullptr);

// The reference frames (at frame factor 1) after which an effect lifetime recording's owner leaves (its Live false),
// as a character the game removes: the effects that live as long as their owner end then.
constexpr int OwnerLeavesAfter = 100;

// Creates the effect once, then runs MoveEffects frame by frame the same way until every effect slot the call made
// live (in the effect and the skill effect pool) has died, and FramesAfterDeath more, at most LifetimeFrameLimit
// reference frames (twice as many frames at frame factor 0.5); the owner leaves after OwnerLeavesAfter reference
// frames. Each frame starts without the sprites of the last, as in the game. The particles and joints the effects make
// show in the frame they appear and are then freed: the particle lifetimes record what the particles do afterwards. The
// creation also records what CreateEffect wrote into the caller's position, angle and light. Each frame draws after it
// moves, as in the game (DrawRecorder::DrawFrame); `draws` (when not null) gets what it drew.
Record RecordEffectLifetime(const EffectCall& call, const Conditions& conditions, Record* draws = nullptr);

// How the server tells the client about another player's skill: 0x19 (ReceiveMagic) at a target, or 0x1E
// (ReceiveMagicContinue) at a tile, which area skills send.
enum class CastPacket
{
    Magic,
    Area,
};

// Who a cast is aimed at: the pinned world's monster, or the caster itself (a buff or a friendly skill, which the
// server sends with the caster as its target when the player casts it on itself).
enum class CastTarget
{
    Monster,
    Caster,
};

// Who casts: another player, whose cast the server's packet starts, or the hero, whose cast the player's press starts
// (GameLogic::Combat::ExecuteSkill, as Attack does for the skill key) and whose requests the server echoes back.
enum class CastCaster
{
    OtherPlayer,
    Hero,
};

// One skill a player casts (docs/effect-system.md, cast recordings): a player of `casterClass` holding `weapons` casts
// `skill` at `target`, or at the target's tile; another player's cast arrives as `packet`, the hero sends its own.
struct CastCall
{
    int skill = 0;
    CLASS_TYPE casterClass = CLASS_KNIGHT;
    // Item types (Data::Items::MakeItemType) in the right and the left hand; -1 is an empty hand.
    std::array<int, 2> weapons{-1, -1};
    CastPacket packet = CastPacket::Magic;
    CastTarget target = CastTarget::Monster;
    CastCaster caster = CastCaster::OtherPlayer;
    // The hero's attack and magic speed (CHARACTER_ATTRIBUTE): the game plays every player's attack and skill actions
    // at the hero's speeds (SetAttackSpeed), another player's cast too.
    int attackSpeed = 0;
};

// The reference frames a cast recording moves at most, a minute of game time: the longest look a cast leaves (Dark
// Lord's Critical Damage flare, 1038 frames) fits; a cast still playing then is recorded as truncated.
constexpr int CastFrameLimit = 1500;

// Starts the cast (another player's packet through its handler; the hero's press, whose requests the server's echo
// answers the frame after they are sent, "frame <n>: sent.<i>"), then runs the main scene's frame (the characters'
// move, then the points, effects, joints, particles and pointers, then the character and object effects; drawn with the
// characters between the effect shadows and the joints). Once the caster stands again, the server's 0x07 ends the buffs
// the cast gave ("server.buffEnded.<caster|monster>"). The cast is over when nothing lives beyond what lived while the
// caster stood before the packet (its equipment's looks); the recording runs FramesAfterDeath more, at most
// CastFrameLimit reference frames, after which it ends with "truncated" and what kept it alive ("alive.*"). The
// caster's skeleton, body and weapons are the shipped files, and the start-up tables the shipped ones (CastData), so
// what it spawns at its bones is where the game spawns it. Each frame records what changed on the caster and the
// monster, the sounds and the terrain light, paths starting with "cast: " or "frame <n>: "; `draws` (when not null)
// gets what each frame drew, the characters' meshes with it.
Record RecordCast(const CastCall& call, const Conditions& conditions, Record* draws = nullptr);
// "skill <number> " and the call's class, weapons, packet or "hero", "on self" when aimed at the caster, speed when not
// 0 and conditions.
std::string Describe(const CastCall& call, const Conditions& conditions);

// How the server has a monster act on the hero: its normal attack (0x18, AT_ATTACK1), a monster skill (0x69) or a
// player skill it casts (0x19 at the hero, 0x1E at the hero's tile).
enum class MonsterPacket
{
    Attack,
    MonsterSkill,
    Magic,
    Area,
};

struct MonsterCastCall
{
    // The monster's number in the monster data.
    int monster = 0;
    // The server map and stage it acts on, which pick its model, setup and attacks there (the game's map load sets
    // them).
    int map = 0;
    int stage = 0;
    MonsterPacket packet = MonsterPacket::Attack;
    // The monster skill or the player skill; unused by an attack.
    int skill = 0;
};

// A monster's attack or skill on the hero, recorded as RecordCast records a player's: the pinned monster made the
// monster as the server's 0x13 makes it (CreateMonster on the map the call names) and the hero a standing Dark Knight
// with the recordings' Kris, recorded as "hero". The monster's model, sounds and effect types are the shipped ones.
Record RecordMonsterCast(const MonsterCastCall& call, const Conditions& conditions, Record* draws = nullptr);
// "monster <number> map <map>", the stage when not 0, "attack" or the packet and skill, and the conditions.
std::string Describe(const MonsterCastCall& call, const Conditions& conditions);

std::vector<Difference> Compare(const Record& expected, const Record& actual);
std::optional<std::string> Find(const Record& record, std::string_view path);

// A hash of the whole record, the same on every platform for the same record.
std::uint64_t Digest(const Record& record);

// "type <number> " and the call's arguments and conditions.
std::string Describe(const EffectCall& call, const Conditions& conditions);
// The call's arguments and conditions, without the type.
std::string DescribeArguments(const EffectCall& call, const Conditions& conditions);
std::string DescribeArguments(const ParticleCall& call, const Conditions& conditions);
std::string ToText(const Record& record);
std::string ToText(const std::vector<Difference>& differences);

} // namespace EffectRecorder
