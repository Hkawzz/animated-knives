# Animated Knives

![Animated knives in Minecraft: Butterfly, Bayonet, Karambit and Eclipse](docs/demo.gif)

A client-side, **visual-only** mod for **Minecraft 1.8.9 (Forge)** that replaces your swords with animated 3D knives.
In game and in the mod list it appears as **Butterfly Knife** (mod id `butterflyknife`). Current version: **2.2.1**.

**[Português](README.md)**

## What it does

- Swords in your hand become detailed 3D knives, with a jointed arm painted with your own player skin.
- Six animations per knife: draw, idle, two alternating attacks, block and inspect.
- Your knife also shows in third person and on the inventory figure (static, without the animations above).
- Lighting follows the game: night, caves, torches and gamma.
- The Eclipse knife has its own glow, trail, particles, halo and sounds.
- New knives and skins can be added with data files, without code. See the [technical notes](docs/TECHNICAL.md) (in Portuguese).

**It is only visual.** It does not change reach, hitboxes, damage or attack speed, and sends no packets of its own. Other players still see a normal sword, and you still see normal swords in their hands.

## Knives and skins

| Knife | Skins |
|---|---|
| Butterfly Knife | Standard Steel, Gradient, Damascus Steel, Matte Black, Metallic Red, Metallic Blue, Emerald Green, Galaxy Purple, Gold, Tempered Steel, Marbled, Smoked Pink, Black Widow |
| Bayonet | Standard Steel, Gradient, Damascus Steel, Matte Black, Metallic Red, Metallic Blue, Emerald Green, Galaxy Purple, Gold, Tempered Steel, Marbled, Smoked Pink, Black Widow |
| Karambit | Standard Steel, Gradient, Damascus Steel, Matte Black, Metallic Red, Metallic Blue, Emerald Green, Galaxy Purple, Gold, Tempered Steel, Marbled, Smoked Pink, Black Widow |
| Eclipse | Eclipse (single skin, with effects and sounds) |

## Keys

| Key | Action |
|---|---|
| **F** | Inspect the knife |
| **V** | Switch knife |
| **G** / **Shift+G** | Next / previous skin (on the Eclipse it only shows the name) |
| **U** | Switch glove model (includes no gloves) |
| **,** (comma) | Switch glove color |
| **.** (period) | Kill Counter options: on, off and reset |
| *unbound* | Reload the knife files (F3+T also does it) |

Change them in **Options > Controls > Knives (Butterfly Knife)**.

## Requirements

- Minecraft **1.8.9**
- Forge **11.15.1.2318** for 1.8.9 (the version it is built against), or Lunar Client 1.8.9 with Forge mods
- A graphics card with **OpenGL 3.0** or newer. Without it, you keep the normal sword.

## Installation

Download `ButterflyKnife-1.8.9-2.2.1.jar` from the **Releases** page. Keep only one version of the mod installed.

**Forge**
1. Install Forge for Minecraft 1.8.9.
2. Put the `.jar` in the `mods` folder of your game directory (on Windows, `%APPDATA%\.minecraft\mods`).
3. Start the game with the Forge 1.8.9 profile.

**Lunar Client**
1. In the launcher, use a **1.8.9** profile with **Forge**.
2. Close the game and add the `.jar` to that profile's mods, or copy it to `%USERPROFILE%\.lunarclient\profiles\<profile>\mods`.
3. Launch that profile.

## Settings

Your choices are saved in `config/butterflyknife.properties` inside `.minecraft` (Lunar uses that folder too). Edit it with the game closed.

| Option | Values |
|---|---|
| `msaa` | Anti-aliasing: `0`, `2`, `4` (default) or `8` |
| `arm` | `false` hides the arm |
| `effects` | `false` turns off the Eclipse effects |
| `sounds` | `false` turns off the Eclipse sounds |

## Known issues

- The enchantment glint does not show on the knife.
- In third person the knife is larger than life and has no inspect animation or effects.
- Without gloves, the fingers are blocky.
- Gloves only show in first person.
- The Kill Counter only knows the kill messages listed in `config/butterflyknife-kills.json` (Portuguese ones by default).
- On the Bayonet's second attack, the forearm covers much of the blade.
- On the Karambit, the hand covers almost all of the handle while idle.
- The Eclipse glow does not light the hand or the world.
- Not tested: OptiFine shader packs, resource packs that change swords (CIT), AMD and Intel graphics, and plain Forge outside the development environment.

## Server rules

The mod is only visual, but each server decides which mods it allows. **Check the server's rules before using it.** You use it at your own risk.

## Building

You need JDK 17 to run Gradle and JDK 8 to compile the mod. With both installed and `JAVA_HOME` pointing to JDK 17:

```
cd mod
./gradlew build
```

On Windows PowerShell, use `.\gradlew.bat build`. The result is `mod/build/libs/ButterflyKnife-1.8.9-2.2.1.jar`; the `-dev` file is not for playing.

The scripts in [`arte/`](arte) generate the meshes, textures, sounds and animation data. They run with Blender 4.2 and are not needed to compile.

## Credits and disclaimer

- Made with the **help of AI** (Claude, by Anthropic).
- The models, textures, sounds and animations were created for this project. No files were extracted from other games; public videos and pages were used only as references for rhythm, poses and colors. The Eclipse is inspired by the Champions 2021 knife from Valorant.
- This is an unofficial **fan project**. It is not affiliated with, endorsed by or sponsored by Mojang, Microsoft, Valve or Riot Games. Trademarks belong to their owners.

## License

Copyright © 2026 Kawan. **All rights reserved.** This is not an open-source project: you may read the code here and download the mod from Releases to play, but copying, modifying or redistributing it requires permission. The Gradle Wrapper files belong to Gradle and use the Apache 2.0 license.
