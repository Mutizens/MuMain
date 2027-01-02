#include "stdafx.h"

#include "EffectRecorder.h"
#include "CastData.h"
#include "Data/GameData/EffectData/EffectTypeSymbols.h"
#include "DrawRecorder.h"
#include "FakeNetwork.h"
#include "PinnedWorld.h"
#include "RecorderFields.h"

#include "Audio/SoundNumbers.h"
#include "Character/CSParts.h"
#include "Character/CharacterManager.h"
#include "Core/Platform/IPlatformAudio.h"
#include "Core/Utilities/Random.h"
#include "Data/GameData/ItemData/ItemType.h"
#include "Engine/AI/GOBoid.h"
#include "Engine/AI/ZzzAI.h"
#include "Engine/Object/ZzzCharacter.h"
#include "Engine/Object/ZzzInterface.h"
#include "Engine/Object/ZzzObject.h"
#include "GameLogic/Combat/SkillExecution.h"
#include "GameLogic/Events/CSChaosCastle.h"
#include "Engine/Object/Movement/Greetings.h"
#include "GameLogic/Monsters/MonsterSetupApply.h"
#include "GameLogic/Monsters/UnknownMonsters.h"
#include "GameLogic/Skills/SkillEffectMgr.h"
#include "GameLogic/Skills/SkillManager.h"
#include "GameLogic/Social/MonkSystem.h"
#include "GameLogic/Skills/SummonSystem.h"
#include "Network/Server/WSclient.h"
#include "Render/Drawing/LegacyCalls.h"
#include "Render/Effects/EffectBlurs.h"
#include "Render/Effects/Systems/GameSystems.h"
#include "Render/Effects/ZzzEffect.h"
#include "Render/Terrain/ZzzLodTerrain.h"
#include "Scenes/SceneCore.h"
#include "UI/Inventory/ItemMng.h"
#include "World/MapInfra/MapManager.h"

#include "doctest.h"

#include <algorithm>
#include <bit>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <functional>
#include <map>
#include <memory>
#include <optional>
#include <span>
#include <string>
#include <type_traits>
#include <utility>
#include <vector>

// The particle wind MoveParticles keeps from frame to frame (ZzzEffectParticle.cpp).
extern vec3_t g_vParticleWind;
extern vec3_t g_vParticleWindVelo;
// The 2D frustum the characters' move tests (ZzzLodTerrain.cpp).
extern int FrustrumCount;
extern float FrustrumX[];
extern float FrustrumY[];
// The server's skill packets for another player's cast (WSclient.cpp).
BOOL ReceiveMagic(const BYTE* ReceiveBuffer, int Size, BOOL bEncrypted);
BOOL ReceiveMagicContinue(const BYTE* ReceiveBuffer, int Size, BOOL bEncrypted);
void ReceiveSkillStatus(std::span<const BYTE> ReceiveBuffer);
void ReceiveAction(const BYTE* ReceiveBuffer, int Size);
BOOL ReceiveMonsterSkill(const BYTE* ReceiveBuffer, int Size, BOOL bEncrypted);
extern int SelectedCharacter;
extern int Attacking;
extern MovementSkill g_MovementSkill;
extern bool SelectFlag;
extern vec3_t CollisionPosition;

namespace EffectRecorder
{
namespace
{
// Whole reference frames pass as CalcFPS takes them (TakeReferenceFrameSteps), so code that steps once a reference
// frame (REFERENCE_FRAME_STEP) runs at the recording's frame factor as it does in the game. The step the recording
// found is restored when it ends.
class ReferenceFrameClock
{
public:
    ReferenceFrameClock() : m_previousStep(REFERENCE_FRAME_STEP) {}
    ~ReferenceFrameClock()
    {
        REFERENCE_FRAME_STEP = m_previousStep;
    }
    ReferenceFrameClock(const ReferenceFrameClock&) = delete;
    ReferenceFrameClock& operator=(const ReferenceFrameClock&) = delete;

    void Step()
    {
        REFERENCE_FRAME_STEP = TakeReferenceFrameSteps(m_referenceFrames, FPS_ANIMATION_FACTOR);
    }

private:
    int m_previousStep;
    float m_referenceFrames = 0.f;
};

// The second set of call arguments: uneven values that no case or default uses.
constexpr float UnevenScale = 1.75f;
constexpr short UnevenPkKey = 37;
constexpr std::uint16_t UnevenSkillIndex = 41;
constexpr std::uint16_t UnevenSkill = 43;
constexpr std::uint16_t UnevenSkillSerialNum = 47; // CreateEffect keeps it as a BYTE
constexpr short UnevenTargetIndex = 53;

// The second position, angle and light of a call.
constexpr std::array<float, 3> SecondPosition{12345.5f, 13579.25f, 260.5f};
constexpr std::array<float, 3> SecondAngle{-17.f, 101.f, 271.f};
constexpr std::array<float, 3> SecondLight{0.35f, 0.55f, 0.65f};

// The named fields of the pool elements (RecorderFields.h).
using RecorderFields::VisitFields;

using PinnedWorld::GetWorld;
using PinnedWorld::RecordSeed;
using PinnedWorld::World;

// The index of `pointer` in the array [first, first + size), or -1. std::less
// gives an order for pointers into different arrays, which < does not.
template <typename Element> int IndexIn(const void* pointer, const Element* first, int size)
{
    const auto* element = static_cast<const Element*>(pointer);
    const std::less<const Element*> before;
    if (before(element, first) || !before(element, first + size))
        return -1;
    return static_cast<int>(element - first);
}

std::string Indexed(const char* name, int index)
{
    return std::string(name) + "[" + std::to_string(index) + "]";
}

// The address, for memory outside the named arrays: pointers to different
// objects then still differ in a record.
std::string Address(const void* pointer)
{
    char text[32];
    std::snprintf(text, sizeof(text), "%p", pointer);
    return std::string("address ") + text;
}

std::string NameOfPointer(const void* pointer)
{
    if (pointer == nullptr)
        return "null";
    World& world = GetWorld();
    if (pointer == &world.Hero()->Object)
        return "hero";
    if (pointer == &world.Monster()->Object)
        return "monster";
    if (pointer == &world.patternObject)
        return "pattern";
    if (pointer == world.patternBones.get())
        return "patternBones";
    if (pointer == world.heroBones.get())
        return "heroBones";
    if (pointer == world.monsterBones.get())
        return "monsterBones";
    for (int i = 0; i <= MAX_CHARACTERS_CLIENT; ++i)
    {
        if (pointer == &world.characters[i].Object)
            return Indexed("characters", i) + ".Object";
    }
    if (const int index = IndexIn(pointer, Effects, MAX_EFFECTS); index >= 0)
        return Indexed("Effects", index);
    if (const int index = IndexIn(pointer, g_SkillEffects.GetEffect(0), MAX_SKILL_EFFECTS); index >= 0)
        return Indexed("SkillEffects", index);
    if (const int index = IndexIn(pointer, Sprites, MAX_SPRITES); index >= 0)
        return Indexed("Sprites", index);
    return Address(pointer);
}

std::string NameOfCharacter(const CHARACTER* character)
{
    if (character == nullptr)
        return "null";
    World& world = GetWorld();
    if (character == world.Hero())
        return "hero character";
    if (character == world.Monster())
        return "monster character";
    if (const int index = IndexIn(character, world.characters.get(), MAX_CHARACTERS_CLIENT + 1); index >= 0)
        return Indexed("characters", index);
    return Address(character);
}

// ---------------------------------------------------------------------------
// Pattern A and B: every scalar of a slot gets its own value, so a case that
// copies one old field into another shows which one.
// ---------------------------------------------------------------------------
struct PatternFiller
{
    SlotPattern pattern;
    int counter = 0;

    bool IsA() const
    {
        return pattern == SlotPattern::A;
    }
    int Next()
    {
        return counter++;
    }

    void Set(bool& value)
    {
        value = !IsA();
        Next();
    }
    void Set(unsigned char& value)
    {
        value = static_cast<unsigned char>((IsA() ? 10 : 140) + Next() % 100);
    }
    void Set(unsigned short& value)
    {
        value = static_cast<unsigned short>((IsA() ? 1000 : 3000) + Next());
    }
    void Set(short& value)
    {
        value = static_cast<short>(IsA() ? 1000 + Next() : -3000 - Next());
    }
    void Set(int& value)
    {
        value = IsA() ? 100000 + Next() : -200000 - Next();
    }
    void Set(unsigned int& value)
    {
        value = (IsA() ? 0xA0000000u : 0xB0000000u) + static_cast<unsigned>(Next());
    }
    void Set(unsigned long& value)
    {
        value = (IsA() ? 0xA0000000ul : 0xB0000000ul) + static_cast<unsigned long>(Next());
    }
    void Set(float& value)
    {
        value = IsA() ? 1000.25f + static_cast<float>(Next()) : -2000.5f - static_cast<float>(Next());
    }
    void Set(OBJECT*& value)
    {
        value = IsA() ? nullptr : &GetWorld().patternObject;
        Next();
    }
    void Set(vec34_t*& value)
    {
        value = IsA() ? nullptr : GetWorld().patternBones.get();
        Next();
    }
    void Set(void*& value)
    {
        value = nullptr;
        Next();
    } // m_pCloth: cloth code would free it
    void Set(Buff& value)
    {
        value.m_Buff.clear();
        if (!IsA())
            value.m_Buff[eBuff_Attack] = 7;
        Next();
    }
    void Set(CInterpolateContainer& value)
    {
        value.ClearContainer();
        if (!IsA())
        {
            const vec3_t start{1.f, 2.f, 3.f};
            const vec3_t end{4.f, 5.f, 6.f};
            value.m_vecInterpolatesAngle.emplace_back(0.f, 0.5f, start, end);
            value.m_vecInterpolatesPos.emplace_back(0.f, 0.5f, start, end);
            value.m_vecInterpolatesScale.emplace_back(0.f, 0.5f, 1.f, 2.f);
            value.m_vecInterpolatesAlpha.emplace_back(0.f, 0.5f, 1.f, 0.f);
        }
        Next();
    }
    template <typename T, size_t N> void Set(T (&values)[N])
    {
        for (T& value : values)
            Set(value);
    }

    template <typename T> void operator()(const char*, T& target, const T&)
    {
        Set(target);
    }
};

template <typename Element> void FillSlot(Element& slot, SlotPattern pattern)
{
    PatternFiller filler{pattern};
    VisitFields(slot, slot, filler);
    slot.Live = false; // every slot stays free
}

// ---------------------------------------------------------------------------
// Formatting and comparing values.
// ---------------------------------------------------------------------------
std::string Format(bool value)
{
    return value ? "true" : "false";
}
std::string Format(unsigned char value)
{
    return std::to_string(value);
}
std::string Format(unsigned short value)
{
    return std::to_string(value);
}
std::string Format(short value)
{
    return std::to_string(value);
}
std::string Format(int value)
{
    return std::to_string(value);
}
std::string Format(unsigned int value)
{
    return std::to_string(value);
}
std::string Format(unsigned long value)
{
    return std::to_string(value);
}
std::string Format(float value)
{
    char text[32];
    std::snprintf(text, sizeof(text), "%.9g", value);
    return text;
}
std::string Format(const OBJECT* value)
{
    return NameOfPointer(value);
}
std::string Format(const CHARACTER* value)
{
    return NameOfCharacter(value);
}
std::string Format(const vec34_t* value)
{
    return NameOfPointer(value);
}
std::string Format(const void* value)
{
    return NameOfPointer(value);
}
std::string Format(const Buff& value)
{
    std::string text = "{";
    for (const auto& [state, count] : value.m_Buff)
        text += std::to_string(static_cast<int>(state)) + ":" + std::to_string(count) + " ";
    return text + "}";
}
// A fixed array of values (a character's std::array fields), each formatted, joined by '/'.
template <typename T, std::size_t N> std::string Format(const std::array<T, N>& values)
{
    std::string text;
    for (std::size_t i = 0; i < N; ++i)
        text += (i == 0 ? "" : "/") + Format(values[i]);
    return text;
}
std::string FormatFactors(const CInterpolateContainer::VEC_INTERPOLATES& factors)
{
    std::string text = std::to_string(factors.size());
    for (const auto& factor : factors)
    {
        text += " [" + Format(factor.fRateStart) + " " + Format(factor.fRateEnd);
        for (int i = 0; i < 3; ++i)
            text += " " + Format(factor.v3Start[i]);
        for (int i = 0; i < 3; ++i)
            text += " " + Format(factor.v3End[i]);
        text += "]";
    }
    return text;
}
std::string FormatFactors(const CInterpolateContainer::VEC_INTERPOLATES_F& factors)
{
    std::string text = std::to_string(factors.size());
    for (const auto& factor : factors)
        text += " [" + Format(factor.fRateStart) + " " + Format(factor.fRateEnd) + " " + Format(factor.fStart) + " " +
                Format(factor.fEnd) + "]";
    return text;
}
std::string Format(const CInterpolateContainer& value)
{
    return "angle " + FormatFactors(value.m_vecInterpolatesAngle) + "; pos " +
           FormatFactors(value.m_vecInterpolatesPos) + "; scale " + FormatFactors(value.m_vecInterpolatesScale) +
           "; alpha " + FormatFactors(value.m_vecInterpolatesAlpha);
}

bool Same(float left, float right)
{
    return std::bit_cast<std::uint32_t>(left) == std::bit_cast<std::uint32_t>(right);
}
template <typename T> bool Same(const T& left, const T& right)
{
    return left == right;
}
bool Same(const Buff& left, const Buff& right)
{
    return left.m_Buff == right.m_Buff;
}
template <typename Factor> bool SameFactors(const std::vector<Factor>& left, const std::vector<Factor>& right)
{
    return left.size() == right.size() &&
           (left.empty() || std::memcmp(left.data(), right.data(), left.size() * sizeof(Factor)) == 0);
}
bool Same(const CInterpolateContainer& left, const CInterpolateContainer& right)
{
    return SameFactors(left.m_vecInterpolatesAngle, right.m_vecInterpolatesAngle) &&
           SameFactors(left.m_vecInterpolatesPos, right.m_vecInterpolatesPos) &&
           SameFactors(left.m_vecInterpolatesScale, right.m_vecInterpolatesScale) &&
           SameFactors(left.m_vecInterpolatesAlpha, right.m_vecInterpolatesAlpha);
}

// The tails of a joint are 200 x 4 points; they are recorded as one hash.
using JointTails = vec3_t[MAX_TAILS][4];
std::uint64_t Hash(const JointTails& tails)
{
    std::uint64_t hash = 1469598103934665603ull;
    const auto* bytes = reinterpret_cast<const unsigned char*>(&tails);
    for (size_t i = 0; i < sizeof(JointTails); ++i)
        hash = (hash ^ bytes[i]) * 1099511628211ull;
    return hash;
}

// EffectCullFrame when the recording started.
unsigned int CullFrameAtStart = 0;

// A struct the recorder compares field by field (RecorderFields), not as one value.
template <typename T>
concept HasFieldList = requires(T& target, const T& reference) {
    RecorderFields::VisitFields(target, reference, [](const char*, auto&, const auto&) {});
};

struct Comparer
{
    Record& record;
    const char* slotName; // "Effects", "hero"
    int slotIndex;        // -1 for a single object

    std::string Path(std::string_view name) const
    {
        std::string path = slotName;
        if (slotIndex >= 0)
            path += "[" + std::to_string(slotIndex) + "]";
        return path + "." + std::string(name);
    }

    template <typename T> static bool AllSame(const T& after, const T& before)
    {
        if constexpr (std::is_array_v<T>)
        {
            for (size_t i = 0; i < std::extent_v<T>; ++i)
            {
                if (!AllSame(after[i], before[i]))
                    return false;
            }
            return true;
        }
        else if constexpr (HasFieldList<T>)
        {
            bool same = true;
            RecorderFields::VisitFields(const_cast<T&>(after), before,
                                        [&same](const char*, const auto& a, const auto& b)
                                        { same = same && AllSame(a, b); });
            return same;
        }
        else
            return Same(after, before);
    }

    // Called only once a difference is known, so building names costs nothing for unchanged slots.
    template <typename T> void AddChanged(const std::string& path, const T& after, const T& before)
    {
        if constexpr (std::is_array_v<T>)
        {
            for (size_t i = 0; i < std::extent_v<T>; ++i)
            {
                if (!AllSame(after[i], before[i]))
                    AddChanged(path + "[" + std::to_string(i) + "]", after[i], before[i]);
            }
        }
        else if constexpr (HasFieldList<T>)
        {
            // A struct with a field list of its own (a character's motion, parts, path): its changed fields, by name.
            Comparer nested{record, path.c_str(), -1};
            RecorderFields::VisitFields(const_cast<T&>(after), before, nested);
        }
        else
            record.push_back({path, Format(after)});
    }

    template <typename T> void operator()(const char* name, T& after, const T& before)
    {
        if (!AllSame(after, before))
            AddChanged(Path(name), after, before);
    }

    // The cull frame that marked the slot, counted from the recording's first: the count goes on across recordings.
    void operator()(const char* name, unsigned int& after, const unsigned int& before)
    {
        if (after == before)
            return;
        if (std::string_view(name) == "DrawnFrame" && after > CullFrameAtStart)
            record.push_back({Path(name), "cull " + std::to_string(after - CullFrameAtStart)});
        else
            AddChanged(Path(name), after, before);
    }

    void operator()(const char* name, JointTails& after, const JointTails& before)
    {
        if (std::memcmp(after, before, sizeof(JointTails)) != 0)
            record.push_back({Path(name), "hash " + std::to_string(Hash(after))});
    }
};

template <typename Element>
void CompareSlot(Record& record, const char* slotName, int slotIndex, Element& after, const Element& before)
{
    // Equal bytes are equal fields (a pointer field compares by address), and most slots are untouched.
    if (std::memcmp(static_cast<const void*>(&after), static_cast<const void*>(&before), sizeof(Element)) == 0)
        return;
    Comparer comparer{record, slotName, slotIndex};
    VisitFields(after, before, comparer);
}

// For the plain structs (PARTICLE, JOINT): bytes that changed outside the
// listed fields show up too.
template <typename Element>
void CompareBytesAndFields(Record& record, const char* slotName, int slotIndex, Element& after, const Element& before)
{
    static_assert(std::is_trivially_copyable_v<Element>);
    if (std::memcmp(&after, &before, sizeof(Element)) == 0)
        return;
    const size_t recorded = record.size();
    CompareSlot(record, slotName, slotIndex, after, before);
    if (record.size() == recorded)
        record.push_back({Indexed(slotName, slotIndex) + ".<bytes outside the field list>", "changed"});
}

// ---------------------------------------------------------------------------
// The pools before a call: filled once per pattern, copied back before each call.
// ---------------------------------------------------------------------------
struct PoolImage
{
    std::vector<OBJECT> effects = std::vector<OBJECT>(MAX_EFFECTS);
    std::vector<OBJECT> skillEffects = std::vector<OBJECT>(MAX_SKILL_EFFECTS);
    std::vector<OBJECT> sprites = std::vector<OBJECT>(MAX_SPRITES);
    std::vector<PARTICLE> particles = std::vector<PARTICLE>(MAX_PARTICLES);
    std::vector<JOINT> joints = std::vector<JOINT>(MAX_JOINTS);
};

std::unique_ptr<PoolImage> MakeImage(SlotPattern pattern)
{
    auto image = std::make_unique<PoolImage>();
    for (OBJECT& slot : image->effects)
        FillSlot(slot, pattern);
    for (OBJECT& slot : image->skillEffects)
        FillSlot(slot, pattern);
    for (OBJECT& slot : image->sprites)
        FillSlot(slot, pattern);
    for (PARTICLE& slot : image->particles)
        FillSlot(slot, pattern);
    for (JOINT& slot : image->joints)
        FillSlot(slot, pattern);
    return image;
}

const PoolImage& GetImage(SlotPattern pattern)
{
    static const std::unique_ptr<PoolImage> a = MakeImage(SlotPattern::A);
    static const std::unique_ptr<PoolImage> b = MakeImage(SlotPattern::B);
    return pattern == SlotPattern::A ? *a : *b;
}

void RestorePools(const PoolImage& image)
{
    std::copy(image.effects.begin(), image.effects.end(), Effects);
    for (int i = 0; i < MAX_SKILL_EFFECTS; ++i)
        *g_SkillEffects.GetEffect(i) = image.skillEffects[i];
    std::copy(image.sprites.begin(), image.sprites.end(), Sprites);
    std::memcpy(Particles, image.particles.data(), sizeof(PARTICLE) * MAX_PARTICLES);
    std::memcpy(Joints, image.joints.data(), sizeof(JOINT) * MAX_JOINTS);
}

void ComparePools(Record& record, const PoolImage& image)
{
    for (int i = 0; i < MAX_EFFECTS; ++i)
        CompareSlot(record, "Effects", i, Effects[i], image.effects[i]);
    for (int i = 0; i < MAX_SKILL_EFFECTS; ++i)
        CompareSlot(record, "SkillEffects", i, *g_SkillEffects.GetEffect(i), image.skillEffects[i]);
    for (int i = 0; i < MAX_SPRITES; ++i)
        CompareSlot(record, "Sprites", i, Sprites[i], image.sprites[i]);
    for (int i = 0; i < MAX_PARTICLES; ++i)
        CompareBytesAndFields(record, "Particles", i, Particles[i], image.particles[i]);
    for (int i = 0; i < MAX_JOINTS; ++i)
        CompareBytesAndFields(record, "Joints", i, Joints[i], image.joints[i]);
}

// ---------------------------------------------------------------------------
// What creation changes outside the pools: sounds, terrain light, trails.
// ---------------------------------------------------------------------------

// A sound as a recording names it: its SOUND_* number, or the file of a number given to a file. Those numbers follow
// the order the process first asked for files, so the same sound has another number after other monsters loaded.
std::string SoundName(ESound buffer)
{
    const std::wstring file = Audio::SoundNumbers::FileOf(buffer);
    return file.empty() ? std::to_string(static_cast<int>(buffer)) : mu_narrow_path(file);
}

// An audio backend that only notes the sounds started and stopped.
class RecordingAudio final : public mu::IPlatformAudio
{
public:
    std::vector<std::string> events;

    bool Initialize() override
    {
        return true;
    }
    void Shutdown() override {}
    void LoadSound(ESound, const wchar_t*, int, bool) override {}
    bool PlaySound(ESound buffer, const void* pObject, bool looped) override
    {
        events.push_back("play " + SoundName(buffer) + " at " + NameOfPointer(pObject) + (looped ? " looped" : ""));
        return true;
    }
    void StopSound(ESound buffer, bool resetPosition) override
    {
        events.push_back("stop " + SoundName(buffer) + (resetPosition ? " reset" : ""));
    }
    void AllStopSound() override
    {
        events.push_back("stop all");
    }
    void ReleaseSound(ESound) override {}
    void Set3DSoundPosition() override {}
    void SetVolume(ESound, long) override {}
    void SetMasterVolume(long) override {}
    void PlayMusic(const char* name, bool) override
    {
        events.push_back(std::string("music ") + name);
    }
    void StopMusic(const char* name, bool) override
    {
        events.push_back(std::string("stop music ") + (name != nullptr ? name : ""));
    }
    bool IsEndMusic() override
    {
        return true;
    }
    int GetMusicPosition() override
    {
        return 0;
    }
    void SetBGMVolume(float) override {}
    void SetSFXVolume(float) override {}
    float GetBGMVolume() const override
    {
        return 0.f;
    }
    float GetSFXVolume() const override
    {
        return 0.f;
    }
};

RecordingAudio& GetAudio()
{
    static RecordingAudio audio;
    return audio;
}

// The terrain light starts dark before every call; the record says how many
// cells a call lit and a hash of the light.
constexpr int TerrainCells = TERRAIN_SIZE * TERRAIN_SIZE;

void ClearTerrainLight()
{
    std::memset(PrimaryTerrainLight, 0, sizeof(vec3_t) * TerrainCells);
}

void RecordTerrainLight(Record& record)
{
    int lit = 0;
    for (int i = 0; i < TerrainCells; ++i)
    {
        if (PrimaryTerrainLight[i][0] != 0.f || PrimaryTerrainLight[i][1] != 0.f || PrimaryTerrainLight[i][2] != 0.f)
            ++lit;
    }
    if (lit == 0)
        return;
    std::uint64_t hash = 1469598103934665603ull;
    const auto* bytes = reinterpret_cast<const unsigned char*>(PrimaryTerrainLight);
    for (size_t i = 0; i < sizeof(vec3_t) * TerrainCells; ++i)
        hash = (hash ^ bytes[i]) * 1099511628211ull;
    record.push_back({"terrainLight", std::to_string(lit) + " cells, hash " + std::to_string(hash)});
}

// The trails: in pattern B the first blurs of each kind are live, owned by
// the hero, the monster and the pattern object, so a case that removes or
// changes them shows up; their sub types are from the range the trails of the
// Gaion swords use (113 to 155), which RemoveObjectBlurs takes by sub type.
// New trails go into the first free slots. Only the first slots are restored
// and compared in full, the Live flags of all.
constexpr int RecordedBlurs = 8;
constexpr int LiveBlursInPatternB = 3;
constexpr int FirstPatternBlurSubType = 113;

template <typename BlurType> std::uint64_t HashTails(const BlurType& blur)
{
    std::uint64_t hash = 1469598103934665603ull;
    for (const auto* tails : {&blur.P1, &blur.P2})
    {
        const auto* bytes = reinterpret_cast<const unsigned char*>(tails->data());
        for (size_t i = 0; i < sizeof(*tails); ++i)
            hash = (hash ^ bytes[i]) * 1099511628211ull;
    }
    return hash;
}

template <typename BlurType, typename OwnerName>
void CompareBlur(Record& record, const char* name, int index, const BlurType& after, const BlurType& before,
                 OwnerName ownerName)
{
    const std::string path = Indexed(name, index) + ".";
    auto add = [&](const char* field, const std::string& value) { record.push_back({path + field, value}); };
    if (after.Live != before.Live)
        add("Live", Format(after.Live));
    if (after.Type != before.Type)
        add("Type", Format(after.Type));
    if (after.LifeTime != before.LifeTime)
        add("LifeTime", Format(after.LifeTime));
    if (after.Owner != before.Owner)
        add("Owner", ownerName(after.Owner));
    if (after.Number != before.Number)
        add("Number", Format(after.Number));
    for (int i = 0; i < 3; ++i)
    {
        if (!Same(after.Light[i], before.Light[i]))
            add(("Light[" + std::to_string(i) + "]").c_str(), Format(after.Light[i]));
    }
    if (after.SubType != before.SubType)
        add("SubType", Format(after.SubType));
    if (HashTails(after) != HashTails(before))
        add("tails", "hash " + std::to_string(HashTails(after)));
}

struct BlurImage
{
    std::vector<Render::Effects::Blur> blurs;
    std::vector<Render::Effects::ObjectBlur> objectBlurs;
};

std::unique_ptr<BlurImage> MakeBlurImage(SlotPattern pattern)
{
    auto image = std::make_unique<BlurImage>();
    image->blurs.resize(RecordedBlurs);
    image->objectBlurs.resize(RecordedBlurs);
    if (pattern == SlotPattern::A)
        return image;

    World& world = GetWorld();
    CHARACTER* const characters[LiveBlursInPatternB] = {world.Hero(), world.Monster(), &world.characters[2]};
    OBJECT* const objects[LiveBlursInPatternB] = {&world.Hero()->Object, &world.Monster()->Object,
                                                  &world.patternObject};
    for (int i = 0; i < LiveBlursInPatternB; ++i)
    {
        Render::Effects::Blur& blur = image->blurs[i];
        blur.Live = true;
        blur.Type = 10 + i;
        blur.LifeTime = 20 + i;
        blur.Owner = characters[i];
        blur.Number = 5;
        blur.SubType = FirstPatternBlurSubType + i;
        Render::Effects::ObjectBlur& objectBlur = image->objectBlurs[i];
        objectBlur.Live = true;
        objectBlur.Type = 40 + i;
        objectBlur.LifeTime = 50 + i;
        objectBlur.Owner = objects[i];
        objectBlur.Number = 5;
        objectBlur.LimitLifeTime = 60 + i;
        objectBlur.SubType = FirstPatternBlurSubType + i;
    }
    return image;
}

const BlurImage& GetBlurImage(SlotPattern pattern)
{
    static const std::unique_ptr<BlurImage> a = MakeBlurImage(SlotPattern::A);
    static const std::unique_ptr<BlurImage> b = MakeBlurImage(SlotPattern::B);
    return pattern == SlotPattern::A ? *a : *b;
}

void RestoreBlurs(const BlurImage& image)
{
    for (auto& blur : Render::Effects::g_blurs)
        blur.Live = false;
    for (auto& blur : Render::Effects::g_objectBlurs)
        blur.Live = false;
    std::copy(image.blurs.begin(), image.blurs.end(), Render::Effects::g_blurs.begin());
    std::copy(image.objectBlurs.begin(), image.objectBlurs.end(), Render::Effects::g_objectBlurs.begin());
}

void CompareBlurs(Record& record, const BlurImage& image)
{
    for (int i = 0; i < Render::Effects::MAX_BLURS; ++i)
    {
        const Render::Effects::Blur& after = Render::Effects::g_blurs[i];
        if (i < RecordedBlurs)
            CompareBlur(record, "blurs", i, after, image.blurs[i], NameOfCharacter);
        else if (after.Live)
            record.push_back({Indexed("blurs", i) + ".Live", "true"});
    }
    for (int i = 0; i < Render::Effects::MAX_OBJECT_BLURS; ++i)
    {
        const Render::Effects::ObjectBlur& after = Render::Effects::g_objectBlurs[i];
        if (i < RecordedBlurs)
        {
            CompareBlur(record, "objectBlurs", i, after, image.objectBlurs[i],
                        [](const OBJECT* owner) { return NameOfPointer(owner); });
            if (after.LimitLifeTime != image.objectBlurs[i].LimitLifeTime)
                record.push_back({Indexed("objectBlurs", i) + ".LimitLifeTime", Format(after.LimitLifeTime)});
        }
        else if (after.Live)
            record.push_back({Indexed("objectBlurs", i) + ".Live", "true"});
    }
}

OBJECT* OwnerObject(Owner owner)
{
    switch (owner)
    {
    case Owner::Hero:
        return &GetWorld().Hero()->Object;
    case Owner::Monster:
        return &GetWorld().Monster()->Object;
    case Owner::Joint:
        return reinterpret_cast<OBJECT*>(&GetWorld().ownerJoint);
    case Owner::None:
        break;
    }
    return nullptr;
}

// The owner dies, as when it leaves the scene.
void OwnerLeaves(Owner owner)
{
    if (owner == Owner::Joint)
        GetWorld().ownerJoint.Live = false;
    else if (OBJECT* object = OwnerObject(owner))
        object->Live = false;
}

const char* OwnerName(Owner owner)
{
    switch (owner)
    {
    case Owner::Hero:
        return "hero";
    case Owner::Monster:
        return "monster";
    case Owner::Joint:
        return "joint";
    case Owner::None:
        break;
    }
    return "none";
}

void CompareArray(Record& record, const char* name, const vec3_t after, const std::array<float, 3>& before)
{
    for (int i = 0; i < 3; ++i)
    {
        if (!Same(after[i], before[i]))
            record.push_back({std::string(name) + "[" + std::to_string(i) + "]", Format(after[i])});
    }
}

// How many values a generator gave since it was seeded: the next two values
// after the call are searched for in the seeded sequence; "more than N" when
// the call drew more than the limit. The same draws give the same count on
// every platform. Random::Rand() gives the same values everywhere, but the
// distributions give other values per standard library, so a case whose number
// of draws depends on a value they drew can count differently elsewhere.
constexpr int DrawLimit = 100000;

template <typename Reseed, typename Draw> std::string CountDraws(Reseed reseed, Draw draw)
{
    const auto first = draw();
    const auto second = draw();
    reseed();
    auto previous = draw();
    for (int count = 0; count < DrawLimit; ++count)
    {
        const auto current = draw();
        if (previous == first && current == second)
            return std::to_string(count);
        previous = current;
    }
    return "more than " + std::to_string(DrawLimit);
}

// The seed the recording running now started both sequences with.
unsigned s_recordSeed = RecordSeed;

// Seeds both sequences for one recording, and the draw counts with them, until it ends.
class SeedScope
{
public:
    explicit SeedScope(unsigned seed) : m_previous(std::exchange(s_recordSeed, seed))
    {
        Random::SeedRand(seed);
        Random::Seed(seed);
    }
    ~SeedScope()
    {
        s_recordSeed = m_previous;
    }
    SeedScope(const SeedScope&) = delete;
    SeedScope& operator=(const SeedScope&) = delete;

private:
    unsigned m_previous;
};

std::string CountRandDraws()
{
    return CountDraws([] { Random::SeedRand(s_recordSeed); }, [] { return Random::Rand(); });
}

// RangeInt over 2^31 values takes exactly one value of the 32-bit engine on
// the standard libraries we build with, so this counts engine values
// (Random::UnitDouble and FpsCheck take two).
std::string CountRandomDraws()
{
    return CountDraws([] { Random::Seed(s_recordSeed); }, [] { return Random::RangeInt(0, INT32_MAX); });
}

} // namespace

std::span<const Conditions> AllConditions()
{
    static const Conditions all[] = {
        {1.f, SlotPattern::A},
        {1.f, SlotPattern::B},
        {0.5f, SlotPattern::A},
        {0.5f, SlotPattern::B},
    };
    return all;
}

namespace
{
void AddBothArgumentSets(EffectCall call, std::vector<EffectCall>& calls)
{
    calls.push_back(call);

    call.scale = UnevenScale;
    call.pkKey = UnevenPkKey;
    call.skillIndex = UnevenSkillIndex;
    call.skill = UnevenSkill;
    call.skillSerialNum = UnevenSkillSerialNum;
    call.targetIndex = UnevenTargetIndex;
    calls.push_back(call);
}
} // namespace

std::vector<EffectCall> CallsFor(int type, std::span<const int> subTypes)
{
    std::vector<EffectCall> calls;
    for (int subType : subTypes)
    {
        for (Owner owner : {Owner::None, Owner::Hero, Owner::Monster})
        {
            EffectCall call;
            call.type = type;
            call.subType = subType;
            call.owner = owner;
            AddBothArgumentSets(call, calls);
        }
    }
    return calls;
}

std::vector<EffectCall> SecondGeometryCallsFor(int type, std::span<const int> subTypes)
{
    std::vector<EffectCall> calls = CallsFor(type, subTypes);
    for (int subType : subTypes)
    {
        EffectCall call;
        call.type = type;
        call.subType = subType;
        call.position = SecondPosition;
        call.angle = SecondAngle;
        call.light = SecondLight;
        AddBothArgumentSets(call, calls);
    }
    return calls;
}

Record RecordCall(const EffectCall& call, const Conditions& conditions)
{
    GetAudio().events.clear();
    PinnedWorld::PinnedGlobals pinned(conditions.frameFactor, &GetAudio());
    World& world = GetWorld();
    const PoolImage& image = GetImage(conditions.pattern);
    const BlurImage& blurImage = GetBlurImage(conditions.pattern);
    RestorePools(image);
    RestoreBlurs(blurImage);
    // No system plays from an earlier recording.
    Render::Effects::Systems::GameSystemWorld().Clear();
    ClearTerrainLight();
    world.ResetCharacters();
    world.ResetModels();

    vec3_t position{call.position[0], call.position[1], call.position[2]};
    vec3_t angle{call.angle[0], call.angle[1], call.angle[2]};
    vec3_t light{call.light[0], call.light[1], call.light[2]};
    Random::SeedRand(RecordSeed);
    Random::Seed(RecordSeed);
    CreateEffect(call.type, position, angle, light, call.subType, OwnerObject(call.owner), call.pkKey, call.skillIndex,
                 call.skill, call.skillSerialNum, call.scale, call.targetIndex);

    Record record;
    record.push_back({"draws.rand", CountRandDraws()});
    record.push_back({"draws.Random", CountRandomDraws()});
    CompareArray(record, "call.Position", position, call.position);
    CompareArray(record, "call.Angle", angle, call.angle);
    CompareArray(record, "call.Light", light, call.light);
    ComparePools(record, image);
    CompareSlot(record, "hero", -1, world.Hero()->Object, world.heroBefore);
    CompareSlot(record, "monster", -1, world.Monster()->Object, world.monsterBefore);
    CompareBlurs(record, blurImage);
    RecordTerrainLight(record);
    const std::vector<std::string>& sounds = GetAudio().events;
    for (size_t i = 0; i < sounds.size(); ++i)
        record.push_back({Indexed("sounds", static_cast<int>(i)), sounds[i]});
    return record;
}

namespace
{
// Counts the draws so far, then puts each generator back where it was; a count over the limit leaves it moved.
void RecordDrawsKept(Record& record)
{
    const std::string rand = CountRandDraws();
    const std::string random = CountRandomDraws();
    record.push_back({"draws.rand", rand});
    record.push_back({"draws.Random", random});
    if (rand.front() != 'm')
    {
        Random::SeedRand(s_recordSeed);
        for (int i = std::stoi(rand); i > 0; --i)
            Random::Rand();
    }
    if (random.front() != 'm')
    {
        Random::Seed(s_recordSeed);
        for (int i = std::stoi(random); i > 0; --i)
            Random::RangeInt(0, INT32_MAX);
    }
}

// The wind starts still in every recording and is put back afterwards.
class StillWind
{
public:
    StillWind()
    {
        for (int i = 0; i < 3; ++i)
        {
            m_wind[i] = g_vParticleWind[i];
            m_velocity[i] = g_vParticleWindVelo[i];
            g_vParticleWind[i] = 0.f;
            g_vParticleWindVelo[i] = 0.f;
        }
    }
    ~StillWind()
    {
        for (int i = 0; i < 3; ++i)
        {
            g_vParticleWind[i] = m_wind[i];
            g_vParticleWindVelo[i] = m_velocity[i];
        }
    }
    StillWind(const StillWind&) = delete;
    StillWind& operator=(const StillWind&) = delete;

private:
    vec3_t m_wind;
    vec3_t m_velocity;
};

// What differs from before the creation, after one frame; the light and the sounds are the frame's own.
std::string FramePrefix(int frame)
{
    return "frame " + std::to_string(frame) + ": ";
}

void RecordFrame(Record& record, const std::string& frame, const PoolImage& image, const BlurImage& blurImage)
{
    World& world = GetWorld();
    Record state;
    RecordDrawsKept(state);
    ComparePools(state, image);
    CompareSlot(state, "hero", -1, world.Hero()->Object, world.heroBefore);
    CompareSlot(state, "monster", -1, world.Monster()->Object, world.monsterBefore);
    CompareBlurs(state, blurImage);
    RecordTerrainLight(state);
    std::vector<std::string>& sounds = GetAudio().events;
    for (size_t i = 0; i < sounds.size(); ++i)
        state.push_back({Indexed("sounds", static_cast<int>(i)), sounds[i]});
    sounds.clear();
    ClearTerrainLight();
    for (RecordedValue& value : state)
        record.push_back({frame + value.path, std::move(value.value)});
}
} // namespace

Record RecordParticleLifetime(const ParticleCall& call, const Conditions& conditions, Record* draws)
{
    CullFrameAtStart = EffectCullFrame();
    GetAudio().events.clear();
    PinnedWorld::PinnedGlobals pinned(conditions.frameFactor, &GetAudio());
    StillWind wind;
    World& world = GetWorld();
    const PoolImage& image = GetImage(conditions.pattern);
    const BlurImage& blurImage = GetBlurImage(conditions.pattern);
    RestorePools(image);
    RestoreBlurs(blurImage);
    // No system plays from an earlier recording.
    Render::Effects::Systems::GameSystemWorld().Clear();
    ClearTerrainLight();
    world.ResetCharacters();
    world.ResetModels();

    vec3_t position{call.position[0], call.position[1], call.position[2]};
    vec3_t angle{call.angle[0], call.angle[1], call.angle[2]};
    vec3_t light{call.light[0], call.light[1], call.light[2]};
    const SeedScope seedScope(conditions.seed);
    CreateParticle(call.type, position, angle, light, call.subType, call.scale, OwnerObject(call.owner));

    // Every slot is free before the call, so the particle the call created is the first. CreateParticle may write
    // into the caller's arrays, as CreateEffect may.
    Record record;
    RecordFrame(record, "create: ", image, blurImage);
    CompareArray(record, "create: call.Position", position, call.position);
    CompareArray(record, "create: call.Angle", angle, call.angle);
    CompareArray(record, "create: call.Light", light, call.light);
    int frame = 0;
    int afterDeath = Particles[0].Live ? -1 : 0;
    ReferenceFrameClock clock;
    while (afterDeath < FramesAfterDeath && frame < LifetimeFrameLimit)
    {
        clock.Step();
        MoveParticles();
        ++frame;
        DrawRecorder::DrawFrame(draws, FramePrefix(frame));
        RecordFrame(record, FramePrefix(frame), image, blurImage);
        if (afterDeath >= 0)
            ++afterDeath;
        else if (!Particles[0].Live)
            afterDeath = 0;
    }
    record.push_back({"frames", std::to_string(frame)});
    if (afterDeath < 0)
        record.push_back({"truncated", "true"});
    return record;
}

namespace
{
// The particles and joints back as before the call, once a frame recorded what the effects spawned: what they do
// afterwards is theirs, not the effect's (the particle lifetimes record the particles').
void FreeSpawned(const PoolImage& image)
{
    std::memcpy(Particles, image.particles.data(), sizeof(PARTICLE) * MAX_PARTICLES);
    std::memcpy(Joints, image.joints.data(), sizeof(JOINT) * MAX_JOINTS);
}

// The effect and skill effect slots that are live, effects first.
std::vector<OBJECT*> LiveEffects()
{
    std::vector<OBJECT*> live;
    for (int i = 0; i < MAX_EFFECTS; ++i)
    {
        if (Effects[i].Live)
            live.push_back(&Effects[i]);
    }
    for (int i = 0; i < MAX_SKILL_EFFECTS; ++i)
    {
        if (g_SkillEffects.GetEffect(i)->Live)
            live.push_back(g_SkillEffects.GetEffect(i));
    }
    return live;
}
} // namespace

Record RecordEffectLifetime(const EffectCall& call, const Conditions& conditions, Record* draws)
{
    CullFrameAtStart = EffectCullFrame();
    GetAudio().events.clear();
    PinnedWorld::PinnedGlobals pinned(conditions.frameFactor, &GetAudio());
    StillWind wind;
    World& world = GetWorld();
    const PoolImage& image = GetImage(conditions.pattern);
    const BlurImage& blurImage = GetBlurImage(conditions.pattern);
    RestorePools(image);
    RestoreBlurs(blurImage);
    // No system plays from an earlier recording.
    Render::Effects::Systems::GameSystemWorld().Clear();
    ClearTerrainLight();
    world.ResetCharacters();
    world.ResetModels();

    vec3_t position{call.position[0], call.position[1], call.position[2]};
    vec3_t angle{call.angle[0], call.angle[1], call.angle[2]};
    vec3_t light{call.light[0], call.light[1], call.light[2]};
    const SeedScope seedScope(conditions.seed);
    CreateEffect(call.type, position, angle, light, call.subType, OwnerObject(call.owner), call.pkKey, call.skillIndex,
                 call.skill, call.skillSerialNum, call.scale, call.targetIndex);

    // Every slot is free before the call, so the live ones are what the call created. A slot that died is dropped, so
    // an effect a move makes in it later does not count; one that dies and is made again in the same frame shows by its
    // type or SubType.
    struct Created
    {
        OBJECT* slot;
        int type;
        int subType;
    };
    std::vector<Created> created;
    for (OBJECT* slot : LiveEffects())
        created.push_back({slot, slot->Type, slot->SubType});
    // A type that plays a system lives as long as the systems it started.
    const auto anyAlive = [&created]
    {
        std::erase_if(created, [](const Created& c)
                      { return !c.slot->Live || c.slot->Type != c.type || c.slot->SubType != c.subType; });
        return !created.empty() || Render::Effects::Systems::GameSystemWorld().InstanceCount() > 0;
    };
    Record record;
    RecordFrame(record, "create: ", image, blurImage);
    CompareArray(record, "create: call.Position", position, call.position);
    CompareArray(record, "create: call.Angle", angle, call.angle);
    CompareArray(record, "create: call.Light", light, call.light);
    FreeSpawned(image);
    int frame = 0;
    int afterDeath = anyAlive() ? -1 : 0;
    const int ownerLeaves = static_cast<int>(std::ceil(OwnerLeavesAfter / conditions.frameFactor));
    // The limit is game time: as many reference frames at either frame factor.
    const int frameLimit = static_cast<int>(std::ceil(LifetimeFrameLimit / conditions.frameFactor));
    ReferenceFrameClock clock;
    while (afterDeath < FramesAfterDeath && frame < frameLimit)
    {
        clock.Step();
        if (frame == ownerLeaves)
            OwnerLeaves(call.owner);
        // The game drops the sprites of the last frame before it moves the next.
        ClearSprites();
        MoveEffects();
        ++frame;
        DrawRecorder::DrawFrame(draws, FramePrefix(frame));
        RecordFrame(record, FramePrefix(frame), image, blurImage);
        FreeSpawned(image);
        if (afterDeath >= 0)
            ++afterDeath;
        else if (!anyAlive())
            afterDeath = 0;
    }
    record.push_back({"frames", std::to_string(frame)});
    if (afterDeath < 0)
        record.push_back({"truncated", "true"});
    return record;
}

namespace
{
// The server keys of a cast recording's characters: the pinned world's have none, and the packets name them by key.
constexpr int CastHeroKey = 0x0100;
constexpr int CastMonsterKey = 0x0101;
constexpr int CasterKey = 0x0102;
// The caster's slot, the first after the pinned hero and monster, two tiles past the monster: as close as a melee
// skill reaches.
constexpr int CasterSlot = 2;
constexpr unsigned char CasterTileX = PinnedWorld::HeroTileX + 4;
// The visible square around the pinned tiles, in tiles: the characters' move marks a character outside the camera's
// frustum invisible, and the characters' draw skips it.
constexpr float VisibleTiles = 30.f;

// The 2D frustum the characters' move tests, a square around the pinned tiles, as the camera of a player standing
// there would see them.
class PinnedFrustum
{
public:
    PinnedFrustum() : m_count(FrustrumCount)
    {
        std::copy_n(FrustrumX, 4, m_x.begin());
        std::copy_n(FrustrumY, 4, m_y.begin());
        const float minX = PinnedWorld::HeroTileX - VisibleTiles;
        const float maxX = PinnedWorld::HeroTileX + VisibleTiles;
        const float minY = PinnedWorld::HeroTileY - VisibleTiles;
        const float maxY = PinnedWorld::HeroTileY + VisibleTiles;
        // In the order TestFrustrum2D's edge test takes: a point inside is on the positive side of every edge.
        const std::array<float, 4> x{minX, minX, maxX, maxX};
        const std::array<float, 4> y{minY, maxY, maxY, minY};
        FrustrumCount = 4;
        std::copy(x.begin(), x.end(), FrustrumX);
        std::copy(y.begin(), y.end(), FrustrumY);
    }
    ~PinnedFrustum()
    {
        FrustrumCount = m_count;
        std::copy(m_x.begin(), m_x.end(), FrustrumX);
        std::copy(m_y.begin(), m_y.end(), FrustrumY);
    }
    PinnedFrustum(const PinnedFrustum&) = delete;
    PinnedFrustum& operator=(const PinnedFrustum&) = delete;

private:
    int m_count;
    std::array<float, 4> m_x{};
    std::array<float, 4> m_y{};
};

// The keys the packets name, set on the pinned characters for the recording, HeroKey with them, and the monster made
// one.
class CastKeys
{
public:
    explicit CastKeys(World& world) : m_heroKey(HeroKey)
    {
        world.Hero()->Key = CastHeroKey;
        world.Monster()->Key = CastMonsterKey;
        // A monster, as the game makes one (Setting_Monster's kind after CreateCharacterPointer's player kind): what
        // the hero attacks; the next ResetCharacters gives the pinned one back.
        world.Monster()->Object.Kind = KIND_MONSTER;
        HeroKey = CastHeroKey;
    }
    ~CastKeys()
    {
        HeroKey = m_heroKey;
    }
    CastKeys(const CastKeys&) = delete;
    CastKeys& operator=(const CastKeys&) = delete;

private:
    int m_heroKey;
};

// The bones the caster animates into: CreateCharacterPointer leaves them unset, and the caster's first move sets them.
vec34_t* CasterBones()
{
    static const std::unique_ptr<vec34_t[]> bones{new vec34_t[MAX_BONES]{}};
    return bones.get();
}

// The class skill systems as the game starts them, while it lives and again when it goes: the Rage Fighter's
// (g_CMonkSystem: Dark Side targets, the lower effect count, a consecutive attack's state) and the Summoner's
// (g_SummonSystem: its equipment's looks) keep what a cast left for the next one.
class FreshSkillSystems
{
public:
    FreshSkillSystems()
    {
        Reset();
    }
    ~FreshSkillSystems()
    {
        Reset();
    }
    FreshSkillSystems(const FreshSkillSystems&) = delete;
    FreshSkillSystems& operator=(const FreshSkillSystems&) = delete;

private:
    static void Reset()
    {
        g_CMonkSystem = CMonkSystem();
        g_SummonSystem = CSummonSystem();
    }
};

// The game's start-up data while it lives (CastData::LoadStartUpData): the shipped item table, which an armed caster's
// stance and attacks read.
class PinnedStartUpData
{
public:
    PinnedStartUpData() : m_previous(ItemAttribute)
    {
        ItemAttribute = CastData::LoadStartUpData();
    }
    ~PinnedStartUpData()
    {
        ItemAttribute = m_previous;
    }
    PinnedStartUpData(const PinnedStartUpData&) = delete;
    PinnedStartUpData& operator=(const PinnedStartUpData&) = delete;

private:
    ITEM_ATTRIBUTE* m_previous;
};

// The caster as the server's viewport packet makes another player: the class, and the weapons in the extended
// equipment bytes (ReadEquipmentExtended; the empty body parts are the class's own body).
CHARACTER* SetUpCaster(World& world, const CastCall& call)
{
    const bool hero = call.caster == CastCaster::Hero;
    // The hero where the pinned world has it, another player as far beyond the monster.
    CHARACTER* caster = hero ? world.Hero() : &world.characters[CasterSlot];
    // The hero's bones are the pinned world's, not its to free: the next ResetCharacters gives them back.
    caster->Object.BoneTransform = nullptr;
    CreateCharacterPointer(caster, MODEL_PLAYER, hero ? PinnedWorld::HeroTileX : CasterTileX, PinnedWorld::HeroTileY,
                           PinnedWorld::OwnerAngle);
    delete[] caster->Object.BoneTransform;
    std::memset(CasterBones(), 0, sizeof(vec34_t) * MAX_BONES);
    caster->Object.BoneTransform = CasterBones();
    caster->Object.m_sTargetIndex = -1;
    caster->Key = hero ? CastHeroKey : CasterKey;
    caster->Class = call.casterClass;
    caster->SkinIndex = gCharacterManager.GetSkinModelIndex(call.casterClass);

    std::array<BYTE, EQUIPMENT_LENGTH_EXTENDED> equipment;
    equipment.fill(0xFF);
    for (size_t hand = 0; hand < call.weapons.size(); ++hand)
    {
        const int item = call.weapons[hand];
        if (item < 0)
            continue;
        const int group = item / MAX_ITEM_INDEX;
        const int number = item % MAX_ITEM_INDEX;
        BYTE* bytes = &equipment[hand * 3];
        bytes[0] = static_cast<BYTE>((group << 4) | ((number >> 8) & 0x0F));
        bytes[1] = static_cast<BYTE>(number & 0xFF);
        bytes[2] = 0;
    }
    ReadEquipmentExtended(caster->Key, 0, equipment.data(), caster);
    // Standing as a player with those weapons stands, the action a cast returns it to.
    SetPlayerStop(caster);
    return caster;
}

// What the caster leaves behind that the next recording's ResetCharacters does not undo: the capes its draw made,
// its parts and companions.
void TearDownCaster(CHARACTER* caster)
{
    DeleteCloth(caster, &caster->Object);
    DeleteParts(caster);
    DeleteCharacterCompanions(caster);
    caster->Object.Live = false;
}

void SendCast(const CastCall& call, const CHARACTER& caster, const CHARACTER& target)
{
    if (call.packet == CastPacket::Magic)
    {
        PRECEIVE_MAGIC packet{};
        packet.MagicH = static_cast<BYTE>(call.skill >> 8);
        packet.MagicL = static_cast<BYTE>(call.skill & 0xFF);
        packet.SourceKeyH = static_cast<BYTE>(caster.Key >> 8);
        packet.SourceKeyL = static_cast<BYTE>(caster.Key & 0xFF);
        // Bit 15 of the target's key: the skill succeeded.
        packet.TargetKeyH = static_cast<BYTE>((target.Key >> 8) | 0x80);
        packet.TargetKeyL = static_cast<BYTE>(target.Key & 0xFF);
        ReceiveMagic(reinterpret_cast<const BYTE*>(&packet), sizeof(packet), FALSE);
        return;
    }
    PRECEIVE_MAGIC_CONTINUE packet{};
    packet.MagicH = static_cast<BYTE>(call.skill >> 8);
    packet.MagicL = static_cast<BYTE>(call.skill & 0xFF);
    packet.KeyH = static_cast<BYTE>(caster.Key >> 8);
    packet.KeyL = static_cast<BYTE>(caster.Key & 0xFF);
    packet.PositionX = target.PositionX;
    packet.PositionY = target.PositionY;
    // The server's angle byte: the direction from the caster to the tile, in 256ths of a turn.
    packet.Angle = static_cast<BYTE>(CreateAngle2D(caster.Object.Position, target.Object.Position) * 256.f / 360.f);
    ReceiveMagicContinue(reinterpret_cast<const BYTE*>(&packet), sizeof(packet), FALSE);
}

// What the hero's press needs of the hero's own state (CharacterMachine, as the server's stats and inventory packets
// set it): the skill in its list, the weapons in its hands, mana, AG and stats for any skill's requirements, and the
// monster selected, or nothing for a buff or a friendly skill, which the press then casts on the hero.
void SetUpHeroCast(World& world, const CastCall& call, CHARACTER* hero)
{
    CHARACTER_ATTRIBUTE& attribute = *CharacterAttribute;
    constexpr int Stat = 30000;
    attribute.Class = call.casterClass;
    attribute.Level = 400;
    attribute.Strength = attribute.Dexterity = attribute.Vitality = attribute.Energy = attribute.Charisma = Stat;
    attribute.Life = attribute.LifeMax = Stat;
    attribute.Mana = attribute.ManaMax = Stat;
    attribute.SkillMana = attribute.SkillManaMax = Stat;
    attribute.Skill[0] = static_cast<ActionSkillType>(call.skill);
    attribute.SkillNumber = 1;
    // No skill waiting out its delay: the casts recorded before cast from the same slot.
    std::fill(std::begin(attribute.SkillDelay), std::end(attribute.SkillDelay), 0);
    hero->CurrentSkill = 0;
    for (size_t hand = 0; hand < call.weapons.size(); ++hand)
    {
        ITEM& item = CharacterMachine->Equipment[EQUIPMENT_WEAPON_RIGHT + static_cast<int>(hand)];
        const int type = call.weapons[hand];
        if (type < 0)
        {
            std::memset(&item, 0, sizeof(ITEM));
            item.Type = -1;
            continue;
        }
        // As the inventory packet makes it, with its skill: a weapon's skill casts only from a weapon that has it.
        ItemCreationParams parameters{};
        parameters.Group = type / MAX_ITEM_INDEX;
        parameters.Number = type % MAX_ITEM_INDEX;
        // A quiver's arrows count by durability.
        parameters.Durability = 255;
        parameters.WithSkill = true;
        FillItemFromParameters(item, parameters);
    }
    gSkillManager.InvalidateSkillAttributeRequirementsCache();
    // Nothing selected casts on the hero itself, as the game's press does for a buff.
    SelectedCharacter = call.target == CastTarget::Caster ? -1 : static_cast<int>(world.Monster() - CharactersClient);
    Attacking = -1;
    std::memset(&g_MovementSkill, 0, sizeof(g_MovementSkill));
    g_MovementSkill.m_iTarget = -1;
    // The requests' serials count from where the client starts them, not from the casts recorded before.
    ResetSkillSerialNumber();
    // A skill the recording before requested goes out again at once (SendRequestMagic's throttle).
    ResetTargetedSkillThrottle();
}

// The cursor resting on the ground at the monster, what a press with nothing selected aims at: the press's pick of the
// terrain (CheckTarget's RenderTerrain(true)) finds that ground whatever the casts before left in the camera.
class CursorOnGround final : public Render::Drawing::LegacyCallRecorder
{
public:
    explicit CursorOnGround(const vec3_t ground) : m_previous(Render::Drawing::ActiveLegacyCallRecorder())
    {
        VectorCopy(ground, m_ground);
        Render::Drawing::SetLegacyCallRecorder(this);
    }
    ~CursorOnGround() override
    {
        Render::Drawing::SetLegacyCallRecorder(m_previous);
    }
    CursorOnGround(const CursorOnGround&) = delete;
    CursorOnGround& operator=(const CursorOnGround&) = delete;

    void RecordLegacyCall(Render::Drawing::LegacyCall call, int argument) override
    {
        if (call == Render::Drawing::LegacyCall::RenderTerrain && argument != 0)
        {
            SelectFlag = true;
            VectorCopy(m_ground, CollisionPosition);
        }
    }

private:
    Render::Drawing::LegacyCallRecorder* m_previous;
    vec3_t m_ground;
};

// The skill key pressed (Attack's ExecuteSkill, at the skill's distance), the cursor on the ground at the monster.
void PressSkill(Record& record, const CastCall& call, CHARACTER* hero, const CHARACTER& monster)
{
    const CursorOnGround cursor(monster.Object.Position);
    const auto skill = static_cast<ActionSkillType>(call.skill);
    const int executed = GameLogic::Combat::ExecuteSkill(hero, skill, gSkillManager.GetSkillDistance(skill, hero));
    record.push_back({"cast: executed", std::to_string(executed)});
}

// The server's answer to a skill request the hero sent: the same 0x19 or 0x1E every player in view gets.
void EchoRequest(const FakeNetwork::Request& request, const CHARACTER& hero)
{
    if (request.name == FakeNetwork::TargetedSkill)
    {
        PRECEIVE_MAGIC packet{};
        packet.MagicH = static_cast<BYTE>(request.skill >> 8);
        packet.MagicL = static_cast<BYTE>(request.skill & 0xFF);
        packet.SourceKeyH = static_cast<BYTE>(hero.Key >> 8);
        packet.SourceKeyL = static_cast<BYTE>(hero.Key & 0xFF);
        packet.TargetKeyH = static_cast<BYTE>((request.targetKey >> 8) | 0x80);
        packet.TargetKeyL = static_cast<BYTE>(request.targetKey & 0xFF);
        ReceiveMagic(reinterpret_cast<const BYTE*>(&packet), sizeof(packet), FALSE);
    }
    else if (request.name == FakeNetwork::AreaSkill)
    {
        PRECEIVE_MAGIC_CONTINUE packet{};
        packet.MagicH = static_cast<BYTE>(request.skill >> 8);
        packet.MagicL = static_cast<BYTE>(request.skill & 0xFF);
        packet.KeyH = static_cast<BYTE>(hero.Key >> 8);
        packet.KeyL = static_cast<BYTE>(hero.Key & 0xFF);
        packet.PositionX = static_cast<BYTE>(request.tileX);
        packet.PositionY = static_cast<BYTE>(request.tileY);
        packet.Angle = static_cast<BYTE>(request.angle);
        ReceiveMagicContinue(reinterpret_cast<const BYTE*>(&packet), sizeof(packet), FALSE);
    }
}

// What the hero sent during a frame, recorded; the server answers it at the start of the next.
std::vector<FakeNetwork::Request> KeepRequests(Record& record, const std::string& prefix, FakeNetwork::Scope* network)
{
    if (network == nullptr)
        return {};
    std::vector<FakeNetwork::Request> requests = network->Take();
    for (size_t i = 0; i < requests.size(); ++i)
    {
        const FakeNetwork::Request& request = requests[i];
        std::string value = request.name;
        if (request.skill >= 0)
            value += " skill " + std::to_string(request.skill) + " target " + std::to_string(request.targetKey);
        if (request.name == FakeNetwork::AreaSkill)
            value += " tile " + std::to_string(request.tileX) + "," + std::to_string(request.tileY) + " angle " +
                     std::to_string(request.angle);
        record.push_back({prefix + "sent." + std::to_string(i), value});
    }
    return requests;
}

// The main scene's update of a frame (MainScene.cpp, UpdateGameEntities) from the characters on, without the hero's
// own move: the recording's characters are the other players the server moves.
void MoveCastFrame()
{
    MoveCharactersClient();
    MovePoints();
    MoveEffects();
    MoveJoints();
    MoveParticles();
    MovePointers();
    UpdateCharacterEffects();
    UpdateObjectEffects();
    UpdateMountEffects();
    UpdateEffectModelEffects();
    UpdateTerrainEffects();
}

// A type as the code names it ("BITMAP_JOINT_ENERGY+1"), its number when the code names it nowhere.
std::string TypeName(Data::Effects::EffectKind kind, int type, int subType)
{
    const auto symbols = Data::Effects::GetEffectTypeSymbols(kind);
    const auto symbol = std::ranges::lower_bound(symbols, type, {}, &Data::Effects::EffectTypeSymbol::type);
    const std::string name =
        symbol != symbols.end() && symbol->type == type ? std::string(symbol->code) : std::to_string(type);
    return name + "/" + std::to_string(subType);
}

// How many of each thing live, by kind and type ("joint MODEL_SPEARSKILL/14"), with the points, blurs and systems.
using LiveCounts = std::map<std::string, int>;

LiveCounts CountLive()
{
    LiveCounts counts;
    for (const OBJECT* effect : LiveEffects())
        ++counts["effect " + TypeName(Data::Effects::EffectKind::Effect, effect->Type, effect->SubType)];
    const auto types = [&counts](Data::Effects::EffectKind kind, const auto* slots, int count)
    {
        for (int i = 0; i < count; ++i)
        {
            if (slots[i].Live)
                ++counts[std::string(Data::Effects::GetEffectKindName(kind)) + " " +
                         TypeName(kind, slots[i].Type, slots[i].SubType)];
        }
    };
    types(Data::Effects::EffectKind::Particle, Particles, MAX_PARTICLES);
    types(Data::Effects::EffectKind::Joint, Joints, MAX_JOINTS);
    const auto live = [](const auto& slot) { return slot.Live; };
    const auto add = [&counts](const char* name, std::ptrdiff_t count)
    {
        if (count > 0)
            counts[name] += static_cast<int>(count);
    };
    add("points", std::count_if(Points, Points + MAX_POINTS, live));
    add("blurs", std::ranges::count_if(Render::Effects::g_blurs, live) +
                     std::ranges::count_if(Render::Effects::g_objectBlurs, live));
    add("systems", static_cast<std::ptrdiff_t>(Render::Effects::Systems::GameSystemWorld().InstanceCount()));
    return counts;
}

// What lives beyond what lived while the caster stood before the packet (its equipment's looks): what the cast made.
LiveCounts LivesBeyond(const LiveCounts& standing)
{
    LiveCounts beyond;
    for (const auto& [name, count] : CountLive())
    {
        const auto before = standing.find(name);
        const int extra = count - (before != standing.end() ? before->second : 0);
        if (extra > 0)
            beyond[name] = extra;
    }
    return beyond;
}

// The buffs on a character, in the order it has them.
std::vector<eBuffState> BuffsOf(OBJECT& object)
{
    std::vector<eBuffState> buffs;
    const int count = static_cast<int>(g_CharacterBuffSize((&object)));
    for (int i = 0; i < count; ++i)
        buffs.push_back(g_CharacterBuff((&object), i));
    return buffs;
}

// The server ends the buffs the cast gave, as it does once their time is up (0x07, state 0, the 8-byte form that
// carries the buff as a word): the looks that last while a buff lasts end with it. Records each one it ends.
void EndCastBuffs(Record& record, const std::string& frame, const char* name, CHARACTER& character,
                  const std::vector<eBuffState>& before)
{
    for (const eBuffState buff : BuffsOf(character.Object))
    {
        if (std::ranges::find(before, buff) != before.end())
            continue;
        const BYTE packet[8] = {0xC1,
                                8,
                                0x07,
                                0,
                                static_cast<BYTE>(character.Key >> 8),
                                static_cast<BYTE>(character.Key & 0xFF),
                                static_cast<BYTE>(buff & 0xFF),
                                static_cast<BYTE>((buff >> 8) & 0xFF)};
        ReceiveSkillStatus(std::span<const BYTE>(packet, sizeof(packet)));
        record.push_back({frame + "server.buffEnded." + name, std::to_string(static_cast<int>(buff))});
    }
}

// The cast is over when the caster stands again with no attack time counting: in the action it stood in before it, or
// in a stance the game stands it in (StandsOnFoot; a monster on the player skeleton stands in its weapon's stance once
// its attack ends, which it did not take when it was made).
bool CasterStands(const CHARACTER& caster, int standingAction)
{
    return (caster.Object.CurrentAction == standingAction || Engine::Characters::StandsOnFoot(&caster)) &&
           caster.AttackTime == 0;
}

// An action the caster's model has no keys for, which the game never advances (BMD::PlayAnimation): a caster left in
// it never stands again.
bool ActionFrozen(const CHARACTER& caster)
{
    const BMD& model = Models[caster.Object.Type];
    const int action = caster.Object.CurrentAction;
    return model.NumActions == 0 || action >= model.NumActions || model.Actions[action].NumAnimationKeys <= 1;
}

// How long the caster stands before the packet while what its looks keep alive is counted, in reference frames: the
// looks that spawn now and then (a dragon's smoke, a boss's fire) reach their most within it.
constexpr int StandingFrames = 100;

// One frame standing, so the caster's bones hold its pose when the packet arrives; what it made is cleared. A second
// one brings back what the caster's equipment keeps alive while it stands (a summoner's wrist ring).
void StandBeforeCast(const PoolImage& image, const BlurImage& blurImage)
{
    MoveCharactersClient();
    RestorePools(image);
    RestoreBlurs(blurImage);
    for (int i = 0; i < MAX_POINTS; ++i)
        Points[i].Live = false;
    Render::Effects::Systems::GameSystemWorld().Clear();
    MoveCastFrame();
}

// The most of each thing that lives while the caster stands on, without the packet: what the cast is over within. It
// starts as the recorded pass does (StandBeforeCast, the same seed); what it leaves is the caller's to clear.
LiveCounts MeasureStanding(const PoolImage& image, const BlurImage& blurImage, const Conditions& conditions)
{
    const SeedScope seedScope(conditions.seed);
    StandBeforeCast(image, blurImage);
    LiveCounts most = CountLive();
    const int frames = static_cast<int>(std::ceil(StandingFrames / conditions.frameFactor));
    ReferenceFrameClock clock;
    for (int frame = 0; frame < frames; ++frame)
    {
        clock.Step();
        ClearSprites();
        MoveCastFrame();
        for (const auto& [name, count] : CountLive())
            most[name] = std::max(most[name], count);
    }
    ClearTerrainLight();
    GetAudio().events.clear();
    return most;
}

void RecordCastFrame(Record& record, const std::string& frame, CHARACTER& caster, CHARACTER& casterBefore,
                     const char* targetName, CHARACTER& target, CHARACTER& targetBefore)
{
    Record state;
    RecordDrawsKept(state);
    // What changed since the frame before, which then becomes the one to compare with.
    for (const auto& [name, now, before] :
         {std::tuple<const char*, CHARACTER*, CHARACTER*>{"caster", &caster, &casterBefore},
          {targetName, &target, &targetBefore}})
    {
        CompareSlot(state, name, -1, *now, *before);
        CompareSlot(state, (std::string(name) + ".Object").c_str(), -1, now->Object, before->Object);
        *before = *now;
    }
    RecordTerrainLight(state);
    std::vector<std::string>& sounds = GetAudio().events;
    for (size_t i = 0; i < sounds.size(); ++i)
        state.push_back({Indexed("sounds", static_cast<int>(i)), sounds[i]});
    sounds.clear();
    ClearTerrainLight();
    for (RecordedValue& value : state)
        record.push_back({frame + value.path, std::move(value.value)});
}

const char* PacketName(CastPacket packet)
{
    return packet == CastPacket::Magic ? "magic" : "area";
}
} // namespace

// The cast from one frame standing on: `start` starts it, then the main scene's frames run until it is over
// (RecordCast): the caster stands again and nothing lives beyond `standingMost`, or the caster is left in an action it
// cannot play. The target is recorded under its name; the network gets the caster's requests, when it is the hero's.
// What the cast leaves is the caller's to tear down, then clear (ClearCastLeftovers).
Record PlayCast(const PoolImage& image, const BlurImage& blurImage, CHARACTER* caster, const char* targetName,
                CHARACTER* target, FakeNetwork::Scope* network, const std::function<void(Record&)>& start,
                const LiveCounts& standingMost, const Conditions& conditions, Record* draws)
{
    const SeedScope seedScope(conditions.seed);
    StandBeforeCast(image, blurImage);
    // The cast is over once nothing lives beyond what the standing caster keeps alive at most (MeasureStanding).
    LiveCounts standing = CountLive();
    for (const auto& [name, count] : standingMost)
        standing[name] = std::max(standing[name], count);
    ClearTerrainLight();
    GetAudio().events.clear();
    const int standingAction = caster->Object.CurrentAction;
    const std::vector<eBuffState> casterBuffs = BuffsOf(caster->Object);
    const std::vector<eBuffState> targetBuffs = BuffsOf(target->Object);
    bool buffsEnded = false;
    const auto casterBefore = std::make_unique<CHARACTER>(*caster);
    const auto targetBefore = std::make_unique<CHARACTER>(*target);

    Record record;
    start(record);
    RecordCastFrame(record, "cast: ", *caster, *casterBefore, targetName, *target, *targetBefore);
    std::vector<FakeNetwork::Request> requests = KeepRequests(record, "cast: ", network);

    int frame = 0;
    int afterDeath = -1;
    // The limit is game time: as many reference frames at either frame factor.
    const int frameLimit = static_cast<int>(std::ceil(CastFrameLimit / conditions.frameFactor));
    ReferenceFrameClock clock;
    while (afterDeath < FramesAfterDeath && frame < frameLimit)
    {
        clock.Step();
        // The server's answer to what the hero sent the frame before, which the packet queue hands the frame's start.
        for (const FakeNetwork::Request& request : requests)
            EchoRequest(request, *caster);
        // The game drops the sprites of the last frame before it moves the next.
        ClearSprites();
        MoveCastFrame();
        ++frame;
        DrawRecorder::DrawFrame(draws, FramePrefix(frame), [] { RenderCharactersClient(); });
        RecordCastFrame(record, FramePrefix(frame), *caster, *casterBefore, targetName, *target, *targetBefore);
        requests = KeepRequests(record, FramePrefix(frame), network);
        if (afterDeath >= 0)
        {
            ++afterDeath;
        }
        else if (CasterStands(*caster, standingAction))
        {
            if (!buffsEnded)
            {
                EndCastBuffs(record, FramePrefix(frame), "caster", *caster, casterBuffs);
                EndCastBuffs(record, FramePrefix(frame), targetName, *target, targetBuffs);
                buffsEnded = true;
            }
            if (LivesBeyond(standing).empty())
                afterDeath = 0;
        }
        else if (ActionFrozen(*caster))
        {
            record.push_back(
                {FramePrefix(frame) + "caster.frozen", "action " + std::to_string(caster->Object.CurrentAction)});
            afterDeath = 0;
        }
    }
    record.push_back({"frames", std::to_string(frame)});
    if (afterDeath < 0)
    {
        // What kept it from ending.
        record.push_back({"truncated", "true"});
        if (!CasterStands(*caster, standingAction))
            record.push_back({"alive.caster", "action " + std::to_string(caster->Object.CurrentAction) +
                                                  " attackTime " + std::to_string(caster->AttackTime)});
        for (const auto& [name, count] : LivesBeyond(standing))
            record.push_back({"alive." + name, std::to_string(count)});
    }
    return record;
}

// What a cast leaves in the pools and systems, gone: the next recording starts from the image.
void ClearCastLeftovers(const PoolImage& image, const BlurImage& blurImage)
{
    RestorePools(image);
    RestoreBlurs(blurImage);
    Render::Effects::Systems::GameSystemWorld().Clear();
}

Record RecordCast(const CastCall& call, const Conditions& conditions, Record* draws)
{
    CullFrameAtStart = EffectCullFrame();
    GetAudio().events.clear();
    PinnedWorld::PinnedGlobals pinned(conditions.frameFactor, &GetAudio());
    PinnedFrustum frustum;
    PinnedStartUpData startUp;
    const FreshSkillSystems skillSystems;
    StillWind wind;
    World& world = GetWorld();
    const PoolImage& image = GetImage(SlotPattern::A);
    const BlurImage& blurImage = GetBlurImage(SlotPattern::A);
    // Played twice from the same start: once standing to count what the caster keeps alive, then the cast. A recording
    // does not depend on what ran before it, so the first pass leaves the second as it would be alone.
    LiveCounts standingMost;
    const auto pass = [&](bool measure)
    {
        world.ResetCharacters();
        world.ResetModels();
        CastData::ShareInto(world, gCharacterManager.GetBaseClass(call.casterClass), call.weapons);
        // The hero's speeds, which the game plays every player's attack and skill actions at (SetAttackSpeed, called
        // when the hero's stats arrive).
        CharacterAttribute->AttackSpeed = static_cast<WORD>(call.attackSpeed);
        CharacterAttribute->MagicSpeed = static_cast<WORD>(call.attackSpeed);
        SetAttackSpeed();
        const CastKeys keys(world);
        const bool heroCasts = call.caster == CastCaster::Hero;
        // The hero's requests go to a stand-in for the network library; another player's cast sends nothing.
        std::optional<FakeNetwork::Scope> network;
        if (heroCasts)
            network.emplace();
        CHARACTER* caster = SetUpCaster(world, call);
        if (heroCasts)
            SetUpHeroCast(world, call, caster);
        CHARACTER* const target = call.target == CastTarget::Caster ? caster : world.Monster();
        const auto start = [&](Record& record)
        {
            if (heroCasts)
                PressSkill(record, call, caster, *world.Monster());
            else
                SendCast(call, *caster, *target);
        };
        Record record;
        if (measure)
            standingMost = MeasureStanding(image, blurImage, conditions);
        else
            record = PlayCast(image, blurImage, caster, "monster", world.Monster(), network ? &*network : nullptr,
                              start, standingMost, conditions, draws);
        TearDownCaster(caster);
        ClearCastLeftovers(image, blurImage);
        return record;
    };
    pass(true);
    return pass(false);
}

namespace
{
// The server map and stage a monster acts on, while it lives, as the game's map load sets them (WorldActive the world
// the client loads for the map).
class ServerMapScope
{
public:
    ServerMapScope(int map, int stage)
        : m_map(gMapManager.GetServerMap()), m_stage(gMapManager.GetServerStage()), m_world(gMapManager.WorldActive)
    {
        gMapManager.SetServerMap(map);
        gMapManager.SetServerStage(stage);
    }
    ~ServerMapScope()
    {
        gMapManager.SetServerMap(m_map);
        gMapManager.SetServerStage(m_stage);
        gMapManager.WorldActive = m_world;
    }
    ServerMapScope(const ServerMapScope&) = delete;
    ServerMapScope& operator=(const ServerMapScope&) = delete;

private:
    int m_map;
    int m_stage;
    int m_world;
};

// The bones the monster animates into: CreateCharacterPointer leaves them unset, and its first move sets them.
vec34_t* MonsterCasterBones()
{
    static const std::unique_ptr<vec34_t[]> bones{new vec34_t[MAX_BONES]{}};
    return bones.get();
}

// The pinned monster made the call's monster where it stands, with its key: CreateCharacter finds it by the key.
CHARACTER* SetUpMonsterCaster(World& world, const MonsterCastCall& call)
{
    CHARACTER* pinned = world.Monster();
    // The pinned monster's bones are the pinned world's, not its to free: the next ResetCharacters gives them back.
    pinned->Object.BoneTransform = nullptr;
    CHARACTER* monster =
        CastData::MakeMonster(call.monster, PinnedWorld::HeroTileX + 2, PinnedWorld::HeroTileY, CastMonsterKey);
    REQUIRE_MESSAGE(monster == pinned, "monster " << call.monster << " was made in another slot");
    delete[] monster->Object.BoneTransform;
    std::memset(MonsterCasterBones(), 0, sizeof(vec34_t) * MAX_BONES);
    monster->Object.BoneTransform = MonsterCasterBones();
    return monster;
}

// What the monster's creation keeps beyond the recording: the lists of live monsters, its companions and parts.
void TearDownMonsterCaster(CHARACTER* monster)
{
    GameLogic::Monsters::Setup::ForgetLive(*monster);
    GameLogic::Monsters::Unknown::Forget(*monster);
    TearDownCaster(monster);
}

// The server's packet that has the monster act on the hero.
void SendMonsterCast(const MonsterCastCall& call, const CHARACTER& monster, const CHARACTER& hero)
{
    switch (call.packet)
    {
    case MonsterPacket::Attack:
    {
        PRECEIVE_ACTION packet{};
        packet.KeyH = static_cast<BYTE>(monster.Key >> 8);
        packet.KeyL = static_cast<BYTE>(monster.Key & 0xFF);
        // The server's direction, one of eight from 1 (ReceiveAction's (Angle - 1) * 45): toward the hero.
        const float angle = CreateAngle2D(monster.Object.Position, hero.Object.Position);
        packet.Angle = static_cast<BYTE>(static_cast<int>(angle / 45.f + 0.5f) % 8 + 1);
        packet.Action = AT_ATTACK1;
        packet.TargetKeyH = static_cast<BYTE>(hero.Key >> 8);
        packet.TargetKeyL = static_cast<BYTE>(hero.Key & 0xFF);
        ReceiveAction(reinterpret_cast<const BYTE*>(&packet), sizeof(packet));
        return;
    }
    case MonsterPacket::MonsterSkill:
    {
        PRECEIVE_MONSTERSKILL packet{};
        packet.MagicH = static_cast<BYTE>(call.skill >> 8);
        packet.MagicL = static_cast<BYTE>(call.skill & 0xFF);
        packet.SourceKey = static_cast<WORD>(monster.Key);
        // The target's key as it is: ReceiveMonsterSkill finds the target by it.
        packet.TargetKey = static_cast<WORD>(hero.Key);
        ReceiveMonsterSkill(reinterpret_cast<const BYTE*>(&packet), sizeof(packet), FALSE);
        return;
    }
    case MonsterPacket::Magic:
    case MonsterPacket::Area:
    {
        CastCall cast;
        cast.skill = call.skill;
        cast.packet = call.packet == MonsterPacket::Magic ? CastPacket::Magic : CastPacket::Area;
        SendCast(cast, monster, hero);
        return;
    }
    }
}

const char* MonsterPacketName(MonsterPacket packet)
{
    switch (packet)
    {
    case MonsterPacket::Attack:
        return "attack";
    case MonsterPacket::MonsterSkill:
        return "monster skill";
    case MonsterPacket::Magic:
        return "magic";
    case MonsterPacket::Area:
        return "area";
    }
    return "?";
}
} // namespace

Record RecordMonsterCast(const MonsterCastCall& call, const Conditions& conditions, Record* draws)
{
    CullFrameAtStart = EffectCullFrame();
    GetAudio().events.clear();
    PinnedWorld::PinnedGlobals pinned(conditions.frameFactor, &GetAudio());
    PinnedFrustum frustum;
    PinnedStartUpData startUp;
    CastData::LoadMonsterData();
    const FreshSkillSystems skillSystems;
    StillWind wind;
    World& world = GetWorld();
    const PoolImage& image = GetImage(SlotPattern::A);
    const BlurImage& blurImage = GetBlurImage(SlotPattern::A);
    // The hero it acts on: a Dark Knight with the recordings' Kris, standing.
    CastCall heroCall;
    heroCall.casterClass = CLASS_KNIGHT;
    heroCall.weapons = {Data::Items::MakeItemType(0, 0), -1};
    heroCall.caster = CastCaster::Hero;
    const ServerMapScope map(call.map, call.stage);
    // Played twice from the same start, as RecordCast's are: standing, then the cast.
    LiveCounts standingMost;
    const auto pass = [&](bool measure)
    {
        world.ResetCharacters();
        world.ResetModels();
        CastData::ShareInto(world, CLASS_KNIGHT, heroCall.weapons);
        CharacterAttribute->AttackSpeed = 0;
        CharacterAttribute->MagicSpeed = 0;
        SetAttackSpeed();
        const CastKeys keys(world);
        CastData::ShareMonsterInto(world, call.monster, call.map, call.stage);
        CHARACTER* hero = SetUpCaster(world, heroCall);
        CHARACTER* monster = SetUpMonsterCaster(world, call);
        const auto start = [&](Record&) { SendMonsterCast(call, *monster, *hero); };
        Record record;
        if (measure)
            standingMost = MeasureStanding(image, blurImage, conditions);
        else
            record = PlayCast(image, blurImage, monster, "hero", hero, nullptr, start, standingMost, conditions, draws);
        TearDownMonsterCaster(monster);
        TearDownCaster(hero);
        ClearCastLeftovers(image, blurImage);
        return record;
    };
    pass(true);
    return pass(false);
}

std::string Describe(const MonsterCastCall& call, const Conditions& conditions)
{
    std::string text = "monster " + std::to_string(call.monster) + " map " + std::to_string(call.map);
    if (call.stage != 0)
        text += " stage " + std::to_string(call.stage);
    text += std::string(" ") + MonsterPacketName(call.packet);
    if (call.packet != MonsterPacket::Attack)
        text += " " + std::to_string(call.skill);
    text += " factor " + Format(conditions.frameFactor);
    if (conditions.seed != PinnedWorld::RecordSeed)
        text += " seed " + std::to_string(conditions.seed);
    return text;
}

std::string Describe(const CastCall& call, const Conditions& conditions)
{
    std::string text = "skill " + std::to_string(call.skill) + " class " +
                       std::to_string(static_cast<int>(call.casterClass)) + " weapons";
    for (const int item : call.weapons)
    {
        text +=
            item < 0 ? " -" : " " + std::to_string(item / MAX_ITEM_INDEX) + "/" + std::to_string(item % MAX_ITEM_INDEX);
    }
    text += call.caster == CastCaster::Hero ? std::string(" hero") : std::string(" ") + PacketName(call.packet);
    if (call.target == CastTarget::Caster)
        text += " on self";
    if (call.attackSpeed != 0)
        text += " speed " + std::to_string(call.attackSpeed);
    text += " factor " + Format(conditions.frameFactor);
    if (conditions.seed != PinnedWorld::RecordSeed)
        text += " seed " + std::to_string(conditions.seed);
    return text;
}

std::vector<Difference> Compare(const Record& expected, const Record& actual)
{
    std::map<std::string, std::pair<std::string, std::string>> values;
    for (const RecordedValue& value : expected)
        values[value.path] = {value.value, "unchanged"};
    for (const RecordedValue& value : actual)
    {
        auto [it, inserted] = values.try_emplace(value.path, "unchanged", value.value);
        if (!inserted)
            it->second.second = value.value;
    }
    std::vector<Difference> differences;
    for (const auto& [path, pair] : values)
    {
        if (pair.first != pair.second)
            differences.push_back({path, pair.first, pair.second});
    }
    return differences;
}

std::optional<std::string> Find(const Record& record, std::string_view path)
{
    for (const RecordedValue& value : record)
    {
        if (value.path == path)
            return value.value;
    }
    return std::nullopt;
}

std::uint64_t Digest(const Record& record)
{
    std::uint64_t hash = 1469598103934665603ull;
    for (const char character : ToText(record))
        hash = (hash ^ static_cast<unsigned char>(character)) * 1099511628211ull;
    return hash;
}

namespace
{
std::string FormatVector(const std::array<float, 3>& values)
{
    return Format(values[0]) + "/" + Format(values[1]) + "/" + Format(values[2]);
}
} // namespace

std::string Describe(const EffectCall& call, const Conditions& conditions)
{
    return "type " + std::to_string(call.type) + " " + DescribeArguments(call, conditions);
}

// The position, angle and light are named only when they are not the default
// ones, which keeps the lines of the creation baseline short.
std::string DescribeArguments(const EffectCall& call, const Conditions& conditions)
{
    const EffectCall defaults;
    std::string geometry;
    if (call.position != defaults.position || call.angle != defaults.angle || call.light != defaults.light)
    {
        geometry = " position " + FormatVector(call.position) + " angle " + FormatVector(call.angle) + " light " +
                   FormatVector(call.light);
    }
    return "subType " + std::to_string(call.subType) + " owner " + OwnerName(call.owner) + geometry + " scale " +
           Format(call.scale) + " pkKey " + std::to_string(call.pkKey) + " skill " + std::to_string(call.skillIndex) +
           "/" + std::to_string(call.skill) + "/" + std::to_string(call.skillSerialNum) + " target " +
           std::to_string(call.targetIndex) + " frameFactor " + Format(conditions.frameFactor) + " pattern " +
           (conditions.pattern == SlotPattern::A ? "A" : "B");
}

std::string DescribeArguments(const ParticleCall& call, const Conditions& conditions)
{
    const ParticleCall defaults;
    std::string geometry;
    if (call.position != defaults.position || call.angle != defaults.angle || call.light != defaults.light)
    {
        geometry = " position " + FormatVector(call.position) + " angle " + FormatVector(call.angle) + " light " +
                   FormatVector(call.light);
    }
    return "subType " + std::to_string(call.subType) + " owner " + OwnerName(call.owner) + geometry + " scale " +
           Format(call.scale) + " frameFactor " + Format(conditions.frameFactor) + " pattern " +
           (conditions.pattern == SlotPattern::A ? "A" : "B");
}

std::string ToText(const Record& record)
{
    std::string text;
    for (const RecordedValue& value : record)
        text += value.path + " = " + value.value + "\n";
    return text;
}

std::string ToText(const std::vector<Difference>& differences)
{
    std::string text;
    for (const Difference& difference : differences)
        text += difference.path + ": " + difference.expected + " -> " + difference.actual + "\n";
    return text;
}

} // namespace EffectRecorder
