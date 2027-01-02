# Effect system

How the client's visual effects become data: what an effect is, how one is written, how the game starts one, and
how the C++ that does this today moves over without anything getting lost. The decision behind it is
[ADR 0004](adr/0004-effects-are-data-systems.md); the names and creation values that are data already are in
[effect data](effect-data.md).

**Status:** the format and the runtime below are the target. What exists today is the effect catalogue
([effect data](effect-data.md)), the effect registry, the draw descriptions of `Render/Effects/EffectDraw.h` and the
[ledger](#the-ledger) that tracks every place still in C++. Sections say which parts are not built yet.

---

## Why

Every effect of the client is code today. A skill's look is spread over the switch statements of
`ZzzCharacter.cpp` (`AttackStage`, `AttackEffect`, `MoveCharacter`), `WSclient.cpp` (`ReceiveMagic`) and the map
files, which call `CreateEffect`, `CreateParticle`, `CreateJoint` and `CreateSprite`; each of those runs a `case`
of its own switches in `ZzzEffect.cpp`, `ZzzEffectParticle.cpp` and `ZzzEffectJoint.cpp` to create, move and draw
the thing. A new effect means new cases in several files, numbers that mean frames or bones only to whoever wrote
them, and a rebuild to see a change.

The aim is the shape engines settled on (Unreal's Niagara and Gameplay Cues, Unity's VFX Graph, PopcornFX):

- an effect is an **asset** made of reusable **modules**, readable without the code;
- the game says **when** an effect plays (a cue), the asset says **what** it looks like;
- C++ stays only for what is truly one of a kind, under a name the data uses.

---

## The model

```text
Cue ──starts──▶ System ──has──▶ Emitter ──stages──▶ modules (spawn, initialize, update, events)
                  │                 └──draws with──▶ renderers (mesh, billboard, ribbon, decal, light, sound)
                  └── parameters (caster, target, light, scale, ...)
```

| Term | What it is | Today's code it replaces |
|---|---|---|
| **System** | One effect as the player sees it: Death Stab's cast, a burning torch, a hit spark. An asset file. | A run of `Create*` calls in a skill or map function |
| **Emitter** | A part of a system that spawns and simulates its own elements (spears, glow, smoke) | One effect, particle or joint type |
| **Module** | One step of an emitter's stage: "spawn 2 every frame from frame 6 to 12", "start at the weapon", "fade out over life" | A few lines of a `case` in `Create*` or `Move*` |
| **Renderer** | How an emitter's elements are drawn: a model, a camera-facing quad, a trail, a decal, a light | The `case` in `RenderEffects`/`RenderParticles`/`RenderJoints`, and the kind itself |
| **Parameter** | A named, typed input of a system, with a default: the caster, the target, the light, the skill level | `SubType`, `Owner`, `Light`, `Scale` arguments and the globals read inside cases |
| **Cue** | A game event bound to systems: a skill's cast, travel and hit; a monster's attack | The skill and monster switches that call `Create*` |
| **Hook** | A named C++ function data calls where data can't say it: changing game state, a one-off behaviour | Code that must stay code |

The four kinds of today (effect, particle, joint, sprite) are not kinds any more: they are renderers (mesh,
billboard, ribbon, single quad), and every emitter can use any of them.

---

## Writing a system

A system is one JSON file under `src/bin/Data/Effects/Systems/<domain>/`, named after the system:
`Systems/skills/skill.deathStab.cast.json`. Domains: `common`, `skills`, `monsters`, `maps`, `items`, `ui`.
Templates other systems start from live in `Systems/templates/`.

```json
{
  "formatVersion": 1,
  "name": "skill.deathStab.cast",
  "parameters": {
    "caster": {"type": "object"},
    "weapon": {"type": "attachPoint", "default": "weapon.right"},
    "light": {"type": "color", "default": [1.0, 1.0, 1.0]}
  },
  "duration": {"frames": 12},
  "emitters": [
    {
      "name": "spears",
      "capacity": 32,
      "spawn": [
        {"module": "burst", "count": 2, "every": {"frames": 1}, "from": {"frames": 6}, "to": {"frames": 12}}
      ],
      "initialize": [
        {"module": "atAttachPoint", "object": {"parameter": "caster"}, "point": {"parameter": "weapon"}},
        {"module": "alongFacing", "distance": {"curve": [[0, 80], [1, 140]], "over": "systemAge"}},
        {"module": "lifetime", "value": {"frames": 10}}
      ],
      "update": [
        {"module": "scaleOverLife", "value": {"curve": [[0, 1.0], [1, 0.2]]}}
      ],
      "renderers": [
        {"renderer": "mesh", "model": "Skill/spear01", "light": {"parameter": "light"}, "blend": "additive"}
      ]
    }
  ],
  "events": [
    {"on": "systemStart", "do": [{"module": "playSound", "sound": "SOUND_SKILL_SWORD2"}]}
  ]
}
```

### Rules every file follows

- **Names, not numbers.** Systems, emitters and cues have dotted names (`skill.deathStab.cast`). Models are
  paths below `Data/` without the extension, since the loader opens the `.glb` or the `.bmd` (`Skill/spear01`);
  textures are paths with the extension, as the look files write them (`Effect/flare01.jpg`); sounds are the ids of the sound catalogue
  (`Data/Audio/SoundFiles.json`, where a new sound is a new row); bones are
  bone names or attach points (`weapon.right`, `head`; see [GLB models](glb-models.md)). The legacy `MODEL_*` and
  `BITMAP_*` numbers appear in one place only: the alias of each catalogue row, for code not yet moved.
- **No number without a unit.** A duration is `{"frames": 8}` (reference frames of 25 FPS,
  [ADR 0001](adr/0001-preserve-25-fps-reference-timing.md)) or `{"seconds": 0.32}`; a rate is `{"perFrame": 2}` or
  `{"perSecond": 50}`. Angles are degrees, distances world units (a terrain tile is 100), colours linear RGB(A)
  from 0 (values above 1 glow). Each module's parameters say their unit in its schema.
- **Variants by name.** Where the code switched on `SubType`, a system has parameters, or a file that `extends`
  another and states only what differs:

  ```json
  {"formatVersion": 1, "name": "skill.deathStab.cast.strengthened", "extends": "skill.deathStab.cast",
   "parameters": {"light": {"type": "color", "default": [0.6, 0.8, 1.0]}}}
  ```

- **Unknown keys are mistakes.** The game warns about a key it doesn't know; the CI check fails on it.

### Values

Wherever a module takes a number, colour or vector, it takes a **value**:

| Form | Meaning |
|---|---|
| `0.5`, `[1, 0.8, 0.2]` | a constant |
| `{"range": [0.8, 1.2]}` | rolled once per element, uniformly |
| `{"curve": [[0, 1], [0.5, 1.4], [1, 0]], "over": "life"}` | keyed over the element's normalised life (`life`, the default), its age in reference frames (`age`) or the system's (`systemAge`); `"interpolation"`: `linear` (default), `step`, `smooth` |
| `{"shape": "sine", "from": 0.2, "to": 1, "period": {"seconds": 2}}` | a named shape: `sine`, `triangle`, `ramp`, `exponential` |
| `{"parameter": "light"}` | a parameter of the system |

Values are the shared value types of `Data/GameData/Common/DataValues.h`, the ones item looks use.

### Stages

An emitter runs its modules in stage order, each stage's modules in the order written:

| Stage | When | Typical modules |
|---|---|---|
| `spawn` | each frame of the system | `burst`, `rate`, `onEvent` |
| `initialize` | once per new element | `lifetime`, `atAttachPoint`, `atTarget`, `alongFacing`, `velocity`, `radialVelocity`, `rotation`, `color`, `scale`, `frame` |
| `update` | each frame of each element | `gravity`, `drag`, `followOwner`, `scaleOverLife`, `colorOverLife`, `frameOverLife`, `orbit`, `groundCollision`, `spin`, `spawnType` |
| `events` | when the system starts or ends (`systemStart`, `systemEnd`), or an emitter's element is born, dies, hits the ground or loses its owner (`born`, `died`, `hitGround`, `ownerGone`); each event lists modules under `do` | `spawnSystem`, `playSound`, `hook` |

The full list, with every parameter, its unit and default, is generated from the modules themselves into
`docs/effect-modules.md` (not built yet).

### Randomness

Modules roll through the system's random stream, never `Random::Rand()` directly. While the old code moves over,
that stream is the game's shared one, so moved effects roll the same numbers in the same order as before. Later
each system gets a stream seeded per instance: previews that can be scrubbed, the same result native and on the
web, and tests that don't need a pinned world.

---

## Cues: when a system plays

`src/bin/Data/Effects/Cues.json` binds game events to systems (`Data/GameData/EffectData/Cues/CueJson.h` reads it;
`Render/Effects/Systems/CuePlayer.h` plays it):

```json
{
  "formatVersion": 1,
  "cues": [
    {
      "id": "skill.deathStab",
      "trigger": {"skill": 43},
      "phases": {
        "cast": [
          {"system": "skill.deathStab.cast", "at": "caster", "parameters": {"victim": "target"}},
          {"hook": "markDeathStabHurt", "at": "target"}
        ],
        "hit": [{"system": "common.hit.spark", "at": "target"}]
      }
    },
    {
      "id": "monster.queenRainier.attack",
      "trigger": {"monster": 70, "action": "attack1"},
      "phases": {"hit": [{"system": "monsters.queenRainier.blizzard", "at": "target"}]}
    }
  ]
}
```

- **Triggers** are what the server sends: a skill number (as in `Data/Skills/Skills.json`), or a monster number (as
  in `Data/Monsters`) with one of its animations (`attack1`, as `MonsterAnimations.h` names them). The cue's `id` is
  its readable name. Two cues can't share an id or a trigger.
- **Phases:** `cast` (the caster's animation starts), `travel` (a projectile flies), `hit` (the hit lands), `loop`
  (while a state lasts, e.g. a buff), `end`. Each is a list of steps.
- **Steps** start a system or call a hook, `at` a role: `caster` (default) or `target`. A system starts at the role's
  position, facing and object. `parameters` gives the system's object parameters the objects of roles; the load check
  confirms the system exists and declares each one as an object. A step whose role has no one (a skill aimed at a
  place has no target) plays nothing.
- **Game state stays code.** Some of today's skill code changes the game while it spawns (a target's hurt time, a
  stored sword position). Those parts become hooks the cue names (`AddHook` in `GameSystems.h`). Data never changes
  game state on its own.
- **Where the game plays them:** `cast` when the server reports a skill (`ReceiveMagic`, `ReceiveMagicContinue`).
  `PlayMonsterCue` and the other phases are there for the moves that need them; each wires its own place as it moves
  (`HasSkillCue` tells the code a skill's looks are data).
- The file is optional: without it there are no cues. A file of the same path in Override replaces it.

The skill and monster data stay about rules (damage, mana, range); how a skill looks is the cue's. A server that
sends its own skill data doesn't change how skills look.

---

## Running

- **Load:** systems compile once into flat programs: modules resolved to functions, values to fixed-size records,
  names to indices. Nothing reads JSON or compares strings while the game runs.
- **Simulate:** in the update, never in the draw ([ADR 0003](adr/0003-draw-does-not-change-game-state.md)). Each
  emitter keeps its elements as arrays of fields (positions, lives, scales, ...) in a per-frame arena; each module
  runs over all of an emitter's elements at once, so the cost per element is a loop step, not a call.
- **Draw:** renderers turn elements into the draw descriptions that exist today, `SpriteDraw`, `QuadsDraw`,
  `DecalDraw` and friends for the `EffectDrawer`, mesh draws for the `ModelDrawer`, so drawing keeps one path.
- **Budgets and quality:** each system can cap its instances and elements and cull by distance; Classic,
  Enhanced and the browser build can scale spawn counts per system (all 1 by default).
- **Lights:** the `light` renderer adds point lights to the scene's light grid.
- **Reload:** `$effects reload` reads the system files and `Cues.json` again in any build, and MuEditor does it by
  itself when one of them changes on disk (it looks twice a second). The playing systems stop and the new files play
  from then on; a file that is wrong leaves the loaded systems as they were, with the problems in the log. The effect
  type catalogue is not read again. Previewing a system in the editor's effect browser, with a timeline to scrub, is
  not built yet.

---

## Moving the C++ over

### The ledger

`tests/effects/ledger/EffectLedger.tsv` lists every place in the C++ that decides what an effect does or when one
appears:

| Area | Places |
|---|---|
| `type` | each type `case` of the create, move and draw switches of every kind, each type the effect registry handles by name, each type whose creation values are catalogue data |
| `spawn` | each call that creates an effect, particle, joint, sprite, pointer or blur outside the effect files: skills, monsters, maps, items, the network |
| `child` | each such call inside the effect files: what a type spawns while it lives |
| `sound` | each sound played in a function that spawns |

Each row has a status: `native` (still C++), `handler:<name>`, `data:<file>`, `system:<name>`, `cue:<id>`,
`hook:<name>` or `removed:<reason>`. Rows are never deleted. For each group of identical places the number of calls
in the code must equal the number of `native` rows, so a place can't leave the code without its row saying what
replaced it. The static test `effect_ledger_accounts_for_every_place` checks it.

```sh
python tools/effects/effect_ledger.py update    # after changing effect code
python tools/effects/effect_ledger.py summary   # how much is still native
```

After `update`, a row whose place left the code is `missing`; give it the system, cue or hook that replaces it, or
`removed:` and the reason.

### Playing a system in a type's place

A type moves by naming its system in the effect catalogue, the one file where the `MODEL_*` names stay
(`Data/Effects/EffectTypes.json`). `CreateEffect` then starts the system instead of filling a pool slot:

```json
{"name": "gate", "code": "MODEL_GATE", "system": "map.gate.piece1",
 "systemVariants": [{"subTypes": [1], "system": "map.gate.piece1.fast"},
                    {"subTypes": [2], "system": "map.gate.piece1.small"}]}
```

A SubType a variant lists plays the variant's system; the others play `system`, or the C++ when the entry has none.
A type plays its system or its creation values (`create`), not both. The system starts at the call's position,
facing the call's `Angle[2]`, owned by its owner, and its parameters of these names get the call's values:

| Parameter | Type | From the call |
|---|---|---|
| `owner` | `object` | `Owner` |
| `light` | `color` | `Light` |
| `angle` | `vector` | `Angle`, in degrees |
| `scale` | `number` | `Scale` as passed: 0 when the call left it out (the C++ then took 0.9) |
| `subType` | `number` | `SubType` |

A system declares the ones it reads. The game stops loading when the catalogue names a system no file has.

### Proving a move

Moving a type or a cue must not change what the player sees
([ADR 0002](adr/0002-preserve-upstream-behavior-and-ancestry.md)). Two recordings prove it:

- **Lifetime recordings** (`tests/effects`): every field of every pool slot, frame by frame over a type's whole
  life, at two frame rates. They prove refactors that keep the old storage.
- **Draw recordings:** every draw description the effect and model drawers receive, frame by frame, over a type's or
  a cue's whole life. What the player sees, independent of where the effect lives, so they prove a move into
  systems.
- **Cast recordings** (`tests/effects/test_skill_casts.cpp`): every skill a class casts (`Skills.json`; passive
  master tree nodes are never cast), cast with that class's weapon (for a weapon's skill, one that has it) at the
  monster, or on the caster itself for a buff or a friendly skill. A third player casts it through the server's
  packets (0x19 and 0x1E); the hero casts it as its skill key does (`ExecuteSkill`), its requests going to a stand-in
  network library (`FakeNetwork`) whose server echoes them the frame after, so the hero's own path (its checks, its
  walk, what it sends) is recorded too. At frame factor 1 each cast is recorded again at a second attack and magic
  speed (150), which the actions play faster at. Each frame records the draws (the
  caster's meshes with them), what changed on the caster and its target, and the sounds. Once the caster stands
  again, the server's 0x07 ends the buffs the cast gave, as it does when their time is up, so the looks that last
  as long as a buff end too. The cast is over when the caster stands again (in its stance before the packet, or one
  the game stands it in: `StandsOnFoot`) and nothing lives beyond the most its standing looks keep alive (counted
  over 100 frames of standing before the packet, in a pass of its own: a dragon's smoke or a boss's fire comes and
  goes). A caster left in an action its model has no keys for never stands again (the game doesn't advance it), so
  the recording says it is frozen and ends. A cast that is not over after a minute of game time is recorded as
  truncated, with what kept it alive. They prove a skill's look moving into systems and cues whole, including the parts the
  per-type recordings don't reach: the action, the spawn order and the bones that place what spawns. The caster is
  the shipped player model and class bodies (`CastData`), standing in the stance its weapon gives; the world is the
  recorders' pinned one with the shipped start-up tables (items, buffs, skills, sounds and their
  events, so a swing sounds as it does in game), the main scene's windows the skill code reads, and the monster
  marked a monster as the game marks it. The baselines are written in one run and checked in parts, so a cast
  records the same whatever was cast before it: each starts from the bone palette as the program starts it
  (`ResetBoneTransform`) and the player's action speeds as opened.
- **Monster cast recordings** (`tests/effects/test_monster_casts.cpp`): every monster and trap in the monster data,
  made as the server's 0x13 makes it (`CreateMonster`, its model the one its entry names on its first map), attacks
  a Dark Knight hero: its normal attack (0x18), each of its monster skills (0x69), and each of its skills as magic
  and as area magic (0x19 and 0x1E). Recorded as the cast recordings are, at frame factor 1 and 0.5, with the
  monster as the caster and the hero as the target; the server map is the monster's map while it plays, so the
  map's own monster code runs.

The recorders play the shipped systems as the game does (`EffectTestData::LoadShippedSystems`): a type that plays a
system is recorded through the system's draws for as long as the system plays.

A recorded frame runs as the game's does: the updates, then the draws begin a new frame (`BeginFrameDraws`, as the
scene calls it), so the bones the draws borrow come back, a sprite that lives on draws again and the draws' random
values change. Every recording starts the same: world time, the effect clock, the monsters' model-timer clock and
the unknown monsters' clock pinned, the draws' frames counted from 0, and nothing drawn before (`ForgetObjectDraws`),
so no LOD of the recording before holds. A sound is named by its `SOUND_*` number, or by its file when the number was
given to the file (a monster model's sounds); a texture likewise by its `BITMAP_*` number, or by its file from
`BITMAP_NONAMED_TEXTURES_BEGIN` on (a model's textures). Those numbers follow the order the process loaded files, so
a part run would record others than the whole run. A model without actions (a stand-in for one the recording did not
load) is recorded as `bones=unposed`: `BMD::Animation` does not pose it, so its bones are what the draws before left.

A move keeps its recordings unchanged wherever that costs nothing extra. Where matching would need a concept that
only copies the old code's internals (the order of random rolls, float evaluation order), the move accepts the
difference in a commit of its own that names the fields that changed and why, checked in game.

### Order

1. Recordings and the ledger.
2. The framework: assets, values, parameters, modules and their schemas, the runtime, renderers onto the existing
   draw descriptions, cues, reload.
3. A first set of particles and effects, a skill (Death Stab: a composite system plus its cue) and a monster
   attack.
4. Batches by pattern until no `native` row is left that modules can express; lightning (joints) last.

---

## Extending

- **A new effect:** copy a template from `Systems/templates/`, change the values, see it in MuEditor. No build.
- **A new module:** a `ModuleDefinition` (its name, stage, typed parameters with unit, range and description, and
  how a use of it compiles into a step) and one line in `AddBuiltInModules`
  (`Render/Effects/Systems/BuiltInModules.cpp`). The schema check, the editor's fields and the module reference
  come from that definition; nothing else changes. The list is explicit because a static library drops files that
  only register themselves.
- **A new renderer:** the same, on the renderer side; it emits draw descriptions.
- **Effects of your own fork:** put system files in `src/bin/Override/Data/Effects/Systems/` and cue rows in an
  override of `Cues.json` ([texture packs and overrides](texture-packs.md)); a file there replaces the shipped one
  of the same name.
