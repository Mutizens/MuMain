#include "doctest.h"

#include "stdafx.h"

#include "Engine/Object/AppearanceLayers.h"
#include "Engine/Object/w_CharacterInfo.h"

#include <memory>

using namespace Engine::Characters;

namespace
{
int g_read = 0;
AppearanceItemChange g_changed{};

void CountRead(CHARACTER&, std::span<const unsigned char> appearance)
{
    g_read += static_cast<int>(appearance.size());
}

void KeepChange(CHARACTER&, const AppearanceItemChange& change)
{
    g_changed = change;
}

int Double(const CHARACTER&, int model)
{
    return model * 2;
}

int PlusOne(const CHARACTER&, int model)
{
    return model + 1;
}
} // namespace

TEST_CASE("Appearance layers are told what was read and what changed [render]")
{
    const auto character = std::make_unique<CHARACTER>();
    const unsigned char bytes[3] = {1, 2, 3};
    g_read = 0;
    g_changed = {};

    NotifyAppearanceRead(*character, bytes);
    CHECK(g_read == 0);

    const int id = AddAppearanceLayer({.appearanceRead = &CountRead, .itemChanged = &KeepChange});
    NotifyAppearanceRead(*character, bytes);
    NotifyAppearanceItemChanged(*character, {7, 12, 4, 0x20});
    CHECK(g_read == 3);
    CHECK(g_changed.slot == 7);
    CHECK(g_changed.number == 4);
    CHECK(g_changed.level == 0x20);

    RemoveAppearanceLayer(id);
    NotifyAppearanceRead(*character, bytes);
    CHECK(g_read == 3);
}

TEST_CASE("Each appearance layer changes the wing model of the one before [render]")
{
    const auto character = std::make_unique<CHARACTER>();
    CHECK(DrawnWingModel(*character, 5) == 5);

    const int first = AddAppearanceLayer({.wingModel = &Double});
    const int second = AddAppearanceLayer({.wingModel = &PlusOne});
    CHECK(DrawnWingModel(*character, 5) == 11);

    RemoveAppearanceLayer(first);
    CHECK(DrawnWingModel(*character, 5) == 6);
    RemoveAppearanceLayer(second);
    CHECK(DrawnWingModel(*character, 5) == 5);
}
