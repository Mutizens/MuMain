
#include "stdafx.h"
#include "UI/Dialogs/WindowMenu.h"
#include "UI/Dialogs/HingedMenuPlacement.h"
#include "UI/Core/WindowSystem.h"
#include "UI/Core/WindowCommon.h" // ShowSystemMenuDialog
#include "Audio/DSPlaySound.h"
#include "I18N/All.h"

#include "Core/Utilities/StringUtils.h"
#include "Render/RmlUi/RmlUiRuntime.h"
#include "UI/RmlBridge/RmlDocumentVisibility.h"
#include "UI/RmlBridge/RmlElementBox.h"
#include "UI/RmlBridge/RmlNativeTextSize.h"
#include "UI/RmlBridge/RmlTheme.h"

#include <RmlUi/Core/Context.h>
#include <RmlUi/Core/ElementDocument.h>
#include <RmlUi/Core/Input.h>

using namespace SEASON3B;
using namespace mu::ui::window;

namespace
{
// The row labels, top to bottom (CWindowMenu::MenuEntry order).
const wchar_t* const* const kMenuLabels[] = {
    &I18N::Game::SystemEsc, &I18N::Game::HelpF1, &I18N::Game::GuildG,
    &I18N::Game::MoveM,     &I18N::Game::MapTab, &I18N::Game::GensInfoB,
};
static_assert(std::size(kMenuLabels) == CWindowMenu::MENU_MAX_INDEX, "one label per menu row");

const char* const kMenuKeys[] = {"Esc", "F1", "G", "M", "Tab", "B"};
const char* const kMenuKinds[] = {"system", "help", "guild", "move", "map", "gens"};
constexpr int kHingedOrder[] = {CWindowMenu::MENU_GUILD,   CWindowMenu::MENU_MOVE, CWindowMenu::MENU_GENS,
                                CWindowMenu::MENU_MINIMAP, CWindowMenu::MENU_HELP, CWindowMenu::MENU_SYSTEM};

void SetPixelPosition(Rml::Element& element, Rml::PropertyId id, float value)
{
    const auto* current = element.GetLocalProperty(id);
    if (!current || current->Get<float>() != value)
        element.SetProperty(id, Rml::Property(value, Rml::Unit::PX));
}

void SyncHingedPosition(Rml::ElementDocument& document, Rml::Element& panel)
{
    auto* context = document.GetContext();
    if (!context)
        return;

    Rml::Element* anchor = nullptr;
    UI::Layout::HingedMenuBox corner{};
    bool hasLiveCorner = false;
    for (int i = 0; i < context->GetNumDocuments(); ++i)
    {
        auto* other = context->GetDocument(i);
        if (!other->IsVisible())
            continue;
        if (auto* button = other->GetElementById("btn_window_top"); button && button->IsVisible(true))
            anchor = button;
        // Prefer the live Modern corner-map root. A custom minimap may expose the alternate
        // marker. Neither a hidden map nor a zero-area marker should reserve screen space.
        for (const char* id : {"corner-map", "navigation_corner_map"})
        {
            auto* map = other->GetElementById(id);
            if (!map || !map->IsVisible(true))
                continue;
            const bool isLiveMap = std::string_view(id) == "corner-map";
            if (!isLiveMap && hasLiveCorner)
                continue;
            Rml::Vector2f pos, size;
            if (UI::RmlBridge::DrawnBox(*map, Rml::BoxArea::Border, pos, size))
            {
                corner = {pos.x, pos.y, size.x, size.y};
                hasLiveCorner = isLiveMap;
                break;
            }
        }
    }

    if (panel.GetBox().GetSize(Rml::BoxArea::Border).x <= 0.f)
        document.UpdateDocument();
    const auto bounds = panel.GetBox().GetSize(Rml::BoxArea::Border);
    const auto viewport = context->GetDimensions();
    const float dp = context->GetDensityIndependentPixelRatio();
    Rml::Vector2f at, size;
    if (!anchor || !UI::RmlBridge::DrawnBox(*anchor, Rml::BoxArea::Border, at, size))
    {
        // With no visible rail (e.g. a custom workspace), U may still open the existing menu.
        at = {static_cast<float>(viewport.x) / 2.f + bounds.x / 2.f - 9.f * dp, 0.f};
        size = {0.f, 31.f * dp};
    }
    const auto pos =
        UI::Layout::PlaceHingedMenu({at.x, at.y, size.x, size.y}, {0.f, 0.f, bounds.x, bounds.y},
                                    static_cast<float>(viewport.x), static_cast<float>(viewport.y), dp, corner);
    SetPixelPosition(panel, Rml::PropertyId::Left, pos.x);
    SetPixelPosition(panel, Rml::PropertyId::Top, pos.y);
    panel.SetClass("hinges-above", pos.above);
}
} // namespace

mu::ui::window::CWindowMenu::CWindowMenu()
{
    m_pNewUIMng = NULL;
}

mu::ui::window::CWindowMenu::~CWindowMenu()
{
    Release();
}

bool mu::ui::window::CWindowMenu::Create(CManager* pNewUIMng)
{
    if (NULL == pNewUIMng)
        return false;

    m_pNewUIMng = pNewUIMng;
    m_pNewUIMng->AddUIObj(mu::ui::window::INTERFACE_WINDOW_MENU, this);

    BuildRmlUi();

    Show(false);

    return true;
}

void mu::ui::window::CWindowMenu::Release()
{

    if (m_pNewUIMng)
    {
        m_pNewUIMng->RemoveUIObj(this);
        m_pNewUIMng = NULL;
    }

    m_RmlView.Release();
}

bool mu::ui::window::CWindowMenu::UpdateMouseEvent()
{
    // Row hover and clicks are RmlUi's. Modal: consumes every mouse event while visible so
    // nothing behind it can fire.
    return false;
}

bool mu::ui::window::CWindowMenu::UpdateKeyEvent()
{
    if (g_pNewUISystem->IsVisible(mu::ui::window::INTERFACE_WINDOW_MENU) == true)
    {
        if (mu::ui::window::IsPress(VK_ESCAPE) == true)
        {
            g_pNewUISystem->Hide(mu::ui::window::INTERFACE_WINDOW_MENU);
            PlayBuffer(SOUND_CLICK01);

            return false;
        }
    }

    return true;
}

bool mu::ui::window::CWindowMenu::Update()
{
    SyncRmlModel();

    if (m_PendingEntry >= 0)
    {
        const int entry = m_PendingEntry;
        m_PendingEntry = -1;
        if (IsVisible())
            RunMenuEntry(entry);
    }

    return true;
}

bool mu::ui::window::CWindowMenu::Render()
{
    // Nothing native left: frame, rows, hover and arrows are RmlUi. Kept because CObject
    // requires the override.
    return true;
}

void mu::ui::window::CWindowMenu::RunMenuEntry(int entry)
{
    switch (entry)
    {
    case MENU_SYSTEM:
        g_pNewUISystem->Hide(mu::ui::window::INTERFACE_WINDOW_MENU);
        mu::ui::window::ShowSystemMenuDialog();
        break;
    case MENU_HELP:
        if (g_pNewUISystem->IsVisible(mu::ui::window::INTERFACE_HELP))
            g_pHelp->AutoUpdateIndex();
        else
            g_pNewUISystem->Show(mu::ui::window::INTERFACE_HELP);
        break;
    case MENU_GUILD:
        g_pNewUISystem->Show(mu::ui::window::INTERFACE_GUILDINFO);
        g_pNewUISystem->Hide(mu::ui::window::INTERFACE_WINDOW_MENU);
        break;
    case MENU_MOVE:
        g_pNewUISystem->Toggle(mu::ui::window::INTERFACE_MOVEMAP);
        break;
    case MENU_MINIMAP:
        g_pNewUISystem->Hide(mu::ui::window::INTERFACE_WINDOW_MENU);
        if (g_pNewUIMiniMap->m_bSuccess == false)
            g_pNewUISystem->Hide(mu::ui::window::INTERFACE_MINI_MAP);
        else
            g_pNewUISystem->Toggle(mu::ui::window::INTERFACE_MINI_MAP);
        break;
    case MENU_GENS:
        if (g_pNewUIGensRanking->SetGensInfo())
        {
            g_pNewUISystem->Show(mu::ui::window::INTERFACE_GENSRANKING);
            g_pNewUISystem->Hide(mu::ui::window::INTERFACE_WINDOW_MENU);
        }
        break;
    default:
        break;
    }
}

void mu::ui::window::CWindowMenu::BindRmlModel(Rml::DataModelConstructor& c, WindowMenuRmlModel& model)
{
    c.Bind("text_px", &model.textPx);

    auto row = c.RegisterStruct<WindowMenuRowEntry>();
    row.RegisterMember("label", &WindowMenuRowEntry::label);
    row.RegisterMember("index", &WindowMenuRowEntry::index);
    row.RegisterMember("caption", &WindowMenuRowEntry::caption);
    row.RegisterMember("shortcut", &WindowMenuRowEntry::shortcut);
    row.RegisterMember("kind", &WindowMenuRowEntry::kind);
    row.RegisterMember("etched", &WindowMenuRowEntry::etched);
    c.RegisterArray<std::vector<WindowMenuRowEntry>>();
    c.Bind("rows", &model.rows);
    c.Bind("hinged_rows", &model.hingedRows);

    c.BindEventCallback("windowmenu_navigation_key",
                        [](Rml::DataModelHandle, Rml::Event& event, const Rml::VariantList&)
                        {
                            const int key = event.GetParameter<int>("key_identifier", 0);
                            if (key == Rml::Input::KI_RETURN || key == Rml::Input::KI_SPACE)
                            {
                                event.StopPropagation();
                                event.GetCurrentElement()->Click();
                            }
                        });

    c.BindEventCallback("windowmenu_select",
                        [this](Rml::DataModelHandle, Rml::Event&, const Rml::VariantList& arguments)
                        {
                            if (arguments.size() == 1)
                                m_PendingEntry = arguments[0].Get<int>(-1);
                        });

    model.rows.clear();
    for (int i = 0; i < MENU_MAX_INDEX; ++i)
    {
        const auto label = StringUtils::WideToNarrow(*kMenuLabels[i]);
        const Rml::String suffix = Rml::String(" (") + kMenuKeys[i] + ")";
        auto caption = label;
        Rml::String shortcut;
        // Locales may use a different suffix/spelling; never truncate those translations.
        if (caption.ends_with(suffix))
        {
            caption.resize(caption.size() - suffix.size());
            shortcut = kMenuKeys[i];
        }
        model.rows.push_back(
            {label, i, caption, shortcut, kMenuKinds[i], UI::Layout::CanEtchNavigationCaption(*kMenuLabels[i])});
    }
    model.hingedRows.clear();
    for (const int index : kHingedOrder)
        model.hingedRows.push_back(model.rows[index]);
}

void mu::ui::window::CWindowMenu::BuildRmlUi()
{
    m_RmlView.Ensure();
}

void mu::ui::window::CWindowMenu::SyncRmlModel()
{
    BuildRmlUi();
    if (!m_RmlView.Document())
        return;

    // The original drew the menu over the HUD and over every window below its layer depth.
    UI::RmlBridge::SyncDocumentVisibilityInFront(m_RmlView.Document(), IsVisible());
    if (!IsVisible())
        return;

    SyncTransform();
}

void mu::ui::window::CWindowMenu::SyncTransform()
{
    UI::RmlBridge::SyncNativeTextSize(m_RmlView.Binder());
    if (auto* document = m_RmlView.Document())
    {
        if (auto* panel = document->GetElementById("hinged_menu_panel"))
            SyncHingedPosition(*document, *panel);
    }
}

float mu::ui::window::CWindowMenu::GetLayerDepth()
{
    return 10.4f;
}

float mu::ui::window::CWindowMenu::GetKeyEventOrder()
{
    return 10.f;
}

void mu::ui::window::CWindowMenu::OpenningProcess()
{
    m_PendingEntry = -1;
}

void mu::ui::window::CWindowMenu::ClosingProcess() {}
