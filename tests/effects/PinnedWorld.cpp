#include "stdafx.h"

#include "PinnedWorld.h"

#include "EffectTestData.h"

#include "Core/Platform/IPlatformAudio.h"
#include "GameLogic/Monsters/MonsterModelTimers.h"
#include "GameLogic/Monsters/UnknownMonsters.h"
#include "GameLogic/Skills/SkillEffectMgr.h"
#include "Render/Effects/EffectClock.h"
#include "Render/Effects/ZzzEffect.h"
#include "World/MapInfra/MapManager.h"

#include <algorithm>
#include <array>
#include <cstring>
#include <memory>

namespace PinnedWorld
{
namespace
{
std::uint64_t s_unnamedDrawKeys = 0;

struct KeyPlace
{
    const void* begin;
    std::size_t count;   // elements
    std::size_t element; // bytes of one
};

// A draw's key as the place it is in, the element there and its byte in the element: the same in every process, and
// the same when a member is added after the keyed one.
std::uint64_t DrawKeyPlace(const void* key)
{
    World& world = GetWorld();
    const std::array<KeyPlace, 12> places{{
        {Effects, MAX_EFFECTS, sizeof(OBJECT)},
        {g_SkillEffects.GetEffect(0), MAX_SKILL_EFFECTS, sizeof(OBJECT)},
        {Sprites, MAX_SPRITES, sizeof(OBJECT)},
        {Joints, MAX_JOINTS, sizeof(JOINT)},
        {Particles, MAX_PARTICLES, sizeof(PARTICLE)},
        {Leaves, MAX_LEAVES, sizeof(PARTICLE)},
        {Points, MAX_POINTS, sizeof(PARTICLE)},
        {Boids, MAX_BOIDS, sizeof(OBJECT)},
        {Fishs, MAX_FISHS, sizeof(OBJECT)},
        {world.characters.get(), MAX_CHARACTERS_CLIENT + 1, sizeof(CHARACTER)},
        {&world.patternObject, 1, sizeof(OBJECT)},
        {&world.ownerJoint, 1, sizeof(JOINT)},
    }};
    const auto at = reinterpret_cast<std::uintptr_t>(key);
    for (std::size_t place = 0; place < places.size(); ++place)
    {
        const auto begin = reinterpret_cast<std::uintptr_t>(places[place].begin);
        const std::size_t element = places[place].element;
        if (at >= begin && at - begin < places[place].count * element)
        {
            const std::uint64_t index = (at - begin) / element;
            const std::uint64_t byte = (at - begin) % element;
            return (static_cast<std::uint64_t>(place + 1) << 48) | (index << 20) | byte;
        }
    }
    ++s_unnamedDrawKeys;
    return at;
}

void FillBones(Bones& bones, float base)
{
    float value = base;
    for (int i = 0; i < MAX_BONES; ++i)
    {
        for (auto& row : bones[i])
        {
            for (float& element : row)
            {
                element = value;
                value += 0.125f;
            }
        }
    }
}

// CreateCharacterPointer leaves BoneTransform uninitialised (new vec34_t[]), so it points at bones with fixed values.
void SetUpCharacter(CHARACTER* character, int model, unsigned char tileX, Bones& bones, float boneBase)
{
    CreateCharacterPointer(character, model, tileX, HeroTileY, OwnerAngle);
    delete[] character->Object.BoneTransform;
    FillBones(bones, boneBase);
    character->Object.BoneTransform = bones.get();
    // OBJECT's constructor leaves it as it was; the game sets it when a skill picks a target. No target here.
    character->Object.m_sTargetIndex = -1;
}
} // namespace

World& GetWorld()
{
    static World world = []
    {
        World created;
        CHARACTER* previousCharacters = CharactersClient;
        CHARACTER* previousHero = Hero;
        CharactersClient = created.characters.get();
        Hero = created.Hero();
        SetUpCharacter(created.Hero(), MODEL_PLAYER, HeroTileX, created.heroBones, 1.f);
        SetUpCharacter(created.Monster(), MonsterModel, HeroTileX + 2, created.monsterBones, -1.f);
        created.ResetModels();
        FillBones(created.patternBones, 500.f);
        created.heroBefore = created.Hero()->Object;
        created.monsterBefore = created.Monster()->Object;
        std::copy_n(created.characters.get(), MAX_CHARACTERS_CLIENT + 1, created.charactersBefore.get());
        CharactersClient = previousCharacters;
        Hero = previousHero;
        return created;
    }();
    return world;
}

void World::ResetCharacters()
{
    std::copy_n(charactersBefore.get(), MAX_CHARACTERS_CLIENT + 1, characters.get());
    ownerJoint = JOINT{};
    ownerJoint.Live = true;
}

World::~World()
{
    if (!models)
        return;
    for (int i = 0; i < MAX_MODELS; ++i)
    {
        if (models[i].Actions == actions.get())
            models[i].Actions = nullptr;
        if (models[i].Bones == bones.get())
            models[i].Bones = nullptr;
    }
}

void World::ShareModel(int slot, BMD& owner)
{
    BMD& model = models[slot];
    if (model.Actions == actions.get())
        model.Actions = nullptr; // not the model's to free
    if (model.Bones == bones.get())
        model.Bones = nullptr;
    model.ShareFrom(owner);
    // The bones the game's code gives the owner's slot (SetUpPlayerModel), which sharing leaves to each slot.
    model.BoneHead = owner.BoneHead;
    std::copy(std::begin(owner.BoneFoot), std::end(owner.BoneFoot), std::begin(model.BoneFoot));
}

void World::ResetModels()
{
    // The bones a model animates into, as the program starts them: an empty model animates nothing, so code that reads
    // them after would read what an earlier recording left, and the next Animation would take the slots past an
    // earlier model's bones for identity.
    ResetBoneTransform();
    for (int i = 0; i < MAX_MODELS; ++i)
    {
        BMD& model = models[i];
        if (model.Actions == actions.get())
            model.Actions = nullptr; // not the model's to free
        if (model.Bones == bones.get())
            model.Bones = nullptr;
        std::destroy_at(&model);
        // BMD's constructor leaves most of its members as they were: zero them first.
        std::memset(static_cast<void*>(&model), 0, sizeof(BMD));
        std::construct_at(&model);
        // What effect code transforms by and animates with (TransformPosition, TransformByObjectBone, Animation,
        // PlayAnimation): an unscaled body at the origin, unturned, at the start of its first action.
        model.BodyScale = 1.f;
        Vector(0.f, 0.f, 0.f, model.BodyOrigin);
        Vector(0.f, 0.f, 0.f, model.BodyAngle);
        model.BodyHeight = 0.f;
        Vector(0.f, 0.f, 0.f, model.BodyLight);
        model.BoneHead = 0;
        model.Velocity = 0.f;
        model.CurrentAction = 0;
        model.PriorAction = 0;
        model.CurrentAnimation = 0.f;
        model.CurrentAnimationFrame = 0;
        model.Actions = actions.get();
        model.NumBones = MAX_BONES;
        model.Bones = bones.get();
    }
    // Non-zero, so a life of frames / PlaySpeed ends, and the speed most of the player's actions have
    // (ZzzCharacter.cpp).
    Action_t action{};
    action.PlaySpeed = 0.25f;
    std::fill_n(actions.get(), MaxActions, action);
    std::fill_n(bones.get(), MAX_BONES, Bone_t{});
    // The owners' models have a fixed bone count within the owners' bone arrays, for code that picks a random
    // bone: the recorded picks stay the same when the arrays grow.
    constexpr short OwnerBones = 200;
    static_assert(OwnerBones <= MAX_BONES);
    models[MODEL_PLAYER].NumBones = OwnerBones;
    models[MonsterModel].NumBones = OwnerBones;
    // The effect models the catalogue names parts of resolve those names as in the game; MeshOf reads no more names
    // than the model has meshes.
    for (const EffectTestData::EffectModelParts& parts : EffectTestData::ShippedEffectModelParts())
    {
        models[parts.type].NumMeshs = parts.meshCount;
        models[parts.type].SetPartNames(parts.names);
    }
}

std::uint64_t UnnamedDrawKeys()
{
    return s_unnamedDrawKeys;
}

PinnedGlobals::PinnedGlobals(float frameFactor, mu::IPlatformAudio* audio)
    : m_frameFactor(FPS_ANIMATION_FACTOR), m_worldTime(WorldTime), m_scene(SceneFlag), m_world(gMapManager.WorldActive),
      m_hero(Hero), m_characters(CharactersClient), m_audio(g_platformAudio), m_models(Models),
      m_machine(CharacterMachine), m_attribute(CharacterAttribute), m_mapProcess(g_MapProcess),
      m_drawIdentity(Random::SetDrawIdentity(&DrawKeyPlace))
{
    World& world = GetWorld();
    g_platformAudio = audio;
    FPS_ANIMATION_FACTOR = frameFactor;
    WorldTime = PinnedWorldTime;
    Render::Effects::Clock::Set([] { return PinnedEffectClock; });
    // The game's other clocks on the same one: the monsters' model timers (their timed sounds), the unknown monsters'
    // glow, marks and messages. On the wall clock, a recording depended on when and how fast the machine ran it. (The
    // buffs' clock is the buff system's, which the recordings have none of.)
    GameLogic::Monsters::ModelTimers::SetClock([] { return PinnedEffectClock; });
    GameLogic::Monsters::Unknown::SetClock([] { return PinnedEffectClock; });
    // The draws' frames from the start, so a draw's random values don't depend on how many frames ran before.
    Random::SeedDrawFrame(0);
    // Nothing drawn before: the LODs an earlier recording drew last would hold this one's.
    ForgetObjectDraws();
    SceneFlag = MAIN_SCENE;
    gMapManager.WorldActive = PinnedMap;
    CharactersClient = world.characters.get();
    Hero = world.Hero();
    Models = world.models.get();
    // Zeroed and unequipped as the game starts it (Winmain's memset, then CHARACTER_MACHINE::Init): a zeroed slot would
    // be item 0, a sword, in every slot.
    std::memset(static_cast<void*>(world.machine.get()), 0, sizeof(CHARACTER_MACHINE));
    for (ITEM& item : world.machine->Equipment)
        item.Type = -1;
    CharacterMachine = world.machine.get();
    CharacterAttribute = &CharacterMachine->Character;
    g_MapProcess = world.mapProcess;
}

PinnedGlobals::~PinnedGlobals()
{
    FPS_ANIMATION_FACTOR = m_frameFactor;
    WorldTime = m_worldTime;
    Render::Effects::Clock::Set(nullptr);
    GameLogic::Monsters::ModelTimers::SetClock(nullptr);
    GameLogic::Monsters::Unknown::SetClock(nullptr);
    SceneFlag = m_scene;
    gMapManager.WorldActive = m_world;
    Hero = m_hero;
    CharactersClient = m_characters;
    g_platformAudio = m_audio;
    Models = m_models;
    CharacterMachine = m_machine;
    CharacterAttribute = m_attribute;
    g_MapProcess = m_mapProcess;
    Random::SetDrawIdentity(m_drawIdentity);
}
} // namespace PinnedWorld
