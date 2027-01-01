#include "doctest.h"

#include "stdafx.h"

#include "Engine/Object/AppearanceLayers.h"
#include "Engine/Object/w_CharacterInfo.h"

#include <memory>
#include <string_view>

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

void Wolf(const CHARACTER&, MountLook& look)
{
    if (look.model == 7)
        look = {.model = 40, .renderStyle = "wolf", .effect = "wolfFire"};
}

void NoEffect(const CHARACTER&, MountLook& look)
{
    look.effect = {};
}
float SaddleHigher(const CHARACTER&)
{
    return 12.f;
}

float SaddleLower(const CHARACTER&)
{
    return -2.f;
}

float Faster(const CHARACTER&, float speed)
{
    return speed + 2.f;
}

float Twice(const CHARACTER&, float speed)
{
    return speed * 2.f;
}

const wchar_t* NoName(const CHARACTER&)
{
    return nullptr;
}

const wchar_t* WolfName(const CHARACTER&)
{
    return L"Wolf";
}

const wchar_t* FoxName(const CHARACTER&)
{
    return L"Fox";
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

TEST_CASE("Each appearance layer changes the mount look of the one before [render]")
{
    const auto character = std::make_unique<CHARACTER>();
    CHECK(DrawnMountLook(*character, 7).model == 7);
    CHECK(DrawnMountLook(*character, 7).renderStyle.empty());

    const int wolf = AddAppearanceLayer({.mountLook = &Wolf});
    const int noEffect = AddAppearanceLayer({.mountLook = &NoEffect});
    const MountLook look = DrawnMountLook(*character, 7);
    CHECK(look.model == 40);
    CHECK(look.renderStyle == "wolf");
    CHECK(look.effect.empty());
    CHECK(DrawnMountLook(*character, 8).model == 8);

    RemoveAppearanceLayer(noEffect);
    CHECK(DrawnMountLook(*character, 7).effect == "wolfFire");
    RemoveAppearanceLayer(wolf);
    CHECK(DrawnMountLook(*character, 7).model == 7);
}
TEST_CASE("The rider's lift of a mount look is the sum of the layers' [render]")
{
    const auto character = std::make_unique<CHARACTER>();
    CHECK(DrawnRiderLift(*character) == 0.f);

    const int higher = AddAppearanceLayer({.riderLift = &SaddleHigher});
    const int lower = AddAppearanceLayer({.riderLift = &SaddleLower});
    CHECK(DrawnRiderLift(*character) == 10.f);

    RemoveAppearanceLayer(lower);
    CHECK(DrawnRiderLift(*character) == 12.f);
    RemoveAppearanceLayer(higher);
    CHECK(DrawnRiderLift(*character) == 0.f);
}

TEST_CASE("Each appearance layer changes the rider's speed of the one before [render]")
{
    const auto character = std::make_unique<CHARACTER>();
    CHECK(DrawnRiderSpeed(*character, 19.f) == 19.f);

    const int faster = AddAppearanceLayer({.riderSpeed = &Faster});
    const int twice = AddAppearanceLayer({.riderSpeed = &Twice});
    CHECK(DrawnRiderSpeed(*character, 19.f) == 42.f);

    RemoveAppearanceLayer(faster);
    CHECK(DrawnRiderSpeed(*character, 19.f) == 38.f);
    RemoveAppearanceLayer(twice);
    CHECK(DrawnRiderSpeed(*character, 19.f) == 19.f);
}

TEST_CASE("A mount's name is the first one a layer gives [render]")
{
    const auto character = std::make_unique<CHARACTER>();
    CHECK(DrawnMountName(*character) == nullptr);

    const int none = AddAppearanceLayer({.mountName = &NoName});
    CHECK(DrawnMountName(*character) == nullptr);
    const int wolf = AddAppearanceLayer({.mountName = &WolfName});
    const int fox = AddAppearanceLayer({.mountName = &FoxName});
    CHECK(std::wstring_view(DrawnMountName(*character)) == L"Wolf");

    RemoveAppearanceLayer(wolf);
    CHECK(std::wstring_view(DrawnMountName(*character)) == L"Fox");
    RemoveAppearanceLayer(fox);
    RemoveAppearanceLayer(none);
    CHECK(DrawnMountName(*character) == nullptr);
}
