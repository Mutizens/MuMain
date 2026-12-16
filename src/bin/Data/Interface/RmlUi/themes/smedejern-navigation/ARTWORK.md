# Smedejern Navigation

Optional Modern-derived theme; select **Smedejern Navigation** or use `$theme smedejern-navigation`. The top rail and folded panel use the original Smedejern decorative art with no baked-in names or icons. The glyphs are original. The shared workspace still owns the live rail position; the separate, existing window menu reads the rendered Menu button position so it can fold under the rail without duplicating any menu actions.

The fold uses the live Modern `corner-map` element's drawn bounds for collision avoidance. A custom minimap may use the RmlUi ID `navigation_corner_map` instead. Neither is used when hidden, and the fold does not manage either minimap.

[Metamorphous Regular](https://github.com/google/fonts/tree/main/ofl/metamorphous) ships unmodified (official Git blob `2962aeaa29c602e92ce38de537316ba4b0648f08`). Its SIL Open Font License is included in `OFL-Metamorphous.txt`. This display face covers every Latin codepoint already allowed by the client's caption routing, including Danish Æ/Ø/Å. Existing locale fonts handle the other captions, and shortcut chips and tooltips keep the normal UI font. No Diablo font data or game assets are bundled.
