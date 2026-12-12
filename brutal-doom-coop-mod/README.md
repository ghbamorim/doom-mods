# Coop Finder — localização de aliados para Brutal Doom (coop no GZDoom)

Mod em ZScript para jogar **Brutal Doom v21** em cooperativo (2 a 8 jogadores) no **GZDoom 4.12**:

| Tecla | Ação |
|---|---|
| **L** | Localizar aliados: marcadores por 6 s através das paredes, com nome e distância em metros; aliado fora da tela vira seta na borda; aliado morto em cinza |
| **B** | Chamar aliados: por 5 s você aparece piscando na tela de todos, com aviso "Fulano está chamando!" e som |
| **Y** | (morto) Renascer ao lado do aliado vivo mais próximo |

Além disso, **as chaves são compartilhadas**: quando um jogador pega uma chave, todos recebem,
e quem morre e renasce recebe as chaves de volta (opção do anfitrião `coopfind_sharekeys`, ligada por padrão).

Os comandos passam por `netevent`, então a partida não dessincroniza. As teclas ficam
configuráveis em *Opções > Customize Controls > Coop Finder* e em *Opções > Coop Finder (aliados)*.
As teclas padrão não conflitam com as do Brutal Doom (Q, R, F, G, H, V, N, J, K, X, O).

## Estrutura

```
src/                  código do mod (vira coopfinder.pk3)
  zscript.zs          EventHandler: rede, respawn e desenho na tela
  mapinfo.txt         AddEventHandlers (não substitui nada do Brutal Doom)
  keyconf.txt         aliases + seção de teclas
  menudef.txt         submenu em Opções
  cvarinfo.txt        opções (coopfind_*)
  sndinfo.txt, sounds/
tools/build.py        empacota src/ em coopfinder.pk3 (nesta pasta)
tools/gerar_sons.py   gera os sons (src/sounds)
Brutal Doom Coop.bat  menu: hospedar / entrar / teste local / sozinho
LEIAME.txt            manual do jogador (também vai dentro do pk3)
../jogo/              pasta comum do jogo, ao lado dos mods (NÃO versionada)
```

## A pasta comum `jogo/`

Por questões legais, o repositório **não** inclui o Doom II, o Brutal Doom nem o GZDoom.
O jogo fica na pasta `jogo/` da raiz do repositório, ao lado de `brutal-doom-coop-mod/`
e dos outros mods, e é usada por todos eles. Coloque em `jogo/`:

- **GZDoom 4.12** completo (exe, dlls e pk3s): <https://zdoom.org/downloads>
- **DOOM2.WAD**: sua cópia do Doom II (Steam/GOG)
- **brutalv21.pk3**: Brutal Doom v21 (ModDB)

Depois gere o mod (requer Python 3):

```
python tools/build.py
```

e abra `Brutal Doom Coop.bat` (ele também recompila o mod se o Python estiver instalado). Ordem de carga: `-iwad DOOM2.WAD -file brutalv21.pk3 coopfinder.pk3`
(o Coop Finder sempre **depois** do Brutal Doom).

## Jogando em rede

- Anfitrião: `gzdoom -iwad DOOM2.WAD -file brutalv21.pk3 coopfinder.pk3 -host 2 -netmode 1 -warp 01`
- Outros: `gzdoom -iwad DOOM2.WAD -file brutalv21.pk3 coopfinder.pk3 -join IP_DO_ANFITRIAO`
- Porta UDP 5029. Todos precisam dos mesmos arquivos e da mesma versão do GZDoom.
- Teste num PC só: opção 3 do `.bat` (uma janela com `-host 2`, outra com `-join 127.0.0.1`).

Detalhes em [LEIAME.txt](LEIAME.txt).
