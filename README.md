# Doom Mods

Mods para GZDoom / Brutal Doom.

| Pasta | O que é |
|---|---|
| [brutal-doom-coop-mod](brutal-doom-coop-mod/) | Coop Finder: localizar e chamar aliados, renascer perto deles e chaves compartilhadas no coop (2 a 8 jogadores). |
| [brutal-doom-stress-mode](brutal-doom-stress-mode/) | Modo estresse e mapas da Fortaleza (FORTE01, FORTE02) para Brutal Doom. |
| [brutal-doom-ai-director](brutal-doom-ai-director/) | Diretor IA: uma IA gratuita (Groq) decide os spawns de demônios e fala pelo rádio. |

Cada pasta tem o próprio README com instruções.

## A pasta `jogo/`

Todos os mods usam o mesmo jogo, numa pasta só, no mesmo nível dos mods:

```
doom-mods/
  jogo/                      GZDoom, DOOM2.WAD, brutalv21.pk3 (não vai para o git)
  brutal-doom-coop-mod/      Brutal Doom Coop.bat, coopfinder.pk3 gerado aqui
  brutal-doom-stress-mode/   Jogar *.bat, fortaleza.pk3 gerado aqui
  brutal-doom-ai-director/   Jogar Diretor IA (Brutal Doom).bat, aidirector.pk3 gerado aqui
```

Os launchers (`.bat`) de cada mod abrem o `jogo/gzdoom.exe` e carregam o
`.pk3` do próprio mod. WADs, o Brutal Doom e o motor do GZDoom não estão no
repositório (direitos autorais): veja em
[jogo/COLOQUE_OS_ARQUIVOS_AQUI.txt](jogo/COLOQUE_OS_ARQUIVOS_AQUI.txt) o que
colocar lá.

O histórico dos repositórios originais
([brutal-doom-coop-mod](https://github.com/ghbamorim/brutal-doom-coop-mod) e
[doom-overkill](https://github.com/ghbamorim/doom-overkill)) foi preservado.
