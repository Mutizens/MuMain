#pragma once

#include <algorithm>
#include <string_view>

namespace UI::Layout
{
// Cinzel is only a display face, never a substitute for the locale's script font.
inline bool CanEtchNavigationCaption(std::wstring_view caption)
{
    return !caption.empty() &&
           std::all_of(
               caption.begin(), caption.end(),
               [](wchar_t ch)
               {
                   // The Cinzel instance covers Basic Latin, all of Latin-1 letters, and most Extended-A.
                   // List the missing cmap entries rather than ever showing a missing-glyph square.
                   constexpr std::wstring_view missing =
                       L"\u0108\u0109\u0114\u0115\u011c\u011d\u0124\u0125\u0128\u0129"
                       L"\u012c\u012d\u0134\u0135\u0138\u0149\u014e\u014f\u015c\u015d\u0168\u0169\u016c\u016d\u017f";
                   return (ch >= 0x20 && ch <= 0x7e) ||
                          (ch >= 0xc0 && ch <= 0x17f && missing.find(ch) == std::wstring_view::npos);
               });
}

struct HingedMenuBox
{
    float x, y, width, height;
};

struct HingedMenuPlacement
{
    float x, y;
    bool above;
};

// Coordinates are screen pixels after the workspace's transforms. Align the right hinge with
// the Menu button; if a corner map owns that space, try next to it before moving vertically.
inline HingedMenuPlacement PlaceHingedMenu(HingedMenuBox anchor, HingedMenuBox popup, float screenWidth,
                                           float screenHeight, float dp, HingedMenuBox corner)
{
    const float inset = 4.f * dp;
    const float maxX = std::max(inset, screenWidth - popup.width - inset);
    const float maxY = std::max(inset, screenHeight - popup.height - inset);
    const float anchorBottom = anchor.y + anchor.height;
    const float below = anchorBottom - 2.f * dp; // the transparent top hinge laps onto the rail
    const float above = anchor.y - popup.height + 2.f * dp;
    float x = std::clamp(anchor.x + anchor.width + 9.f * dp - popup.width, inset, maxX);
    const bool flip = below > maxY && above >= inset;
    float y = std::clamp(flip ? above : below, inset, maxY);

    if (corner.width > 0.f && corner.height > 0.f && x < corner.x + corner.width && x + popup.width > corner.x &&
        y < corner.y + corner.height && y + popup.height > corner.y)
    {
        const float leftOfMap = corner.x - popup.width - inset;
        if (leftOfMap >= inset)
            x = std::min(x, leftOfMap);
        else if (corner.y + corner.height + inset <= maxY)
            y = corner.y + corner.height + inset;
    }
    return {x, y, flip};
}
} // namespace UI::Layout
