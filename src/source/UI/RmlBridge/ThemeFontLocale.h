#pragma once

#include <string_view>

namespace UI::RmlBridge
{
// Locale lists in theme.ini/tokens.ini are lower-case primary IETF language subtags. A regional or
// script-specific variant of a supported language still uses the heading face. No wildcard.
constexpr bool ThemeFontSupportsLocale(std::string_view languages, std::string_view locale)
{
    locale = locale.substr(0, locale.find_first_of("-_"));
    constexpr std::string_view separators = " ,;\t";
    while (!languages.empty())
    {
        const auto first = languages.find_first_not_of(separators);
        if (first == std::string_view::npos)
            break;
        languages.remove_prefix(first);
        const auto end = languages.find_first_of(separators);
        if (languages.substr(0, end) == locale)
            return true;
        if (end == std::string_view::npos)
            break;
        languages.remove_prefix(end);
    }
    return false;
}
} // namespace UI::RmlBridge
