# A lifetime part records hundreds of calls, each up to 2000 frames: on the slowest CI runner (macOS) a part of 32 takes
# up to about 80 s, and the costliest calls do not split evenly across parts. Long enough for those, still short enough
# to stop a hang long before the job does.
set(MU_EFFECT_RECORDING_TIMEOUT_SECONDS 300)

mu_add_test(
    NAME test_particle_draw_order
    SOURCES
        test_particle_draw_order.cpp
        ${CMAKE_SOURCE_DIR}/src/source/Render/Effects/ParticleDrawOrder.cpp
)

# The shipped effect catalogue and the registry built from it, for test_effect_creation and test_effect_types.
mu_add_test_objects(NAME mu_test_effect_data SOURCES EffectTestData.cpp LINK_LIBS mu_test_main MuClient)
target_compile_definitions(mu_test_effect_data PRIVATE MU_TEST_DATA_DIR="${CMAKE_SOURCE_DIR}/src/bin/Data")

# The recorders (EffectRecorder, DrawRecorder, the pinned world, the cast data, the stand-in network library and the
# baseline files), compiled once for the recorder tests. The stand-in library's senders are listed from the generated
# packet bindings at build time, so a sender the bindings add is stood in with its own signature.
set(MU_SILENT_EXPORTS "${CMAKE_CURRENT_BINARY_DIR}/generated/SilentExports.g.inc")
set(MU_PACKET_BINDINGS
    ${CMAKE_SOURCE_DIR}/src/source/Dotnet/PacketBindings_ChatServer.h
    ${CMAKE_SOURCE_DIR}/src/source/Dotnet/PacketBindings_ConnectServer.h
    ${CMAKE_SOURCE_DIR}/src/source/Dotnet/PacketBindings_ClientToServer.h
)
add_custom_command(
    OUTPUT "${MU_SILENT_EXPORTS}"
    COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/gen_silent_exports.py" "${MU_SILENT_EXPORTS}"
            ${MU_PACKET_BINDINGS}
    DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/gen_silent_exports.py" ${MU_PACKET_BINDINGS}
    COMMENT "Listing the packet senders for the recorders' stand-in network library"
    VERBATIM
)
mu_add_test_objects(
    NAME mu_test_effect_recorder
    SOURCES
        CastData.cpp
        DrawRecorder.cpp
        EffectRecorder.cpp
        FakeNetwork.cpp
        LifetimeBaseline.cpp
        PinnedWorld.cpp
        "${MU_SILENT_EXPORTS}"
    LINK_LIBS
        mu_test_main
        MuClient
        mu_test_effect_data
)
target_include_directories(mu_test_effect_recorder PRIVATE "${CMAKE_CURRENT_BINARY_DIR}/generated")

# Creates effects through CreateEffect and records what changes: the effect
# recorder of the effect catalogue (D40). A binary of its own, because the
# recorder takes over the effect pools, the registry and the hero; the effect
# code needs the client globals of Winmain.cpp.
mu_add_test(
    NAME test_effect_creation
    SOURCES
        test_effect_creation.cpp
        ${CMAKE_SOURCE_DIR}/src/source/App/Platform/Windows/Winmain.cpp
    LINK_LIBS
        MuClient
        mu_test_effect_data
        mu_test_effect_recorder
)
target_compile_definitions(test_effect_creation PRIVATE
    MU_EFFECT_CREATION_BASELINE="${CMAKE_CURRENT_SOURCE_DIR}/baseline/EffectCreation.txt"
)

# Creates every particle type through CreateParticle and moves it through its
# lifetime with MoveParticles, recording each frame in the effect recorder's
# pinned world. A binary of its own, as test_effect_creation.
mu_add_test(
    NAME test_particle_lifetime
    TIMEOUT ${MU_EFFECT_RECORDING_TIMEOUT_SECONDS}
    SOURCES
        test_particle_lifetime.cpp
        ${CMAKE_SOURCE_DIR}/src/source/App/Platform/Windows/Winmain.cpp
    LINK_LIBS
        MuClient
        mu_test_effect_data
        mu_test_effect_recorder
)
target_compile_definitions(test_particle_lifetime PRIVATE
    MU_PARTICLE_LIFETIME_BASELINE="${CMAKE_CURRENT_SOURCE_DIR}/baseline/ParticleLifetime.txt"
    MU_PARTICLE_DRAWS_BASELINE="${CMAKE_CURRENT_SOURCE_DIR}/baseline/ParticleDraws.txt"
)

# Phoenix Shot's move handlers (Render/Effects/Behaviors/PhoenixShotMoves.cpp) played over a cast: the blades let
# go, their flight at either frame rate, the strike.
mu_add_test(
    NAME test_phoenix_shot
    SOURCES
        test_phoenix_shot.cpp
        ${CMAKE_SOURCE_DIR}/src/source/App/Platform/Windows/Winmain.cpp
    LINK_LIBS
        MuClient
        mu_test_effect_data
)

# Chain Drive's and Killing Blow's move handlers (Render/Effects/Behaviors/MoveHandlers.cpp) with a target in view
# and without one: the blows, the sounds and the sparks.
mu_add_test(
    NAME test_rage_skill_targets
    SOURCES
        test_rage_skill_targets.cpp
        ${CMAKE_SOURCE_DIR}/src/source/App/Platform/Windows/Winmain.cpp
    LINK_LIBS
        MuClient
        mu_test_effect_data
)

# Creates every effect type through CreateEffect and moves it through its lifetime with MoveEffects, recording each
# frame in the effect recorder's pinned world. A binary of its own, as test_effect_creation.
mu_add_test(
    NAME test_effect_lifetime
    TIMEOUT ${MU_EFFECT_RECORDING_TIMEOUT_SECONDS}
    SOURCES
        FrameRateComparison.cpp
        test_effect_lifetime.cpp
        ${CMAKE_SOURCE_DIR}/src/source/App/Platform/Windows/Winmain.cpp
    LINK_LIBS
        MuClient
        mu_test_effect_data
        mu_test_effect_recorder
)
target_compile_definitions(test_effect_lifetime PRIVATE
    MU_EFFECT_LIFETIME_BASELINE="${CMAKE_CURRENT_SOURCE_DIR}/baseline/EffectLifetime.txt"
    MU_EFFECT_DRAWS_BASELINE="${CMAKE_CURRENT_SOURCE_DIR}/baseline/EffectDraws.txt"
    MU_EFFECT_FRAME_RATE_LIST="${CMAKE_CURRENT_SOURCE_DIR}/baseline/EffectFrameRate.txt"
)

# Skill casts recorded whole (docs/effect-system.md, cast recordings): the server's packet for another player's
# skill or the hero's own press and its requests, the caster's action and everything the cast draws, frame by frame,
# in the recorders' pinned world with the shipped player, body and weapon models. A binary of its own, as
# test_effect_lifetime.
mu_add_test(
    NAME test_skill_casts
    TIMEOUT ${MU_EFFECT_RECORDING_TIMEOUT_SECONDS}
    SOURCES
        test_skill_casts.cpp
        ${CMAKE_SOURCE_DIR}/src/source/App/Platform/Windows/Winmain.cpp
    LINK_LIBS
        MuClient
        mu_test_effect_data
        mu_test_effect_recorder
)
target_compile_definitions(test_skill_casts PRIVATE
    MU_TEST_DATA_DIR="${CMAKE_SOURCE_DIR}/src/bin/Data"
    MU_SKILL_CAST_DRAWS_BASELINE="${CMAKE_CURRENT_SOURCE_DIR}/baseline/SkillCastDraws.txt"
    MU_SKILL_CAST_STATE_BASELINE="${CMAKE_CURRENT_SOURCE_DIR}/baseline/SkillCasts.txt"
)

# Monster attacks and skills recorded whole, as the skill casts (docs/effect-system.md, cast recordings): the server's
# packet for a monster's attack or skill on the hero, the monster's action and everything it draws, frame by frame, with
# the shipped monster models and data. A binary of its own: the monster data loads with it.
mu_add_test(
    NAME test_monster_casts
    TIMEOUT ${MU_EFFECT_RECORDING_TIMEOUT_SECONDS}
    SOURCES
        test_monster_casts.cpp
        ${CMAKE_SOURCE_DIR}/src/source/App/Platform/Windows/Winmain.cpp
    LINK_LIBS
        MuClient
        mu_test_effect_data
        mu_test_effect_recorder
)
target_compile_definitions(test_monster_casts PRIVATE
    MU_TEST_DATA_DIR="${CMAKE_SOURCE_DIR}/src/bin/Data"
    MU_MONSTER_CAST_DRAWS_BASELINE="${CMAKE_CURRENT_SOURCE_DIR}/baseline/MonsterCastDraws.txt"
    MU_MONSTER_CAST_STATE_BASELINE="${CMAKE_CURRENT_SOURCE_DIR}/baseline/MonsterCasts.txt"
)

# Effect systems (docs/effect-system.md): reading their files (units, values, parameters, extends, overrides) and
# playing them (spawning, lifetimes, curves, facing, owners, events, renderers), and the cues that start them.
mu_add_test(
    NAME test_effect_systems
    SOURCES
        systems/test_system_json.cpp
        systems/test_system_world.cpp
        systems/test_cues.cpp
    LINK_LIBS
        MuClient
)
target_compile_definitions(test_effect_systems PRIVATE MU_TEST_DATA_DIR="${CMAKE_SOURCE_DIR}/src/bin/Data")

# The game's effect systems (Render/Effects/Systems/GameSystems.cpp) read again: what a reload keeps and replaces.
mu_add_test(
    NAME test_game_systems
    SOURCES
        systems/test_game_systems_reload.cpp
        ${CMAKE_SOURCE_DIR}/src/source/App/Platform/Windows/Winmain.cpp
    LINK_LIBS
        MuClient
        mu_test_effect_data
)
