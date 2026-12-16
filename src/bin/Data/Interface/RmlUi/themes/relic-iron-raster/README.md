# Relikviejern, painted iron preview

Optional child of the existing Relikviejern HUD, using image-generated painted iron based on the approved concept, with no pixels from a third-party game. The checked-in relic_raster_source.png contains only original background art; all text, gauges, skill/potion icons and ten menu actions are native. Rebuild the registered texture on Windows:

    pwsh tools/modern_hud/pack_relic_plate.ps1 -Source src/bin/Data/Interface/RmlUi/themes/relic-iron-raster/relic_raster_source.png -Destination src/bin/Data/Interface/RmlUi/themes/relic-iron-raster/relic_raster_plate.OZT

The 960×170 texture is registered to the existing control locations and has a transparent skyline. Restore the earlier HUD by choosing Relikviejern instead. Development selector: $theme relic-iron-raster. No default changes.
