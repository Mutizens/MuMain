# Smedejern Navigation

Optional Modern-derived theme; select **Smedejern Navigation** or use `$theme smedejern-navigation`. The top rail and folded panel use the original Smedejern decorative art with no baked-in names or icons. The glyphs are original. The shared workspace still owns the live rail position; the separate, existing window menu reads the rendered Menu button position so it can fold under the rail without duplicating any menu actions.

A corner minimap may expose the RmlUi element ID `navigation_corner_map` for collision avoidance. The fold reads that element's drawn bounds but does not manage or cover it.

Cinzel SemiBold is an instance at weight 600 of the [Cinzel Project Authors’ official variable font](https://github.com/google/fonts/tree/main/ofl/cinzel), source Git blob `d218a0b9c8879fd5a708872cc0ef357e507b35ca`. The font was instantiated with fontTools (without editing glyphs); the original SIL Open Font License is included in `OFL-Cinzel.txt`. Cinzel is confined to the Latin menu captions. Existing locale fonts handle the other captions, and shortcut chips and tooltips keep the normal UI font. No Diablo font data or game assets are bundled.
