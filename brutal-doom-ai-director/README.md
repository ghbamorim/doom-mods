# Diretor IA para Brutal Doom

Protótipo em que uma IA gratuita (Groq) faz o papel de **diretor**: decide onde, quando e quais
demônios aparecem, e fala com o jogador pelo **rádio** (HudMessage). Funciona nos mapas normais
do Doom II (MAP01 a MAP32) e numa arena de teste (DIRIA01).
O lado do jogo usa só **ACS e DECORATE**. O diretor roda em Python, fora do jogo.

## Como funciona

```
GZDoom + Brutal Doom                          diretor (Python)
  ACS Log("[DIRETOR] {json}") --> runtime/gzdoom.log --> lê o estado
  alias diretor_poll: exec  <-- runtime/comandos.cfg <-- send_game_command("pukename ...")
```

- **Zonas**: cada mapa tem 4 zonas, cada uma com um MapSpot (TID 7101-7104) criado no início do
  mapa. Nos mapas do Doom II, o build lê o `DOOM2.WAD` e agrupa as posições originais de
  monstros e itens (pontos com chão válido) em 4 zonas, nomeadas do início ao fim do mapa:
  `entrada`, `meio`, `fundo`, `final`. Os monstros originais continuam lá; o diretor soma ondas.
- **Estado** (JSON curto): mapa, zona, vida, munição, kills e monstros vivos. O ACS envia quando o
  jogador muda de zona, e o Python pede (`DIR_Estado`) a cada 10 a 15 s.
- **Resposta da IA**: `{"tatica","spawns":[{"tipo","qtd","zona"}],"radio":"texto"}`. A IA vê as
  últimas 3 ondas e escolhe uma tática (emboscada à frente, cerco por trás, pressão, respiro,
  chefe). É validada contra
  [diretor/regras.json](diretor/regras.json) (monstros, zonas e limites) e vira `DIR_Spawn`
  (`SpawnSpot` no MapSpot da zona) e `DIR_Radio`.
- **Groq com reserva** (formato OpenAI): `openai/gpt-oss-20b` → `qwen/qwen3.8-27b` →
  `openai/gpt-oss-120b` → IA padrão (regras locais). Um erro 429 espera o `Retry-After` se for curto; se não for, pausa
  aquele modelo e passa para o próximo.
- **Fatality**: quando o Brutal Doom inicia uma fatality, todos os monstros num raio de 3072
  ganham `FRIGHTENED` (DECORATE `DiretorMedo`, via `A_RadiusGive`) e fogem do jogador por 8 s.
- **Ver a IA trabalhando**: abaixo do rádio, uma linha cinza mostra quem decidiu e o que mandou,
  por exemplo `(GROQ OPENAI/GPT-OSS-20B) (emboscada) 2 DoomImp em meio`. Para comparar sem IA,
  ponha `DIRETOR_SO_PADRAO=1` no `.env`.

O ViZDoom não carrega o Brutal Doom v21, que exige GZDoom 4. Por isso a ponte usa o próprio
GZDoom e mantém a mesma ideia de `send_game_command`.

## Estrutura

```
src/                     vira aidirector.pk3
  acs/diretor.acs        zonas, spawn, rádio, fuga na fatality
  DECORATE.txt           DiretorPontoZona (MapSpot), DiretorPortal (efeito), medo/coragem
  MAPINFO.txt, LOADACS.txt, CVARINFO.txt
diretor/                 diretor em Python (sem dependências externas)
  regras.json            fonte única: monstros, zonas (TID e limites), tokens de fatality
  ponte.py               ponte com o GZDoom (log + exec)
  provedores.py          cliente Groq (formato OpenAI) com modelos de reserva e 429
  decisao.py             prompt, validação e IA padrão
tools/build.py           gera o mapa DIRIA01, compila o ACS (ACC) e monta o pk3
tools/zonas.py           zonas e pontos de spawn: arena e mapas do DOOM2.WAD
diretor_boot.cfg         alias de polling (carregado pelo launcher)
.env.example             modelo do .env (chave e modelos da Groq)
```

## Requisitos

- A pasta comum `../jogo/` com GZDoom 4.12, `DOOM2.WAD` e `brutalv21.pk3` (veja o README da raiz).
- O **ACC** em `../jogo/tools/acc.exe`, com os `.acs` que vêm junto
  ([releases do ZDoom/acc](https://github.com/ZDoom/acc/releases)).
- Python 3 no PATH.

## Como testar

1. Copie `.env.example` para `.env` e preencha a `GROQ_API_KEY`.
   Sem chave, a IA padrão dirige sozinha.
2. Teste só a IA, sem o jogo: `python -m diretor --teste`. A saída mostra quem respondeu.
3. Abra `Jogar Diretor IA (Brutal Doom).bat` e escolha **1) Doom 2 desde o MAP01** (ou a arena,
   ou outro mapa). Ele recompila o mod, abre a janela "Diretor IA", que mostra o estado recebido
   e as decisões, e inicia o jogo. Ao terminar um mapa, o diretor segue no próximo.
   Em seguida escolha os inimigos originais: **1) Remover** (padrão; só existem os demônios
   do Diretor, então tudo o que aparece foi decisão dele) ou **2) Manter**. A remoção roda
   nos primeiros 5 s de cada mapa (CVar `diretor_limpo`). No MAP07, que só abre a saída
   quando os Mancubus e Aracnotrons morrem, use **Manter**.
4. Avance pelo mapa. Cada troca de zona, e a cada 10–15 s, gera uma decisão: aparecem portais
   verdes onde os demônios nascem, o rádio fala embaixo e o nome da zona aparece no canto.
5. Faça uma fatality (tecla do Brutal Doom num inimigo atordoado). Deve aparecer
   "OS DEMONIOS FOGEM!" e os monstros correm por 8 s.

Para ajustar monstros, zonas ou limites, edite `diretor/regras.json`. O build regenera o ACS.
