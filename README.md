# Animated Knives

![Facas animadas no Minecraft: Butterfly, Bayonet, Karambit e Eclipse](docs/demo.gif)

Mod de cliente, **só visual**, para **Minecraft 1.8.9 (Forge)**, que troca suas espadas por facas 3D animadas.
No jogo e na lista de mods ele aparece como **Butterfly Knife** (id `butterflyknife`). Versão atual: **2.2.1**.

**[English](README.en.md)**

## O que faz

- As espadas na sua mão viram facas 3D detalhadas, com um braço articulado pintado com a sua skin.
- Seis animações por faca: sacar, parada, dois ataques alternados, bloqueio e inspeção.
- A sua faca também aparece em terceira pessoa e no boneco do inventário, parada, sem essas animações.
- A luz acompanha o jogo: noite, cavernas, tochas e gama.
- A Eclipse tem brilho, rastro, partículas, halo e sons próprios.
- Três luvas (esportiva, motociclista e faixas) em quatro cores, com malha própria que acompanha os dedos.
- **Kill Counter**: módulo eletrônico preso à faca que conta seus abates com espada, lendo só o chat. Um total por faca.
- Dá para criar facas e skins novas só com arquivos de dados, sem código. Veja as [notas técnicas](docs/TECHNICAL.md).

**É só visual.** Não muda alcance, hitbox, dano nem velocidade de ataque, e não envia pacotes próprios. Os outros jogadores continuam vendo uma espada normal, e você continua vendo espadas normais na mão deles.

## Facas e skins

| Faca | Skins |
|---|---|
| Butterfly Knife | Aço Padrão, Degradê, Aço Damasco, Preto Fosco, Vermelho Metálico, Azul Metálico, Verde Esmeralda, Roxo Galáxia, Dourado, Aço Temperado, Marmorizado, Rosa Fumê, Viúva Negra |
| Bayonet | Aço Padrão, Degradê, Aço Damasco, Preto Fosco, Vermelho Metálico, Azul Metálico, Verde Esmeralda, Roxo Galáxia, Dourado, Aço Temperado, Marmorizado, Rosa Fumê, Viúva Negra |
| Karambit | Aço Padrão, Degradê, Aço Damasco, Preto Fosco, Vermelho Metálico, Azul Metálico, Verde Esmeralda, Roxo Galáxia, Dourado, Aço Temperado, Marmorizado, Rosa Fumê, Viúva Negra |
| Eclipse | Eclipse (skin única, com efeitos e sons) |

## Teclas

| Tecla | Ação |
|---|---|
| **F** | Inspecionar a faca |
| **V** | Trocar de faca |
| **G** / **Shift+G** | Próxima skin / skin anterior (na Eclipse, só mostra o nome) |
| **U** | Trocar o modelo de luva (inclui sem luvas) |
| **,** (vírgula) | Trocar a cor da luva |
| **.** (ponto) | Opções do Kill Counter: ligar, desligar e zerar |
| *sem tecla* | Recarregar os arquivos das facas (F3+T também faz isso) |

Mudam em **Opções > Controles > Facas (Butterfly Knife)**.

## Requisitos

- Minecraft **1.8.9**
- Forge **11.15.1.2318** para a 1.8.9 (versão usada para compilar), ou Lunar Client 1.8.9 com mods de Forge
- Placa de vídeo com **OpenGL 3.0** ou mais novo. Sem isso, fica a espada normal.

## Instalação

Baixe `ButterflyKnife-1.8.9-2.2.1.jar` na página de [**Releases**](https://github.com/Hkawzz/animated-knives/releases). Deixe só uma versão do mod instalada.

**Forge**
1. Instale o Forge para o Minecraft 1.8.9.
2. Coloque o `.jar` na pasta `mods` do jogo (no Windows, `%APPDATA%\.minecraft\mods`).
3. Abra o jogo pelo perfil do Forge 1.8.9.

**Lunar Client**
1. No launcher, use um perfil **1.8.9** com **Forge**.
2. Feche o jogo e adicione o `.jar` aos mods desse perfil, ou copie para `%USERPROFILE%\.lunarclient\profiles\<perfil>\mods`.
3. Abra esse perfil.

## Configurações

As escolhas ficam em `config/butterflyknife.properties`, dentro de `.minecraft` (o Lunar também usa essa pasta). Edite com o jogo fechado.

| Opção | Valores |
|---|---|
| `msaa` | Antisserrilhado: `0`, `2`, `4` (padrão) ou `8` |
| `arm` | `false` esconde o braço |
| `effects` | `false` desliga os efeitos da Eclipse |
| `sounds` | `false` desliga os sons da Eclipse |
| `counter` | `false` desliga o Kill Counter |

### Kill Counter em outros servidores

As frases de abate ficam em `config/butterflyknife-kills.json`, uma lista de padrões por servidor. O padrão inicial reconhece `Fulano morreu para Beltrano.` e variações. Um abate só conta se a linha inteira casar, se o autor for você e se a vítima levou um golpe seu com espada nos últimos 10 segundos. Os totais ficam em `config/butterflyknife-kills.properties`.

## Problemas conhecidos

- O brilho de encantamento não aparece na faca.
- Em terceira pessoa a faca é maior que o real e não tem inspeção nem efeitos.
- Sem luvas, os dedos são em blocos.
- As luvas só aparecem em primeira pessoa.
- No segundo ataque da Bayonet, o antebraço cobre boa parte da lâmina.
- Na Karambit, a mão cobre quase todo o cabo na pose parada.
- A luz da Eclipse não ilumina a mão nem o cenário.
- Não testado: shaderpacks do OptiFine, resource packs que mudam a espada (CIT), placas AMD e Intel, e o Forge comum fora do ambiente de desenvolvimento.

## Regras dos servidores

O mod é só visual, mas cada servidor decide quais mods permite. **Confira as regras do servidor antes de usar.** O uso é por sua conta e risco.

## Compilar

É preciso ter o JDK 17 para rodar o Gradle e o JDK 8 para compilar o mod. Com os dois instalados e `JAVA_HOME` apontando para o JDK 17:

```
cd mod
./gradlew build
```

No PowerShell do Windows, use `.\gradlew.bat build`. O resultado é `mod/build/libs/ButterflyKnife-1.8.9-2.2.1.jar`; o arquivo `-dev` não serve para jogar.

Os scripts em [`arte/`](arte) geram as malhas, texturas, sons e dados de animação. Eles rodam com o Blender 4.2 e não são necessários para compilar.

## Créditos e avisos

- Feito com **ajuda de IA** (Claude, da Anthropic).
- Modelos, texturas, sons e animações foram criados para este projeto. Nenhum arquivo foi extraído de outros jogos; vídeos e páginas públicas serviram só de referência de ritmo, poses e cores. A Eclipse é inspirada na faca Champions 2021 do Valorant.
- **Projeto de fã**, não oficial, sem vínculo com Mojang, Microsoft, Valve ou Riot Games, nem apoio ou patrocínio delas. As marcas pertencem aos seus donos.

## Licença

Copyright © 2026 Kawan. **Todos os direitos reservados.** Não é um projeto de código aberto: você pode ler o código aqui e baixar o mod em Releases para jogar, mas copiar, modificar ou redistribuir exige permissão. Os arquivos do Gradle Wrapper pertencem ao Gradle e usam a licença Apache 2.0.
