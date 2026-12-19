# Relikviejern, painted iron preview

Optional child of the existing Relikviejern HUD, using image-generated painted iron based on the approved concept, with no pixels from a third-party game. The checked-in relic_raster_source.png contains only original background art; all text, gauges, skill/potion icons and ten menu actions are native. Rebuild the registered texture on Windows:

    pwsh tools/modern_hud/pack_relic_plate.ps1 -Source src/bin/Data/Interface/RmlUi/themes/relic-iron-raster/relic_raster_source.png -Destination src/bin/Data/Interface/RmlUi/themes/relic-iron-raster/relic_raster_plate.OZT

The 960×170 texture is registered to the existing control locations and has a transparent skyline. Restore the stock HUD by choosing Modern or Classic. Development selector: $theme relic-iron-raster. No default changes.

The popup sheet, relic_raster_overlays.png, is original matching art. Register the alpha sprites without changing interaction:
    pwsh tools/modern_hud/pack_relic_overlay.ps1 -Source src/bin/Data/Interface/RmlUi/themes/relic-iron-raster/relic_raster_overlays.png -Destination src/bin/Data/Interface/RmlUi/themes/relic-iron-raster/relic_raster_picker.OZT -Left 0 -Top 100 -Width 1774 -Height 295 -OutputWidth 780 -OutputHeight 130
    pwsh tools/modern_hud/pack_relic_overlay.ps1 -Source src/bin/Data/Interface/RmlUi/themes/relic-iron-raster/relic_raster_overlays.png -Destination src/bin/Data/Interface/RmlUi/themes/relic-iron-raster/relic_raster_xp.OZT -Left 322 -Top 523 -Width 1131 -Height 295 -OutputWidth 384 -OutputHeight 100

The Relikviejern compass shell is original matching alpha art. It leaves the map's unrotated coordinate system, area texture, live markers and Tab map unchanged, and labels the location from the game's localized map name. It has no geographic N glyph because the maps do not establish true north. Repack the stored source:
    pwsh tools/modern_hud/pack_relic_compass.ps1 -Source src/bin/Data/Interface/RmlUi/themes/relic-iron-raster/relic_compass_source.png -Destination src/bin/Data/Interface/RmlUi/themes/relic-iron-raster/relic_compass_frame.OZT

Character, Inventory and Friends alone link the same original painted nine-slice frame. Their live titles, controls, sizes, drag/resizing and item anchors remain the native documents' source of truth. Repack the source:
    pwsh tools/modern_hud/pack_relic_panel.ps1 -Source src/bin/Data/Interface/RmlUi/themes/relic-iron-raster/relic_panel_source.png -Destination src/bin/Data/Interface/RmlUi/themes/relic-iron-raster/relic_panel_frame.OZT

World art and renderer settings are not bundled with this UI theme. The clean client ships no Lorencia grade (Data/Grading/World1.png). The optional development Blue Hour comparison uses its own explicitly installed fixture asset; it is not part of this preview and should not be copied into an ordinary test queue.

## Optional client capabilities

- `RouteTabToMap=1`: Route Tab to the world map when it is open, ahead of document focus.
- `HideCornerMapWhenCovered=1`: Hide the decorative corner map under an overlapping painted panel.
- `ShowShopAvailability=1`: Expose native Shop availability through the optional HUD dock.
