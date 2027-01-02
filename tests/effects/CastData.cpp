#include "stdafx.h"

#include "CastData.h"

#include "EffectTestData.h"
#include "PinnedWorld.h"

#include "Core/Utilities/_GlobalFunctions.h"
#include "Data/DataHandler/BuffData/BuffStorage.h"
#include "Data/DataHandler/ItemData/ItemDataHandler.h"
#include "Data/DataHandler/ItemData/ItemJsonStorage.h"
#include "Data/DataHandler/SkillData/MasterSkillStorage.h"
#include "Data/DataHandler/SkillData/SkillStorage.h"
#include "Data/DataHandler/SoundData/SoundEventStorage.h"
#include "Data/DataHandler/SoundData/SoundFileStorage.h"
#include "Data/DataHandler/LoadData.h"
#include "Data/DataHandler/MonsterData/MonsterDataHandler.h"
#include "Data/DataHandler/MonsterData/MonsterModelLoader.h"
#include "Data/GameConfig/GameConfig.h"
#include "Data/GameData/ItemData/ItemModelSlots.h"
#include "Data/GameData/ItemData/ItemType.h"
#include "Data/GameData/MonsterData/MonsterDatabase.h"
#include "Data/GameData/MonsterData/MonsterDefinition.h"
#include "Data/GameData/MonsterData/MonsterModelSlots.h"
#include "Engine/AI/ZzzAI.h"
#include "Engine/Object/PlayerBodyModels.h"
#include "Engine/Object/ZzzCharacter.h"
#include "Engine/Object/ZzzOpenData.h"
#include "GameLogic/Monsters/MonsterSetupApply.h"
#include "Render/Models/Gltf/GlbLoader.h"
#include "Render/Models/ZzzBMD.h"
#include "Render/Sprites/GpuUploadSkip.h"
#include "Render/Textures/TextureFailure.h"
#include "UI/Core/WindowSystem.h"
#include "UI/Options/OptionWindow.h"

#include "doctest.h"

#include <algorithm>
#include <cstring>
#include <filesystem>
#include <map>
#include <memory>
#include <optional>
#include <string>
#include <vector>

namespace CastData
{
namespace
{
// Works in the client folder (src/bin, above the shipped Data folder) while it lives, as the game opens its files
// from there.
class InClientFolder
{
public:
    InClientFolder() : m_previous(std::filesystem::current_path())
    {
        std::filesystem::current_path(EffectTestData::ShippedEffectDirectory().parent_path().parent_path());
    }
    ~InClientFolder()
    {
        std::filesystem::current_path(m_previous);
    }
    InClientFolder(const InClientFolder&) = delete;
    InClientFolder& operator=(const InClientFolder&) = delete;

private:
    std::filesystem::path m_previous;
};

// The opened models, by model slot: the recording's slots share their data.
struct Cache
{
    Cache()
    {
        // BMD's constructor leaves most of its members as they were, and opening a file releases what the slot held:
        // zero them first, as PinnedWorld::World::ResetModels does.
        for (int i = 0; i < MAX_MODELS; ++i)
        {
            std::destroy_at(&models[i]);
            std::memset(static_cast<void*>(&models[i]), 0, sizeof(BMD));
            std::construct_at(&models[i]);
        }
    }

    std::unique_ptr<BMD[]> models{new BMD[MAX_MODELS]};
    // The slots each opening filled: a recording shares only its own caster's, as the game has only those opened for
    // a player of that class with those weapons (a skill that draws another class's body or weapon draws a stand-in).
    std::optional<std::vector<int>> playerSlots;
    std::map<int, std::vector<int>> classSlots;
    std::map<int, int> itemSlots;
    // The monster whose models are opened, and their slots.
    int monster = -1;
    std::vector<int> monsterSlots;
    // The models a monster the game cannot show as itself is made with (Unknown::Create), opened once.
    std::optional<std::vector<int>> unknownSlots;
    // Each opened slot's actions as the opening left them. The game changes the player's action speeds as it plays
    // (SetAttackSpeed, the walk speeds MoveCharacter sets): each recording starts from these, not from the last one's.
    std::map<int, std::vector<Action_t>> openedActions;
    Data::Items::ItemModelDataLoadResult itemModels;
    std::vector<ITEM_ATTRIBUTE> items;
};

Cache& GetCache()
{
    static Cache cache;
    return cache;
}

// The game opens the player and its bodies through gLoadData into Models, from the client folder, and sets the player's
// model up there.
class OpeningInto
{
public:
    explicit OpeningInto(BMD* models) : m_previous(Models)
    {
        Models = models;
    }
    ~OpeningInto()
    {
        Models = m_previous;
    }
    OpeningInto(const OpeningInto&) = delete;
    OpeningInto& operator=(const OpeningInto&) = delete;

private:
    BMD* m_previous;
    InClientFolder m_client;
};

bool Filled(const BMD& model)
{
    return model.Meshs != nullptr || model.NumActions > 0;
}

void KeepOpenedActions(Cache& cache, int slot)
{
    const BMD& model = cache.models[slot];
    cache.openedActions[slot].assign(model.Actions, model.Actions + (model.Actions != nullptr ? model.NumActions : 0));
}

void RestoreOpenedActions(Cache& cache, int slot)
{
    const std::vector<Action_t>& opened = cache.openedActions.at(slot);
    std::ranges::copy(opened, cache.models[slot].Actions);
}

// Runs `open` into the cache's slots and gives the slots it filled.
template <typename Open> std::vector<int> FilledBy(Cache& cache, Open&& open)
{
    std::vector<bool> filledBefore(MAX_MODELS);
    for (int slot = 0; slot < MAX_MODELS; ++slot)
        filledBefore[slot] = Filled(cache.models[slot]);
    {
        const OpeningInto opening(cache.models.get());
        open();
    }
    std::vector<int> slots;
    for (int slot = 0; slot < MAX_MODELS; ++slot)
    {
        if (!filledBefore[slot] && Filled(cache.models[slot]))
            slots.push_back(slot);
    }
    for (const int slot : slots)
        KeepOpenedActions(cache, slot);
    return slots;
}

const std::vector<int>& OpenPlayer(Cache& cache)
{
    if (!cache.playerSlots)
    {
        cache.playerSlots =
            FilledBy(cache,
                     []
                     {
                         REQUIRE_MESSAGE(gLoadData.AccessModel(MODEL_PLAYER, L"Data\\Player\\", L"Player"),
                                         "Data/Player/Player.glb");
                         // The shadow body OpenPlayers opens with it: skill joints skin it to the
                         // caster's pose.
                         REQUIRE_MESSAGE(gLoadData.AccessModel(MODEL_SHADOW_BODY, L"Data\\Player\\", L"Shadow", 1),
                                         "Data/Player/Shadow01");
                         // Its actions' speeds and its head as OpenPlayers gives them, at the pinned
                         // hero's attack speeds.
                         SetUpPlayerModel();
                     });
    }
    return *cache.playerSlots;
}

const std::vector<int>& OpenClass(Cache& cache, int baseClass)
{
    const auto opened = cache.classSlots.find(baseClass);
    if (opened != cache.classSlots.end())
        return opened->second;
    return cache.classSlots[baseClass] = FilledBy(cache,
                                                  [baseClass]
                                                  {
                                                      Engine::Object::OpenPlayerClassBodyParts(
                                                          baseClass, GameConfig::GetInstance().GetUseS6PlayerModels());
                                                  });
}

int OpenItem(Cache& cache, int itemType)
{
    const auto opened = cache.itemSlots.find(itemType);
    if (opened != cache.itemSlots.end())
        return opened->second;
    if (cache.itemModels.models.empty())
    {
        const InClientFolder client;
        cache.itemModels = Data::Items::LoadItemModelDataDirectory(Data::Items::GetItemModelDataDirectory());
    }
    const int group = itemType / MAX_ITEM_INDEX;
    const int number = itemType % MAX_ITEM_INDEX;
    const auto entry = std::ranges::find_if(cache.itemModels.models, [group, number](const auto& model)
                                            { return model.group == group && model.number == number; });
    REQUIRE_MESSAGE(entry != cache.itemModels.models.end(), "item " << group << "/" << number << " has no model");
    const InClientFolder client;
    std::string reason;
    const int slot = Data::Items::ToModelSlot(itemType);
    REQUIRE_MESSAGE(
        Render::Models::Gltf::LoadGlbAsModel(cache.models[slot], std::filesystem::path(entry->file), reason),
        entry->file << ": " << reason);
    KeepOpenedActions(cache, slot);
    return cache.itemSlots[itemType] = slot;
}
} // namespace

ITEM_ATTRIBUTE* LoadStartUpData()
{
    Cache& cache = GetCache();
    if (cache.items.empty())
    {
        const InClientFolder client;
        // The order OpenBasicDataSteps loads them in: the buffs are checked against the items, the skills against both,
        // the master skills against the skills.
        cache.items.assign(MAX_ITEM, ITEM_ATTRIBUTE{});
        ITEM_ATTRIBUTE* const previousItems = ItemAttribute;
        ItemAttribute = cache.items.data();
        std::string error;
        const bool itemsLoaded = g_ItemDataHandler.Load(error);
        ItemAttribute = previousItems;
        REQUIRE_MESSAGE(itemsLoaded, error);
        REQUIRE_MESSAGE(Data::Buffs::LoadBuffs(error), error);
        REQUIRE_MESSAGE(Data::Skills::LoadSkills(error), error);
        REQUIRE_MESSAGE(Data::Skills::LoadMasterSkills(error), error);
        // The code's sound files and the sound events that pick among them (a player's swing by what it holds), as
        // OpenSoundData loads them.
        REQUIRE_MESSAGE(Data::Sounds::LoadSoundFiles(error), error);
        REQUIRE_MESSAGE(Data::Sounds::LoadSoundEvents(error), error);
        // WinMain makes it at start, before any character plays.
        if (!g_BuffSystem)
            g_BuffSystem = BuffStateSystem::Make();
        // The windows the hero's press reads (the option window's auto attack, the inventory's mana potions, the
        // party, the skill list): the game makes them before a character enters the world (Create at start, the main
        // scene's while it loads). Images load without a GPU, as in the other test binaries; auto attack off, so one
        // press is one cast.
        g_strSelectedML = L"Eng";
        Render::Sprites::SetGpuUploadsSkipped(true);
        Render::Textures::SetTextureErrorCollector([](const std::string&) {});
        REQUIRE(g_pNewUISystem->Create());
        REQUIRE(g_pNewUISystem->LoadMainSceneInterface());
        g_pOption->SetAutoAttack(false);
        // The path finder on the map's walls (the pinned map has none), as a map's load sets it.
        InitPath();
    }
    return cache.items.data();
}

void LoadMonsterData()
{
    static bool loaded = false;
    if (loaded)
        return;
    // The models' parts name effect types, checked against the catalogue the shipped systems build.
    EffectTestData::LoadShippedSystems();
    const InClientFolder client;
    std::string error;
    REQUIRE_MESSAGE(g_MonsterDataHandler.Load(error), error);
    REQUIRE_MESSAGE(g_MonsterDataHandler.LoadModels(error), error);
    REQUIRE_MESSAGE(g_MonsterDataHandler.LoadSounds(error), error);
    loaded = true;
}

void ShareMonsterInto(PinnedWorld::World& world, int number, int map, int stage)
{
    Cache& cache = GetCache();
    if (!cache.unknownSlots)
    {
        cache.unknownSlots = FilledBy(cache,
                                      []
                                      {
                                          OpenMonsterModel(MONSTER_MODEL_BULL_FIGHTER);
                                          if (const std::optional<int> slot = Data::Monsters::FindMonsterModelReference(
                                                  g_MonsterDatabase.GetUnknownLook().model))
                                              GameLogic::Monsters::Setup::OpenModel(*slot);
                                      });
    }
    if (cache.monster != number)
    {
        for (const int slot : cache.monsterSlots)
        {
            std::destroy_at(&cache.models[slot]);
            std::memset(static_cast<void*>(&cache.models[slot]), 0, sizeof(BMD));
            std::construct_at(&cache.models[slot]);
            cache.openedActions.erase(slot);
        }
        const Data::Monsters::MonsterDefinition* entry = g_MonsterDatabase.Find(number);
        REQUIRE_MESSAGE(entry != nullptr, "monster " << number << " has no entry");
        std::vector<std::string> models{Data::Monsters::GetModelOnMap(*entry, map, stage)};
        for (const Data::Monsters::MonsterRandomVariant& variant : entry->randomVariants)
            models.push_back(variant.model);
        // A model whose file a test opened before is known missing; this opening tries again.
        Data::Monsters::ModelLoader::ForgetMissingFiles();
        cache.monsterSlots =
            FilledBy(cache,
                     [&models]
                     {
                         for (const std::string& model : models)
                         {
                             if (const std::optional<int> slot = Data::Monsters::FindMonsterModelReference(model))
                                 GameLogic::Monsters::Setup::OpenModel(*slot);
                         }
                     });
        cache.monster = number;
    }
    for (const std::vector<int>* slots : {&*cache.unknownSlots, &cache.monsterSlots})
    {
        for (const int slot : *slots)
        {
            RestoreOpenedActions(cache, slot);
            world.ShareModel(slot, cache.models[slot]);
        }
    }
}

CHARACTER* MakeMonster(int number, int tileX, int tileY, int key)
{
    const InClientFolder client;
    return CreateMonster(static_cast<EMonsterType>(number), tileX, tileY, key);
}

void ShareInto(PinnedWorld::World& world, int baseClass, std::span<const int> itemTypes)
{
    Cache& cache = GetCache();
    std::vector<int> slots = OpenPlayer(cache);
    const std::vector<int>& bodies = OpenClass(cache, baseClass);
    slots.insert(slots.end(), bodies.begin(), bodies.end());
    for (const int itemType : itemTypes)
    {
        if (itemType >= 0)
            slots.push_back(OpenItem(cache, itemType));
    }
    for (const int slot : slots)
    {
        RestoreOpenedActions(cache, slot);
        world.ShareModel(slot, cache.models[slot]);
    }
}
} // namespace CastData
