# Doom Overkill

## Fortaleza Antiga (map FORTE01)

A Doom II / GZDoom map about a pacifist Doomguy. He starts unarmed and has to cross an ancient fortress swarming with imps. He cannot shoot, punch or kick, only run. The level ends at a closed door at the far end of the keep: step into its alcove to finish.

When he gets cornered, his **STRESS** bar fills up. When it is full, **FURY MODE** kicks in. He becomes invulnerable, goes berserk and gets the super shotgun, minigun and rocket launcher. With Brutal Doom v21 he can also kick, grab enemies and perform fatalities.

Fury has no timer. It ends only when 80% of the enemies that were in the scene when it started (those within hunting range of the player) are dead; the bar shows how many are left. While fury lasts, no new enemies appear, only the ones that already existed. New enemies start appearing and attacking again 15 seconds after fury ends. As a safety net, fury also ends if 30 seconds pass without a single one of those enemies dying. This applies to every level.

## A Estrada (map FORTE02)

The second level follows the same rules, and it needs **Brutal Doom v21** for the vehicles.

A tank and a motorbike are locked in a garage at the start. To reach them:

1. Walk north on foot, still a pacifist, until the path forks.
2. Take the west branch for the **blue keycard**, which opens the motorbike bay, or the east branch for the **red keycard**, which opens the tank bay. You can collect both.
3. Walk all the way back to the start, open a bay and press *use* on a vehicle to drive it.
4. The exit door is next to the garages, at the west end of the road, but it needs the **yellow keycard**. The yellow key waits at the far east end of the long, almost straight road.
5. Drive the whole road east, running demons over, grab the yellow key, then drive all the way back west and ram the exit door. It opens on contact, so you can stay in the vehicle.

Rules while driving:

- Outside fury mode, the vehicle guns have no ammo. You can only run demons over.
- In fury mode the vehicle guns are unlocked, with unlimited ammo.
- The horde director keeps spawning demons ahead of you on the road, both on the way out and on the way back.
- Brutal Doom vehicles cannot pick up items, so the mod collects keys when you drive over them.

## O Grande Corredor (map FORTE04)

The third level follows FORTE02. It works with plain Doom 2, but the motorbike ride at the end needs **Brutal Doom v21** (without it, you run back on foot).

1. **The labyrinth.** You start in a small room next to a locked **blue door**. To the west lies a large maze with loops, open-air arenas, dark rooms and hidden closets that burst open with an ambush when you walk past. The **blue keycard** is in the farthest room, and picking it up opens two more closets around it. Bring it back and open the blue door.
2. **The great corridor.** Behind the door is a very long, wide, straight corridor full of hordes. At its far end is a control room with three switches, the **yellow keycard** and a closed garage.
3. **Switch 1.** Both corridor walls slide open along the whole length, revealing galleries packed with explosive barrels. Platforms rise from the floor carrying more barrels, and a low wall rises in front of the control room. The wall covers only half of the room's width: stay behind it to be safe, or watch the show from the open half at your own risk.
4. **Switch 2** works only after the walls and platforms finish moving. It blows up the barrel nearest the control room and sends a chain reaction rolling down the whole corridor, from the far end back to the entrance. Every enemy in the corridor dies. So do you, if you are still in the corridor. Watching from the open half of the control room costs about 90 health: you survive only if your health is nearly full.
5. **Switch 3** works only after the chain reaction ends. It opens the garage with the motorbike.
6. **The run back.** Grab the yellow key, ride the bike back down the corridor and ram the yellow exit door, next to the blue door. No new hordes appear after switch 2, only ten lone imps along the way, and the blue door closes so nothing else wanders in from the labyrinth.

Switches must be used in order; pressing one too early only shows a message. Enemy fire cannot set the barrels off, but your own shots can. If you blow them up early, switch 2 just clears the corridor and unlocks switch 3.

### What is in this repository

Only source code. No game data, engine files or copyrighted music are included.

- `fortaleza_src/gerar_mapa.py`: builds the maps and the packages.
- `fortaleza_src/mapa_grade.py`: grid-based UDMF map builder shared by all maps.
- `fortaleza_src/forte01.py`, `fortaleza_src/forte02.py`, `fortaleza_src/forte04.py`: map layouts. `forte04.py` also generates the map constants used by the scripts (`forte04_dados.zs`, written straight into the package).
- `fortaleza_src/ZSCRIPT.zs`: pacifist and fury rules, vehicle rules (run-over damage), horde director and music.
- `fortaleza_src/forte04.zs`: FORTE04 events (switches, barrel chain reaction, ambush closets).
- `fortaleza_src/MAPINFO.txt`: map and episode definition.
- `Jogar Fortaleza (*.bat)`: Windows launchers.

### Files you must provide

The game files go in the shared `jogo/` folder at the root of the doom-mods repository, next to this folder, and are used by every mod. Only `fury-music.mp3` goes in this folder. None of them are tracked by git.

| File | Purpose |
|------|---------|
| GZDoom 4.12+ (`gzdoom.exe`, `gzdoom.pk3`, its DLLs and `soundfonts/`) | Engine |
| `DOOM2.WAD` | IWAD (required) |
| `brutalv21.pk3` | Brutal Doom v21. Optional for FORTE01; required for the vehicles in FORTE02 and the motorbike in FORTE04. |
| `DOOM.WAD` | Optional. The build extracts the E1M5 music from it. |
| `fury-music.mp3` | Optional, in this folder. Any MP3 of your choice, played in a loop during fury mode. |

### Music

The level picks at random between three tracks:

- **Into Sandy's City** (MAP09)
- **The Demon's Dead** (MAP10/16)
- **Suspense** (E1M5)

The first two are read directly from your `DOOM2.WAD`. **Suspense** is extracted at build time from your own `DOOM.WAD`.

For the fury mode soundtrack, place an MP3 file named exactly **`fury-music.mp3`** in this folder before building. It plays from the start, in a loop, each time fury mode begins.

The extracted tracks and the MP3 are packed into `fortaleza_music.pk3`. This local package is for your own use only: do not commit or redistribute it. If `DOOM.WAD` or the MP3 is missing, the mod still works. It skips the missing track, and fury mode keeps the normal music playing.

### Build and play

```powershell
cd fortaleza_src
python gerar_mapa.py
```

This creates:

- `fortaleza.pk3`: the maps and scripts.
- `fortaleza_music.pk3`: your local music.

Then run `Jogar Fortaleza (Brutal Doom).bat` or `Jogar Fortaleza (Doom 2 normal).bat`. To start directly at FORTE02, run `Jogar Estagio 2 - A Estrada (Brutal Doom).bat`. To start at FORTE04, run `Jogar Estagio 4 - O Grande Corredor (Brutal Doom).bat`. All launchers load `fortaleza_music.pk3` when it exists.

The launchers rebuild both packages with `python fortaleza_src\gerar_mapa.py` before starting the game, so the game always matches the branch you have checked out. This needs Python 3 on the `PATH`. Without Python, they start with the `fortaleza.pk3` already in the folder.

The launchers start at FORTE01. FORTE02 follows when you finish FORTE01, and FORTE04 follows FORTE02. To go straight to a level, open the console and type `map FORTE02` or `map FORTE04`.

Console helpers for testing:

- `netevent furia_teste` triggers fury mode right away.
- `netevent forte_status` prints the player class, vehicle state, position and kill count.
