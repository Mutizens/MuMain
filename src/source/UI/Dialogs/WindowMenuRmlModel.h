#pragma once

#include <RmlUi/Core/Types.h>

#include <vector>

namespace mu::ui::window
{
struct WindowMenuRowEntry
{
    Rml::String label;
    int index = 0; // CWindowMenu::MenuEntry
    Rml::String caption;
    Rml::String shortcut;
    Rml::String kind;
    bool etched = false;
};

struct WindowMenuRmlModel
{
    float textPx = 0.f; // native text size in physical px (RmlNativeTextSize.h)

    std::vector<WindowMenuRowEntry> rows;
    std::vector<WindowMenuRowEntry> hingedRows;
};
} // namespace mu::ui::window
