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
- Three glove models (sport, moto and hand wraps) in four colors, with their own mesh that follows the fingers.
- **Kill Counter**: an electronic module on the knife that counts your sword kills by reading the chat. One total per knife.
- The Eclipse knife has its own glow, trail, particles, halo and sounds.
- New knives and skins can be added with data files, without code. See the [technical notes](docs/TECHNICAL.md) (in Portuguese).

**It is only visual.** It does not change reach, hitboxes, damage or attack speed, and sends no packets of its own. Other players still see a normal sword, and you still see normal swords in their hands.

## Knives and skins

| Knife | Skins |
|---|---|
| Butterfly Knife, Bayonet and Karambit | all 13 below, on each one |
| Eclipse | Eclipse (single skin, with effects and sounds) |

**The 13 skins:** Standard Steel, Gradient, Damascus Steel, Matte Black, Metallic Red, Metallic Blue, Emerald Green, Purple Galaxy, Gold, Tempered Steel, Marbled, Smoked Pink and Black Widow.

## Gloves

| Models | Colors |
|---|---|
| Sport Gloves, Moto Gloves, Hand Wraps, or no gloves | Red, White, Black and Blue |

They work with every knife. Your choice is saved.

## Kill Counter

An electronic module attached to the knife, with a lit six-digit display. You can read it while inspecting the knife (**F**).

- **Each knife has its own total.** Switching skins does not change the number, and it stays saved when you close the game.
- It only counts **your** kills where you hit the victim **with a sword** in the previous 10 seconds. The kill goes to the knife that landed the last hit.
- The **period** key opens the options: turn on or off, see the totals, and reset with confirmation.

**The counter depends on each server's messages.** It only reads the chat you already see and sends nothing. Out of the box it recognizes Portuguese messages like these:

```
Alice morreu para Bob.
Alice morreu no void para Bob. KILL FINAL!
Alice foi jogado no void por Bob. PRIMEIRA KILL!
```

On servers with other messages, it does not count until you add a pattern.

### Adding a pattern

1. Close the game and open `config/butterflyknife-kills.json` in the `.minecraft` folder.
2. Add a block to `servers`. This example is for a server that writes `Alice was killed by Bob.`:

```json
{
  "servers": [
    {
      "host": "example.com", "victim": 1, "killer": 2,
      "patterns": [
        "^(\\w{3,16}) was killed by (\\w{3,16})\\.$"
      ]
    },
    {
      "host": "*", "victim": 1, "killer": 2,
      "patterns": [ "keep the pattern that came with the file here" ]
    }
  ]
}
```

- `host`: the server address. `example.com` also covers `play.example.com`. `*` covers every server without its own block.
- `patterns`: Java regular expressions. The **whole line** must match, without color codes. In JSON, each `\` is written as `\\`.
- `victim` and `killer`: which group in parentheses is the player who died and which is the killer.
- Use `\\w{3,16}` for player names instead of `.*`, so a line typed in chat by another player does not count.

3. Start the game. If the message is recognized but the kill does not count for lack of a recent hit, the log says so. **Log unknown kill messages**, in the counter options, logs lines no pattern recognized, but only those containing the Portuguese word "morreu".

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

Download `ButterflyKnife-1.8.9-2.2.1.jar` from the [**Releases**](https://github.com/Hkawzz/animated-knives/releases) page. Keep only one version of the mod installed.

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
| `counter` | `false` turns off the Kill Counter |
| `counterDebug` | `true` logs kill messages that were not recognized |
| `knife` | `butterfly`, `bayonet`, `karambit` or `eclipse` |
| `skin.butterfly`, `skin.bayonet`, `skin.karambit` | name of the skin folder |
| `glove` | `none`, `sport`, `moto` or `wraps` |
| `gloveColor` | `red`, `white`, `black` or `blue` |

The last four rows change by themselves when you use the keys. Kill Counter totals are stored in `config/butterflyknife-kills.properties`.

## Known issues

- The enchantment glint does not show on the knife.
- In third person the knife is larger than life and has no inspect animation or effects.
- Without gloves, the fingers are blocky.
- Gloves only show in first person.
- When drawing the Butterfly, the glove briefly touches the handle.
- The Kill Counter only counts on servers whose messages it knows (see [Kill Counter](#kill-counter)).
- On the Bayonet's second attack, the forearm covers much of the blade.
- On the Karambit, the hand covers almost all of the handle while idle.
- The Eclipse glow does not light the hand or the world.
- Not tested: OptiFine shader packs, resource packs that change swords (CIT), AMD and Intel graphics, and plain Forge outside the development environment. The FPS of 2.2 has not been compared with 2.1 either.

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
