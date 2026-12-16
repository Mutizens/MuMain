# Smedejern Navigation

Optional Modern-derived theme; select **Smedejern Navigation** or use `$theme smedejern-navigation`. The top rail and folded panel use the original Smedejern decorative art with no baked-in names or icons. The glyphs are original. The shared workspace still owns the live rail position; the separate, existing window menu reads the rendered Menu button position so it can fold under the rail without duplicating any menu actions.

The fold uses the live Modern `corner-map` element's drawn bounds for collision avoidance. A custom minimap may use the RmlUi ID `navigation_corner_map` instead. Neither is used when hidden, and the fold does not manage either minimap.

[Almendra Bold](https://github.com/google/fonts/tree/main/ofl/almendra) ships unmodified (official Git blob `56552add5a2a398044295b14c472b283cb79b195`; `OFL-Almendra.txt`). The opt-in theme uses it for menu captions and shared panel/HUD headings via `font-title`; the normal body, shortcut chips, chat, counters and tiny XP digits retain their existing typography. The face covers Danish Æ/Ø/Å. Locale-gated tokens fall through to the inherited title or body for unsupported locales (including Cyrillic and extended-Latin locales), and respect the player's existing font override rules. No Diablo font data or game assets are bundled.
