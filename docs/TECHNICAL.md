# Notas técnicas: Butterfly Knife 2.2.2

Mod só visual, de cliente, para Forge 1.8.9 (modid `butterflyknife`).

**Resumo:** quatro facas (Butterfly, Bayonet, Karambit e Eclipse), seis animações por faca, primeira e terceira pessoa. A Eclipse tem brilho, rastro, partículas, halo e som próprios. A 2.2 trouxe luvas, Kill Counter e oito skins novas (seção 9).

## 1. Estrutura

```
├─ README.md
├─ docs/TECHNICAL.md                este arquivo
├─ arte/                            scripts que geram malhas, texturas e dados
│  ├─ build_models.py  build_textures.py  build_data.py
│  ├─ build_anims.py                animações da Karambit e da Eclipse
│  ├─ build_effects.py              effects.json e sons da Eclipse
│  ├─ rig.py  check_hand.py         confere dedos e centro do anel
│  ├─ glovedefs.py  glovelib.py  build_gloves.py  build_glove_textures.py  build_glove_data.py
│  ├─ fit_gloves.py  check_gloves.py  ajusta e confere os dedos com luva
│  ├─ build_counter.py              módulo do Kill Counter
│  ├─ build_skins.py                skins em camadas (6 a 13)
│  └─ optimize_png.py  Espreme.java  compactam os PNGs; Junta.java monta folhas de revisão
└─ mod/
   ├─ build.gradle, settings.gradle, gradle.properties
   ├─ gradlew, gradlew.bat, gradle/ Gradle Wrapper
   ├─ g.ps1                         chama um Gradle portátil em ferramentas/ (opcional)
   ├─ ver.ps1                       gera imagens das animações sem abrir o jogo
   └─ src/
      ├─ main/java/com/kawan/butterflyknife/        (+ core/)
      ├─ main/resources/assets/butterflyknife/      dados
      └─ dev/java/.../dev/                          testes, fora do jar
```

Ficam fora do repositório: `ferramentas/` (JDK 8 e 17, Gradle e Blender portáteis), `arte/cache/` (resultados intermediários, refeitos pelos scripts) e `arte/skin_teste.png`. O `ver.ps1` precisa de `ferramentas/` e de uma skin de jogador: indique a sua em `VER_SKIN`.

### Classes ligadas ao Minecraft

| Classe | Papel |
|---|---|
| `ButterflyKnifeMod` | Entrada do mod: registra teclas e eventos. |
| `KnifeView` | Liga o jogo ao motor: item na mão, golpes, bloqueio, luz, balanço, trocas e recarga. |
| `HeldKnife` | Faca na mão do próprio jogador em terceira pessoa e no boneco do inventário. |
| `SwordModel` | Envolve o modelo da espada para escondê-la no Forge comum. |
| `Settings` | Lê e grava as escolhas. |
| `CounterScreen` | Tela de opções do Kill Counter. |

### Classes do motor (`core/`, sem dependência do Minecraft)

| Classe | Papel |
|---|---|
| `Library` | Carrega todos os arquivos de dados. Uma faca com erro é ignorada sem derrubar as outras. |
| `KnifeDef` | Uma faca: nomes, peças, malha, animações e skins. |
| `Rig` | Esqueleto: peças, pivôs e canais. |
| `Clip` | Uma animação por keyframes e suas curvas. |
| `Pose` | Posição de todas as peças em um instante. |
| `Animator` | Decide qual animação toca e faz as transições. |
| `Gfx` | Todo o desenho em OpenGL. |
| `Effects` | Lê o `effects.json` e calcula rastro, partículas e halo. |
| `GloveDef` | Uma luva: malha, pesos e cores. |
| `KillCounter` | Lê as mensagens de abate, guarda os golpes e os totais. |
| `Obj`, `M`, `Source` | Leitor de OBJ, matemática e origem dos arquivos. |

`dev/AutoTest` é o roteiro de testes dentro do jogo; `dev/Viewer` é o visualizador do `ver.ps1`; `dev/CounterTest` testa o contador sem abrir o jogo.

### Arquivos de dados (`assets/butterflyknife/`)

| Arquivo | Papel |
|---|---|
| `view.json` | Campo de visão, exposição, balanço, tamanho e inclinação em terceira pessoa. |
| `env.png` | Ambiente usado nos reflexos. |
| `shaders/knife.vsh`, `knife.fsh` | Shaders da faca. |
| `shaders/fx.vsh`, `fx.fsh` | Shaders do rastro, das partículas e do halo. |
| `sounds.json`, `sounds/eclipse/` | Sons da Eclipse. |
| `arm/arm.json`, `classic.obj`, `slim.obj` | Esqueleto e malhas do braço (comum e fino). |
| `knives/index.json` | Lista de facas. |
| `knives/<faca>/knife.json` | Nome, peças e pivôs. |
| `knives/<faca>/model.obj`, `normal.png` | Malha e relevo. |
| `knives/<faca>/animations.json` | Animações. |
| `knives/<faca>/skins.json`, `skins/<skin>/` | Lista de skins; cor, material e nome de cada uma. |
| `knives/<faca>/effects.json` | Opcional: efeitos e sons. Só a Eclipse tem. |
| `knives/<faca>/detail.png` | Escovado (R), desgaste das quinas (G) e sombra (B), comuns às skins da faca. |
| `knives/<faca>/counter.json` | Peça e posição do Kill Counter. |
| `gloves/`, `counter/` | Luvas e módulo do contador (seção 9). |
| `skins/<skin>/glow.png` | Opcional: desenho das linhas de energia. |
| `lang/` | Nomes das teclas em pt_BR e en_US. |

## 2. Renderização

### Eventos usados

| Evento | Uso |
|---|---|
| `ModelBakeEvent` | Envolve as espadas com `SwordModel` e recarrega os dados (também no F3+T). |
| `RenderWorldLastEvent` | Desenha a faca e o braço em primeira pessoa. |
| `RenderHandEvent` | Cancela a mão comum enquanto a faca está ativa. |
| `RenderPlayerEvent.Pre/Post` | Marca quando o próprio jogador está sendo desenhado. |
| `ClientTickEvent` | Detecta golpe, bloqueio, troca de item e menu aberto. |
| `KeyInputEvent`, `MouseInputEvent` | Teclas do mod. |

### Ordem em primeira pessoa
1. O jogo desenha o mundo.
2. O mod desenha a faca, depois o braço, em um quadro próprio com antisserrilhado (4x por padrão).
3. Esse quadro é colocado sobre a tela, sem alterar a profundidade do mundo.
4. O mod cancela a mão comum e pede ao jogo só os efeitos de fogo, água e bloco na frente dos olhos.
5. O jogo desenha a interface.

### Terceira pessoa
A camada que desenha o item na mão pula a espada, e uma camada nova desenha só a faca, respeitando a profundidade do mundo. Vale apenas para o próprio jogador.

### Por que cancelar a mão
No Lunar, esconder o modelo não bastou: nem o modelo vazio nem a escala zero tiveram efeito. O que resolveu foi `RenderHandEvent`. O `SwordModel` continua como segunda proteção. O comentário no topo dessa classe, que fala da leitura das transformações, ficou desatualizado.

### Luz
- Usa a textura de luz do próprio jogo na posição do jogador: noite, caverna, tocha e gama entram na conta.
- O metal soma reflexo do ambiente, luzes de estúdio presas à câmera e uma luz principal.
- Há sombra de contato entre mão e cabo.

### Texturas
- 2048x2048, fora do atlas, com mipmaps e filtro anisotrópico de até 8x.
- `color.png` é a cor. `material.png` guarda oclusão (R), rugosidade (G) e metal (B).
- São lidas em segundo plano; a faca anterior fica na tela até a nova carregar. No máximo três skins ficam na memória de vídeo.

### Braço
Malha própria com dedos articulados, pintada com a skin atual do jogador. Respeita braço comum ou fino e a opção da manga direita. Só aparece em primeira pessoa.

### Efeitos
- Só existem para facas com `effects.json`. As outras usam o mesmo programa de shader da 2.0.
- O brilho entra no shader da faca. Rastro, partículas e halo são desenhados no quadro da faca, sem clarear o resto da tela.
- O rastro refaz o caminho real da lâmina a cada 4 ms, então não depende do FPS.
- Os efeitos são canais da própria animação. Quando ela é interrompida, eles somem junto, na mesma transição.
- Só aparecem em primeira pessoa. Em terceira pessoa e no inventário, a Eclipse mostra apenas as cores.

### Estado do OpenGL
Tudo é salvo antes e restaurado depois. Se houver erro ao desenhar, o mod registra no log e volta à espada normal até o próximo F3+T.

## 3. Formato dos dados

Medidas em centímetros, lâmina em +Y, fio em +X. Tempos em segundos, ângulos em graus.

### Modelo
Trecho de `knives/butterfly/knife.json`:

```json
{
  "name": {"pt_BR": "Butterfly Knife", "en_US": "Butterfly Knife"},
  "joints": [
    {"name": "handle_a", "parent": "spin"},
    {"name": "blade", "parent": "handle_a", "hinge": [-0.62, 0, 0], "axis": [0, 0, 1], "channel": "a"}
  ]
}
```

O nome da peça é o nome do objeto no `model.obj` (`o blade`). `hinge` é o pino, `axis` o eixo e `channel` o canal da animação que a gira. O OBJ precisa ter posição, UV e normal.

### Animação
Bloqueio da butterfly, em `animations.json`:

```json
"block": {
  "length": 0.20, "blend": 0.09,
  "joints": {"hand": {
    "pos": [[0, 10.0, -7.6, -26], [0.11, 8.4, -5.6, -25.4], [0.20, 8.8, -6.2, -25.6]],
    "rot": [[0, -0.74, 0.55, -0.35, 0.42, 0.82, 0.35], [0.11, -0.86, 0.50, -0.02, 0.36, 0.66, 0.62], [0.20, -0.84, 0.53, -0.05, 0.38, 0.66, 0.60]]}},
  "channels": {"thumb_up": [[0, 0.1], [0.2, 0.35]]}
}
```

- O primeiro número de cada chave é o tempo.
- `rot` aceita 3 números (ângulos), 4 (quaternion) ou 6 (direção da lâmina + direção das costas da mão).
- Um texto no fim da chave escolhe a curva: `spline` (padrão), `linear`, `in`, `out`, `inout`, `back` ou `hold`.
- `base` define a pose de tudo o que a animação não mexe.

### Skin
`knives/butterfly/skins/damascus/skin.json`, ao lado de `color.png` e `material.png`:

```json
{"name": {"pt_BR": "Aço Damasco", "en_US": "Damascus Steel"}}
```

### Adicionar uma skin
1. Crie `knives/<faca>/skins/<nova>/`.
2. Coloque `color.png`, `material.png` e `skin.json`. Use uma skin existente como base, pois o desenho segue a UV da faca.
3. Acrescente `<nova>` em `knives/<faca>/skins.json`.
4. Recompile, ou use um resource pack com os mesmos caminhos e aperte F3+T.

### Adicionar uma faca
1. Crie `knives/<nova>/` com `knife.json`, `model.obj` e `normal.png`.
2. Crie `animations.json` com `base` e seis animações obrigatórias: `draw`, `idle`, `attack1`, `attack2`, `block` e `inspect`.
3. Adicione `skins.json` e pelo menos uma skin.
4. Acrescente `<nova>` em `knives/index.json`.
5. Recompile, ou use resource pack e F3+T.

As listas de vários pacotes são somadas, então um resource pack pode conter só a novidade. Esse caminho existe no código, mas não foi testado.

### Faca com anel
Na Karambit e na Eclipse, a origem do modelo é o centro do anel, e a peça `spin` gira em `[0, 0, 0]`. O bloco opcional `held` do `knife.json` define a pega em terceira pessoa.

### Efeitos (`effects.json`)
Trechos de `knives/eclipse/effects.json`:

```json
{
  "glow": {"from": [0.52, 0.18, 1.0], "to": [0.12, 0.85, 1.0], "period": 3.6, "pulse": 0.3},
  "trail": {"from": [-2.6, 9.6, 0], "to": [4.75, 16.84, 0], "seconds": 0.11, "strength": 0.62},
  "halo": {"radius": 5.5, "behind": 4.0},
  "sounds": {"draw": {"name": "eclipse.draw"}},
  "clips": {"attack1": {"trail": [[0, 0], [0.07, 1], [0.27, 0]]}}
}
```

| Campo | Papel |
|---|---|
| `glow` | Cores do anel e da ponta, período e força do pulso, aura. |
| `path` | Caminho da energia, do anel até a ponta. |
| `trail` | Trecho da lâmina que deixa rastro e duração. |
| `particles` | Quantidade, distância, tamanho e velocidade das partículas. |
| `halo` | Raio e distância atrás da faca. |
| `sounds` | Som de cada animação. |
| `base`, `clips` | Intensidade ao longo do tempo: `glow`, `sweep`, `power`, `trail`, `particles` e `halo`. |

## 4. Animações

| Animação | Butterfly | Bayonet | Conteúdo |
|---|---|---|---|
| `draw` (sacar) | 1,05 s | 0,85 s | Butterfly abre os dois cabos; bayonet gira na mão. |
| `idle` (parada) | 4,2 s, repete | 4,6 s, repete | Respiração leve. |
| `attack1` | 0,46 s | 0,50 s | Corte da direita para a esquerda. |
| `attack2` | 0,46 s | 0,50 s | Butterfly corta de volta; bayonet estoca. |
| `block` | 0,20 s | 0,22 s | Sobe a faca e segura a pose final. |
| `inspect` | 5,0 s | 5,2 s | Butterfly: várias viradas com cabos independentes. Bayonet: mostra os dois lados e gira. |

| Animação | Karambit | Eclipse | Conteúdo |
|---|---|---|---|
| `draw` | 0,82 s | 0,95 s | Gira pelo anel e para na mão. Na Eclipse, a energia corre do anel até a ponta. |
| `idle` | 4,4 s, repete | 4,8 s, repete | Respiração leve. Na Eclipse, as linhas pulsam. |
| `attack1` | 0,46 s | 0,46 s | Corte curvo. |
| `attack2` | 0,46 s | 0,48 s | Corte curvo no sentido oposto. |
| `block` | 0,20 s | 0,22 s | Sobe a faca e segura. |
| `inspect` | 5,3 s | 6,6 s | Karambit: dois lados e giros no dedo. Eclipse: giros, voo de 1,5 s sobre a mão com halo no ponto alto, e volta ao dedo. |

### Transições
- Tudo roda em tempo real, não em ticks.
- Ao trocar de animação, a pose atual se mistura com a nova. O tempo é o `blend` da animação: 0,045 s nos ataques, 0,09 s no bloqueio, 0,12 s na inspeção.
- Ao terminar, volta para `idle` em 0,14 s.

### Interrupções

| Ação | Efeito |
|---|---|
| Atacar | Interrompe o que estiver tocando e alterna `attack1` / `attack2`. |
| Bloquear | Interrompe e segura a pose; ao soltar, volta para `idle`. |
| Abrir menu ou chat | Encerra a inspeção. |
| Trocar de item | Encerra; se o novo item for espada, toca `draw`. |
| F durante ataque ou no início do saque | A inspeção espera a animação terminar. |
| F durante a inspeção | Recomeça. |
| F bloqueando | Ignorado. |

Em terceira pessoa a faca fica aberta e parada: acompanha o braço, mas não toca essas animações.

## 5. Teclas e configurações

| Tecla | Ação |
|---|---|
| F | Inspecionar |
| V | Trocar de faca: Butterfly, Bayonet, Karambit, Eclipse |
| G / Shift+G | Próxima skin / skin anterior (na Eclipse, só mostra o nome) |
| U | Trocar o modelo de luva, incluindo sem luvas |
| vírgula | Trocar a cor da luva |
| ponto | Opções do Kill Counter |
| sem tecla | Recarregar arquivos das facas |

- Mudam em Opções > Controles > "Facas (Butterfly Knife)".
- A skin usa G, e não B, porque B abre a roda de emotes do Lunar. V também é usada pelo ReplayMod no editor de replay.

As escolhas são gravadas a cada troca em `config/butterflyknife.properties`, na pasta do jogo. O Lunar usa a pasta `config` do `.minecraft`, e não a do perfil.

| Chave | Valores |
|---|---|
| `knife` | `butterfly`, `bayonet`, `karambit` ou `eclipse` |
| `skin.butterfly`, `skin.bayonet`, `skin.karambit` | `steel`, `fade`, `damascus`, `matte_black`, `red_metallic`, `deep_blue`, `emerald`, `galaxy`, `gold`, `tempered`, `marble`, `smoke_pink`, `widow` |
| `glove` | `none`, `sport`, `moto` ou `wraps` |
| `gloveColor` | `red`, `white`, `black` ou `blue` |
| `counter` | `false` desliga o Kill Counter (padrão `true`) |
| `counterDebug` | `true` registra no log linhas com "morreu" não reconhecidas (padrão `false`) |
| `msaa` | 0, 2, 4 ou 8 (padrão 4) |
| `arm` | `false` esconde o braço (padrão `true`) |
| `effects` | `false` desliga brilho, rastro, partículas e halo (padrão `true`) |
| `sounds` | `false` desliga os sons da Eclipse (padrão `true`) |

Edite com o jogo fechado.

## 6. Build

| Item | Versão |
|---|---|
| Minecraft / Forge | 1.8.9 / 11.15.1.2318 |
| Mapeamentos | MCP stable 22 |
| Java para compilar o mod | 8 (Temurin 1.8.0_514) |
| Java para rodar o Gradle | 17 (Temurin 17.0.21.1) |
| Gradle | 8.8 |
| Plugin | gg.essential.loom 0.10.0.5 |

Com o JDK 17 em `JAVA_HOME` e um JDK 8 instalado, na pasta `mod`:

```powershell
.\gradlew.bat build
```

- Resultado: `mod/build/libs/ButterflyKnife-1.8.9-2.2.2.jar` (100 MB). O arquivo `-dev` não serve para jogar.
- Se o Gradle não achar o JDK 8, informe a pasta: `"-Porg.gradle.java.installations.paths=<pasta do JDK 8>"`.
- O SHA-256 muda a cada compilação, porque o jar guarda data e hora. Para comparar dois jars, compare o conteúdo dos arquivos internos.
- Teste automático no jogo: `.\gradlew.bat jogar "-Pautotest"`. A variável `BK_PARTE` escolhe uma parte: 1 geral, 2 efeitos e sons, 4 imagens das facas novas, 5 luvas, skins, contador e menu, 6 imagens de luvas e contador, 3 FPS. As partes 1, 2 e 4 podem rodar juntas com `"-Ppasta=run2"`, `run4` etc.; a 3 deve rodar sozinha. `BK_LUNAR=2` imita o Lunar. A tarefa `jogar` substitui o `runClient`, que não funciona no Gradle 8.

## 7. Testes, limites e problemas

Esta seção registra a 2.1; os testes da 2.2 estão na seção 9.

### Testado no Minecraft de desenvolvimento
Todas as partes do roteiro terminaram sem falhas na 2.1, usando o modelo original da espada para imitar o pior caso do Lunar:

| Parte | Resultado |
|---|---|
| 1. Geral, com as 4 facas | 23 de 23, em mundo reaproveitado e em mundo novo |
| 2. Efeitos e sons da Eclipse | 25 de 25 |
| 4. Imagens das facas novas | 5 de 5 |
| 3. FPS | 3 de 3 |

O que elas cobrem:
- sacar, parada, inspeção, bloqueio e alternância dos ataques;
- interrupção da inspeção por ataque, bloqueio, troca de item, inventário e chat;
- troca de faca (V nas 4) e de skin, G na Eclipse e gravação das escolhas;
- efeitos encerrados por ataque, bloqueio, menu, troca de item e troca de faca;
- som tocando e parando com a animação, `effects=false` e `sounds=false`;
- recarga com F3+T e terceira pessoa sem erro;
- estado do OpenGL igual antes e depois, sem erros.

**Falha encontrada no caminho:** em uma execução, o jogador não apareceu em terceira pessoa. No mundo de teste já salvo, ele entrou fora da lista de entidades do chunk, antes de qualquer comando, e o Minecraft só desenha quem está nela. O mod não mexe nessa lista. Trocar de chunk corrige; o roteiro agora faz isso e confere se o jogador é desenhado.

### Facas antigas
Comparado com o jar 2.0: modelos, texturas e animações da Butterfly, da Bayonet e do braço são idênticos. No visualizador, 12 de 12 folhas de imagem das duas facas saíram iguais, byte a byte. Essa comparação foi feita antes dos últimos ajustes, que só mexeram na Eclipse e na pega em terceira pessoa das facas com anel.

### Dedos e anel (`check_hand.py`)
- O dedo passa pelo centro do anel com desvio de 0,00 cm em todas as animações, fora o voo da Eclipse.
- Nas poses paradas, nos ataques e no bloqueio, nenhum dedo atravessa o cabo.
- No saque e na inspeção há contatos rápidos de até 0,20 cm (Karambit) e 0,16 cm (Eclipse).

### Conferido por imagem
- As dez skins antigas e todas as animações, no visualizador.
- No jogo, a Karambit e a Eclipse de dia e de noite: parada, inspeção, ataque, bloqueio, frente, lado, costas e inventário. As cinco skins da Karambit foram vistas no jogo só de dia.
- No jogo: noite, caverna, tocha, fogo, água, inventário, frente, lado, costas, agachado e bloqueio.
- O braço fino só foi visto no jogo antes da correção de cor da pele.

### No Lunar
- A 2.1 foi aberta no Lunar Client: as quatro facas carregaram e as trocas de skin foram gravadas.
- Na 2.0 foi confirmado em jogo que a faca aparece e que a espada some.
- O roteiro automático não chegou a verificar nenhuma função ali.

### Desempenho
Medido na 2.1 com um só jogo aberto, na mesma cena, em ordem de ida e volta, com 4 s por medição e duas medições por item. Sem limite de FPS.

| Item | FPS (1ª / 2ª) | Média | Contra a Butterfly | Processador por quadro |
|---|---|---|---|---|
| Butterfly | 749 / 760 | 755 | | 0,137 ms |
| Bayonet | 761 / 767 | 764 | +1,3% | 0,134 ms |
| Karambit | 742 / 747 | 745 | -1,3% | 0,136 ms |
| Eclipse | 749 / 762 | 756 | +0,1% | 0,152 ms |
| Butterfly inspecionando | 761 / 771 | 766 | +1,5% | 0,136 ms |
| Eclipse inspecionando | 711 / 757 | 734 | -2,7% | 0,158 ms |
| Picareta (sem faca) | 707 / 854 | 781 | +3,5% | |

Diferenças de 1% a 3% são menores que a variação entre medições iguais, então as quatro facas empatam. O launcher do Lunar estava aberto em segundo plano, sem jogo. O FPS no Lunar nunca foi medido.

### Não testado
- O FPS no Lunar.
- Os sons, de ouvido: o teste só confirma que tocam e param.
- Shaderpacks do OptiFine.
- Resource packs que mudam a espada (CIT) e packs com facas ou skins novas.
- Teclas físicas no roteiro automático: ele chama as funções direto.
- Outros computadores, placas AMD ou Intel, e o Forge comum fora do ambiente de desenvolvimento.

### Limitações conhecidas
- Exige OpenGL 3.0; sem isso, fica a espada normal.
- O brilho de encantamento não aparece na faca.
- Sem luvas, os dedos são em blocos; a base do polegar foi fechada na 2.2.
- No segundo ataque da bayonet, o antebraço cobre boa parte da lâmina.
- Em terceira pessoa a faca é maior que o real, para ficar visível, e não tem inspeção nem efeitos.
- Na Karambit, a mão cobre quase todo o cabo na pose parada.
- O voo da Eclipse é fantasia, e a mão aberta fica rígida nos giros.
- A luz da Eclipse não ilumina a mão nem o cenário.
- Os outros jogadores continuam com a espada normal.
- As inspeções aproximam o ritmo do CS2, mas não são cópias.
- A UV usa cerca de 55% da textura nas facas antigas, 62% na Karambit e 53% na Eclipse.

## 8. Origem e licenças

**Dentro do jar não há modelo, textura, som ou animação de terceiros.** Malhas, texturas, reflexos, sons e animações foram criados do zero pelos scripts de `arte/` e por keyframes escritos à mão. Nada foi extraído do Counter-Strike nem do Valorant; vídeos e páginas públicas serviram só de referência de ritmo, poses e cores. A Eclipse é inspirada na faca Champions 2021, sem logotipos nem arquivos dela.

O braço lê a skin do jogador durante o jogo; ela não vai no jar.

Ferramentas usadas, não distribuídas com o mod (licenças citadas de conhecimento geral, sem reconferir os textos):

| Ferramenta | Licença |
|---|---|
| Blender 4.2 | GPL |
| Eclipse Temurin (JDK 8 e 17) | GPLv2 com Classpath Exception |
| Gradle 8.8 | Apache 2.0 |
| essential loom / Architectury Loom | MIT |
| Vineflower (só para estudar o jar 1.5) | Apache 2.0 |
| Minecraft Forge | LGPL 2.1 |

O mod usa em tempo de execução bibliotecas que já vêm com o jogo (LWJGL, Gson, Log4j) e não as inclui.

## 9. Novidades da 2.2

### Luvas
- Três modelos (`sport`, `moto`, `wraps`) e quatro cores (`red`, `white`, `black`, `blue`). Malha própria com pesos por osso, então as dobras seguem os dedos. Só em primeira pessoa.
- `gloves/<modelo>/`: `model.obj`, `color.png` (R luminosidade, G e B máscaras de cor, A desgaste), `material.png` (R sombra, G aspereza, B metal, A brilho de tecido) e `normal.png`, em 2048x2048. `gloves/colors.json` define as cores; `gloves/index.json`, a ordem.
- `gloves/fit/<faca>.json` guarda as animações com os dedos reposicionados para a espessura da luva (gerado por `arte/fit_gloves.py`). Sem luva, valem as animações originais.
- Escolha salva em `glove` e `gloveColor`.

### Kill Counter
- `counter/` tem a malha, as texturas e o visor de seis dígitos. `knives/<faca>/counter.json` diz a peça, a posição, a rotação e a escala.
- `core/KillCounter` é lógica pura. Conta quando a linha inteira do chat casa com um padrão do servidor, o autor é o jogador e a vítima levou um golpe de espada dele há no máximo 10 s. Mensagem escrita por outro jogador traz o nome dele na frente e não casa. Nada é enviado ao servidor.
- Padrões: `config/butterflyknife-kills.json`. Totais: `config/butterflyknife-kills.properties`. Opções: tecla ponto.
- O golpe é lido do evento de ataque do Forge, com uma segunda via pelo clique com o alvo na mira.

### Skins novas
- São 13 por faca. As oito novas são em camadas: `skin.json` traz `layer` (`brush`, `wear`, `coat`, `bump`), e o escovado, o desgaste das quinas e a sombra vêm do `detail.png` da faca. Em `color.png`, alfa menor que 1 acende o ponto; `material.png` guarda altura (R), aspereza (G) e metal (B).
- Aço Temperado, Marmorizado, Rosa Fumê e Viúva Negra substituíram Branco Gelo, Rosa Neon, Lava e Camuflagem Digital durante o desenvolvimento, para lembrar mais os acabamentos de faca do CS2. Só o tipo de acabamento serviu de referência; desenhos e nomes são próprios.
- Nas cinco antigas, `"shade": "detail"` indica que a sombra, igual em todas, também vem do `detail.png`.
- Os PNGs antigos foram regravados com arredondamento de até 2 níveis em 255 na cor (`arte/optimize_png.py`).

### Testes da 2.2
- **2.2.2, no `.jar` final:** 95 de 95 no Minecraft de desenvolvimento, imitando o Lunar (geral 23, efeitos e sons 25, FPS 3, facas novas 5, luvas, skins, contador e menu 36, galeria 3). Os testes carregaram o próprio arquivo publicado, sem recompilar.
- **2.2.2:** na 2.2.1 a força do brilho (alfa de `color.png`) tinha sido arredondada para 20 níveis. No escuro, a Roxo Galáxia ficava com manchas de borda dura e a Verde Esmeralda com os veios quebrados. Agora são 255 níveis. A luva esportiva perdeu o selo colorido na ponta da tira do pulso. Conferido no visualizador, nas três facas, de dia e de noite.
- `CounterTest`: 47 de 47, incluindo mensagem forjada, abate de outro jogador, janela de 10 s e arquivo corrompido.
- **2.2.1:** o primeiro abate real no Lunar não contou, porque a mensagem terminava em "PRIMEIRA KILL FINAL!". O padrão agora aceita esse final, "PRIMEIRA KILL!", "foi jogado no void por" e nick com símbolo colado; reconheceu as 466 mensagens de abate reais usadas na conferência. O arquivo de padrões antigo é atualizado sozinho, e um abate seu que não contar deixa o motivo no log.
- Skins antigas e Eclipse comparadas com a 2.1 no visualizador: diferença média de 1 nível em 255; no máximo 186 de 1,8 milhão de pixels passam de 8 níveis.
- Dedos com luva (`check_gloves.py`): na maioria até 0,3 cm de contato; até 0,75 cm em um quadro rápido do saque da Butterfly.
- **FPS:** 2.1 e 2.2.1 medidas com os `.jar` finais, duas vezes cada, em ordem alternada e com um jogo só aberto: cerca de 750 a 790 FPS com as facas, diferença média de no máximo 0,04 ms por quadro. A 2.2.2 com Roxo Galáxia e luvas ficou entre 1,31 e 1,34 ms por quadro. Medido em uma única máquina, com placa NVIDIA.
- No Lunar Client, em partida real, a 2.2.1 foi usada e o Kill Counter contou um abate com espada.
- Não verificado: servidores com outras frases de abate, e as luvas e skins em outras placas de vídeo.
