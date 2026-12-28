# Animated Knives

<!-- GIF: save it as docs/demo.gif and replace the line below with: ![Demo](docs/demo.gif) -->
> *Demo GIF coming soon.*

A client-side, **visual-only** mod for **Minecraft 1.8.9 (Forge)** that replaces your swords with animated 3D knives.
In game and in the mod list it appears as **Butterfly Knife** (mod id `butterflyknife`). Current version: **2.1**.

**[Português](#português)**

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
| Butterfly Knife | Standard Steel, Gradient, Damascus Steel, Matte Black, Metallic Red |
| Bayonet | Standard Steel, Gradient, Damascus Steel, Matte Black, Metallic Red |
| Karambit | Standard Steel, Gradient, Damascus Steel, Matte Black, Metallic Red |
| Eclipse | Eclipse (single skin, with effects and sounds) |

## Keys

| Key | Action |
|---|---|
| **F** | Inspect the knife |
| **V** | Switch knife |
| **G** | Switch skin (on the Eclipse it only shows the name) |
| *unbound* | Reload the knife files (F3+T also does it) |

Change them in **Options > Controls > Knives (Butterfly Knife)**.

## Requirements

- Minecraft **1.8.9**
- Forge **11.15.1.2318** for 1.8.9 (the version it is built against), or Lunar Client 1.8.9 with Forge mods
- A graphics card with **OpenGL 3.0** or newer. Without it, you keep the normal sword.

## Installation

Download `ButterflyKnife-1.8.9-2.1.jar` from the **Releases** page. Keep only one version of the mod installed.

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
- The hand has blocky fingers, with an imperfect joint at the base of the thumb.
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

On Windows PowerShell, use `.\gradlew.bat build`. The result is `mod/build/libs/ButterflyKnife-1.8.9-2.1.jar`; the `-dev` file is not for playing.

The scripts in [`arte/`](arte) generate the meshes, textures, sounds and animation data. They run with Blender 4.2 and are not needed to compile.

## Credits and disclaimer

- Made with the **help of AI** (Claude, by Anthropic).
- The models, textures, sounds and animations were created for this project. No files were extracted from other games; public videos and pages were used only as references for rhythm, poses and colors. The Eclipse is inspired by the Champions 2021 knife from Valorant.
- This is an unofficial **fan project**. It is not affiliated with, endorsed by or sponsored by Mojang, Microsoft, Valve or Riot Games. Trademarks belong to their owners.

## License

Copyright © 2026 Kawan. **All rights reserved.** This is not an open-source project: you may read the code here and download the mod from Releases to play, but copying, modifying or redistributing it requires permission. The Gradle Wrapper files belong to Gradle and use the Apache 2.0 license.

---

## Português

Mod de cliente, **só visual**, para **Minecraft 1.8.9 (Forge)**, que troca suas espadas por facas 3D animadas. No jogo ele aparece como **Butterfly Knife** (`butterflyknife`). Versão atual: **2.1**.

### O que faz

- As espadas na sua mão viram facas 3D, com um braço articulado pintado com a sua skin.
- Seis animações por faca: sacar, parada, dois ataques alternados, bloqueio e inspeção.
- A sua faca também aparece em terceira pessoa e no inventário, parada.
- A Eclipse tem brilho, rastro, partículas, halo e sons próprios.

**É só visual.** Não muda alcance, hitbox, dano nem velocidade de ataque, e não envia pacotes próprios. Os outros jogadores continuam vendo uma espada normal.

### Facas e skins

| Faca | Skins |
|---|---|
| Butterfly Knife, Bayonet e Karambit | Aço Padrão, Degradê, Aço Damasco, Preto Fosco, Vermelho Metálico |
| Eclipse | Eclipse (skin única, com efeitos e sons) |

### Teclas

| Tecla | Ação |
|---|---|
| **F** | Inspecionar |
| **V** | Trocar de faca |
| **G** | Trocar a skin (na Eclipse, só mostra o nome) |
| *sem tecla* | Recarregar os arquivos das facas (F3+T também faz isso) |

Mudam em **Opções > Controles > Facas (Butterfly Knife)**.

### Requisitos

Minecraft 1.8.9, Forge 11.15.1.2318 (ou Lunar Client 1.8.9 com mods de Forge) e placa de vídeo com OpenGL 3.0 ou mais novo.

### Instalação

Baixe `ButterflyKnife-1.8.9-2.1.jar` em **Releases** e deixe só uma versão do mod instalada.

- **Forge:** instale o Forge para a 1.8.9, coloque o `.jar` em `%APPDATA%\.minecraft\mods` e abra o jogo pelo perfil do Forge.
- **Lunar Client:** use um perfil **1.8.9** com **Forge**, feche o jogo, adicione o `.jar` aos mods desse perfil (ou copie para `%USERPROFILE%\.lunarclient\profiles\<perfil>\mods`) e abra o perfil.

### Problemas conhecidos

- O brilho de encantamento não aparece na faca.
- Em terceira pessoa a faca é maior que o real e não tem inspeção nem efeitos.
- Os dedos são em blocos, com um encaixe imperfeito na base do polegar.
- No segundo ataque da Bayonet, o antebraço cobre boa parte da lâmina.
- Na Karambit, a mão cobre quase todo o cabo na pose parada.
- A luz da Eclipse não ilumina a mão nem o cenário.
- Não testado: shaderpacks do OptiFine, resource packs que mudam a espada (CIT), placas AMD e Intel, e o Forge comum fora do ambiente de desenvolvimento.

### Avisos

- **Confira as regras do servidor antes de usar.** Mesmo sendo só visual, cada servidor decide quais mods permite. O uso é por sua conta e risco.
- Feito com **ajuda de IA** (Claude, da Anthropic).
- **Projeto de fã**, não oficial, sem vínculo com Mojang, Microsoft, Valve ou Riot Games, nem apoio delas. As marcas pertencem aos seus donos.
- Modelos, texturas, sons e animações foram criados para este projeto. Nenhum arquivo foi extraído de outros jogos.

### Licença

Copyright © 2026 Kawan. **Todos os direitos reservados.** Não é um projeto de código aberto: você pode ler o código aqui e baixar o mod em Releases para jogar, mas copiar, modificar ou redistribuir exige permissão. Os arquivos do Gradle Wrapper pertencem ao Gradle e usam a licença Apache 2.0.
