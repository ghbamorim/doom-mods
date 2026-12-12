"""
FORTE04 - O Grande Corredor: labirinto, corredor minado e corrida de moto.

1. O labirinto. O jogador começa numa antessala com uma porta trancada (azul). A oeste
   fica um labirinto gerado com semente fixa, com caminhos alternativos (laços),
   arenas a céu aberto, salas escuras e armários de emboscada que se abrem quando o
   jogador passa. A chave azul está na sala mais distante; ao pegá-la, os armários em
   volta dela se abrem.
2. O grande corredor. A porta azul dá num corredor longo, largo e reto. As paredes
   laterais são portas secretas contínuas que escondem galerias cheias de barris, e o
   piso tem plataformas que sobem com mais barris. No fim fica o abrigo de controle:
   três interruptores, a chave amarela, a garagem da moto e uma mureta que se ergue.
3-5. Os interruptores (lógica em ZSCRIPT.zs, classe Forte04Eventos):
   1 abre as galerias, sobe as plataformas e a mureta;
   2 detona o primeiro barril e manda uma onda de explosões do fim ao início do corredor;
   3 abre a garagem da moto.
6. A corrida final: de moto, de volta pelo corredor até a porta amarela da saída, que
   fica no início do corredor.

Mapa (células de 32 unidades; x para leste, y para norte):

    ┌──────── labirinto ────────┐
    │                           ├── antessala ──[porta azul]── vestíbulo ═══ corredor ═══ mureta │ abrigo │ interruptores
    └───────────────────────────┘                 [saída]──[porta amarela]─┘   galerias secretas    [garagem da moto]
"""
import random
from collections import deque

from mapa_grade import Mapa, SKY, S

IMP, DEMON, SPECTRE, KNIGHT = 3001, 3002, 58, 69
HORDA = 30100
BLUE_CARD, YELLOW_CARD = 5, 6
MOTO = 7265                     # moto do Brutal Doom v21
BARRIL = 2035
TECH_LAMP, TORCH_RED, TORCH_BLUE, CANDELABRA, BARREL_FIRE = 85, 46, 44, 35, 70

L = 300                         # o corredor vai de x = 0 até a mureta em x = L (células)
LARGURA = 20                    # largura do corredor (células)
GAL_X0, GAL_X1 = 8, L - 6       # extensão das galerias secretas
ALTURA_PLATAFORMA = 48
ALTURA_MURETA = 40
MURETA_Y1 = LARGURA // 2        # a mureta cobre só a metade sul da largura
DANO_PRIMEIRA, DANO_ONDA = 50, 12  # quem assiste do lado aberto leva ~85 de dano (sobrevive com a vida cheia)

# tags dos setores controlados por script
TAG_SECRETA, TAG_PLATAFORMA, TAG_MURETA, TAG_PORTA_MOTO, TAG_GALERIA = 10, 11, 12, 13, 14
TAG_PORTA_A = 15
TAG_NICHO = {1: 31, 2: 32, 3: 33}
TAG_EMBOSCADA0 = 40

# labirinto
LAB_X0, LAB_Y0 = -86, -12
COLS, ROWS = 14, 10
PASSO, LADO = 5, 4              # cada célula do labirinto: 4x4 células de piso + 1 de parede
ENTRADA = (13, 4)               # célula do labirinto ligada à antessala

FECHADA = 0


def _celula(i, j):
    x = LAB_X0 + PASSO * i
    y = LAB_Y0 + PASSO * j
    return x, y


def _centro(i, j):
    x, y = _celula(i, j)
    return x + LADO // 2, y + LADO // 2


def gerar_labirinto(semente=4):
    """Labirinto perfeito (DFS) + laços extras. Devolve o conjunto de ligações abertas."""
    rng = random.Random(semente)
    abertas = set()
    visto = {ENTRADA}
    pilha = [ENTRADA]
    while pilha:
        i, j = pilha[-1]
        viz = [(i + di, j + dj) for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1))
               if 0 <= i + di < COLS and 0 <= j + dj < ROWS and (i + di, j + dj) not in visto]
        if not viz:
            pilha.pop()
            continue
        n = rng.choice(viz)
        abertas.add(frozenset(((i, j), n)))
        visto.add(n)
        pilha.append(n)
    # caminhos alternativos: abre algumas paredes a mais
    for i in range(COLS):
        for j in range(ROWS):
            for n in ((i + 1, j), (i, j + 1)):
                if n[0] < COLS and n[1] < ROWS and rng.random() < 0.13:
                    abertas.add(frozenset(((i, j), n)))
    return rng, abertas


def _vizinhos(c, abertas):
    i, j = c
    for n in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
        if frozenset((c, n)) in abertas:
            yield n


def _bfs(origem, abertas):
    dist = {origem: 0}
    fila = deque([origem])
    while fila:
        c = fila.popleft()
        for n in _vizinhos(c, abertas):
            if n not in dist:
                dist[n] = dist[c] + 1
                fila.append(n)
    return dist


def criar():
    m = Mapa("FORTE04")
    m.setores = {
        # nome:        floor, ceil, chão,       teto,       parede,     luz
        "inicio":     (0, 128, "FLOOR4_8", "CEIL3_5",  "STONE2",   160),
        "portaA":     (0, FECHADA, "FLAT20", "FLAT20",  "DOORBLU",  160),
        "vestibulo":  (0, 128, "FLOOR4_8", "CEIL3_5",  "STONE2",   176),
        "portaSaida": (0, FECHADA, "FLAT20", "FLAT20",  "DOORYEL",  176),
        "saida":      (0, 128, "FLOOR7_2", "CEIL5_2",  "BIGBRIK2", 208),
        "corredor":   (0, 320, "RROCK09",  SKY,        "STONE2",   176),
        "secreta":    (0, FECHADA, "RROCK09", "RROCK09", "STONE2",  176),
        "galeria":    (0, 160, "FLOOR0_1", "CEIL3_5",  "METAL",      0),
        "plataforma": (0, 320, "FLAT23",   SKY,        "STONE2",   176),
        "mureta":     (0, 128, "FLOOR4_8", "CEIL3_5",  "SUPPORT3", 192),
        "abrigo":     (0, 128, "FLAT14",   "CEIL3_5",  "TEKWALL1", 192),
        "nicho1":     (0, 128, "FLAT14",   "CEIL3_5",  "TEKWALL1", 224),
        "nicho2":     (0, 128, "FLAT14",   "CEIL3_5",  "TEKWALL1",  72),
        "nicho3":     (0, 128, "FLAT14",   "CEIL3_5",  "TEKWALL1",  72),
        "portaMoto":  (0, FECHADA, "FLAT20", "FLAT20",  "DOORTRAK", 192),
        "garagem":    (0, 128, "FLOOR4_8", "CEIL3_5",  "BROWN1",   176),
        "lab":        (0, 128, "RROCK19",  "CEIL5_2",  "ROCK3",    112),
        "labEscuro":  (0, 128, "RROCK19",  "CEIL5_2",  "ROCK3",     72),
        "arena":      (0, 256, "DEM1_5",   SKY,        "GSTVINE1", 160),
        "salaChave":  (0, 192, "FLAT14",   "CEIL5_2",  "COMPBLUE", 176),
    }
    m.portas = {"portaA": "BIGDOOR2", "portaSaida": "BIGDOOR7", "portaMoto": "BIGDOOR4",
                "secreta": "STONE2"}
    m.riser = {"plataforma": "METAL", "mureta": "SUPPORT3"}
    m.tags = {"secreta": TAG_SECRETA, "plataforma": TAG_PLATAFORMA, "mureta": TAG_MURETA,
              "portaMoto": TAG_PORTA_MOTO, "galeria": TAG_GALERIA, "portaA": TAG_PORTA_A,
              "nicho1": TAG_NICHO[1], "nicho2": TAG_NICHO[2], "nicho3": TAG_NICHO[3]}
    TRANCA = {"portaA": 130, "portaSaida": 131}   # qualquer chave azul / qualquer amarela

    # ------------------------------------------------------------------
    # Antessala, porta azul, vestíbulo e saída (início do corredor)
    # ------------------------------------------------------------------
    m.rect(-12, 8, -1, 20, "inicio")
    m.rect(-1, 12, 0, 16, "portaA")
    m.rect(0, 0, 4, LARGURA, "vestibulo")
    m.rect(-1, 2, 0, 6, "portaSaida")
    m.rect(-6, 2, -1, 6, "saida")

    # ------------------------------------------------------------------
    # O grande corredor, galerias secretas e plataformas
    # ------------------------------------------------------------------
    m.rect(4, 0, L, LARGURA, "corredor")
    m.rect(GAL_X0, LARGURA, GAL_X1, LARGURA + 1, "secreta")     # parede norte (porta secreta)
    m.rect(GAL_X0, LARGURA + 1, GAL_X1, LARGURA + 4, "galeria")
    m.rect(GAL_X0, -1, GAL_X1, 0, "secreta")                     # parede sul
    m.rect(GAL_X0, -4, GAL_X1, -1, "galeria")
    plataformas = []
    for x in range(14, L - 12, 9):
        for y in (3, 15):
            m.rect(x, y, x + 2, y + 2, "plataforma")
            plataformas.append((x + 1, y + 1))                    # centro (em células)

    # ------------------------------------------------------------------
    # Mureta, abrigo de controle, nichos dos interruptores e garagem
    # ------------------------------------------------------------------
    # a mureta cobre metade da largura: atrás dela, proteção; do lado norte, vista livre
    m.rect(L, 0, L + 1, MURETA_Y1, "mureta")
    m.rect(L, MURETA_Y1, L + 1, LARGURA, "abrigo")
    m.rect(L + 1, 0, L + 14, LARGURA, "abrigo")
    for n, y in ((1, 1), (2, 4), (3, 7)):                         # interruptores do lado protegido
        m.rect(L + 14, y, L + 15, y + 2, f"nicho{n}")
    m.rect(L + 5, -1, L + 9, 0, "portaMoto")
    m.rect(L + 4, -7, L + 10, -1, "garagem")

    # ------------------------------------------------------------------
    # Labirinto
    # ------------------------------------------------------------------
    rng, abertas = gerar_labirinto()
    dist = _bfs(ENTRADA, abertas)
    longe = max(dist, key=lambda c: dist[c])
    # sala da chave: bloco 2x2 que contém a célula mais distante
    ki = min(max(longe[0], 0), COLS - 2)
    kj = min(max(longe[1], 0), ROWS - 2)
    bloco_chave = {(ki, kj), (ki + 1, kj), (ki, kj + 1), (ki + 1, kj + 1)}
    # arenas: blocos 2x2 a céu aberto, espalhados
    arenas = []
    for (ai, aj) in ((3, 1), (7, 6), (10, 1), (2, 6)):
        b = {(ai, aj), (ai + 1, aj), (ai, aj + 1), (ai + 1, aj + 1)}
        if b & bloco_chave or ENTRADA in b:
            continue
        arenas.append(b)
    for b in [bloco_chave] + arenas:
        for c in b:
            for n in b:
                if abs(c[0] - n[0]) + abs(c[1] - n[1]) == 1:
                    abertas.add(frozenset((c, n)))
    dist = _bfs(ENTRADA, abertas)
    maxd = max(dist.values())

    # armários de emboscada: becos sem saída longe da entrada viram salas escuras
    # com uma porta secreta na passagem
    grau = {(i, j): len(list(_vizinhos((i, j), abertas))) for i in range(COLS) for j in range(ROWS)}
    especiais = set().union(bloco_chave, *arenas) | {ENTRADA}
    becos = sorted((c for c, g in grau.items() if g == 1 and c not in especiais and dist.get(c, 0) >= 3),
                   key=lambda c: -dist[c])
    # os dois becos mais próximos da sala da chave abrem quando a chave é pega
    perto_chave = sorted(becos, key=lambda c: abs(c[0] - ki) + abs(c[1] - kj))[:2]
    escolhidos = perto_chave + [c for c in becos if c not in perto_chave][:7]
    emboscadas = []          # (célula, vizinho, tag, abre_com_chave)
    for n, c in enumerate(escolhidos):
        viz = next(_vizinhos(c, abertas))
        emboscadas.append((c, viz, TAG_EMBOSCADA0 + n, c in perto_chave))

    # desenho do labirinto
    armarios = {c for (c, _, _, _) in emboscadas}
    for i in range(COLS):
        for j in range(ROWS):
            x, y = _celula(i, j)
            if (i, j) in bloco_chave:
                chave = "salaChave"
            elif any((i, j) in b for b in arenas):
                chave = "arena"
            elif (i, j) in armarios or dist.get((i, j), 0) % 7 == 6:
                chave = "labEscuro"
            else:
                chave = "lab"
            m.rect(x, y, x + LADO, y + LADO, chave)
    portas_emb = {}
    for (c, viz, tag, _) in emboscadas:
        portas_emb[frozenset((c, viz))] = tag
    for par in abertas:
        (a, b) = sorted(par)
        xa, ya = _celula(*a)
        if a[0] != b[0]:      # ligação leste-oeste
            r = (xa + LADO, ya, xa + PASSO, ya + LADO)
        else:                 # ligação norte-sul
            r = (xa, ya + LADO, xa + LADO, ya + PASSO)
        chave = m.grid.get((r[0] - 1, r[1])) if a[0] != b[0] else m.grid.get((r[0], r[1] - 1))
        if par in portas_emb:
            nome = f"embosc{portas_emb[par]}"
            m.setores[nome] = (0, FECHADA, "RROCK19", "RROCK19", "ROCK3", 112)
            m.portas[nome] = "ROCK3"              # porta secreta: parece parede
            m.tags[nome] = portas_emb[par]
            chave = nome
        elif chave is None:
            chave = "lab"
        m.rect(*r, chave)
    # pilares no meio dos blocos 2x2 (sala da chave e arenas ficam abertas)
    for b in [bloco_chave] + arenas:
        i0 = min(c[0] for c in b)
        j0 = min(c[1] for c in b)
        x, y = _celula(i0, j0)
        nome = "salaChave" if b is bloco_chave else "arena"
        m.rect(x + LADO, y + LADO, x + PASSO, y + PASSO, nome)
    # passagem da entrada do labirinto até a antessala
    ex, ey = _celula(*ENTRADA)
    m.rect(ex + LADO, ey, -12, ey + LADO, "lab")

    # ------------------------------------------------------------------
    # Coisas
    # ------------------------------------------------------------------
    m.thing(-4, 14, 1, 180)                    # jogador, de frente para o labirinto
    kx, ky = _celula(ki, kj)
    m.thing(kx + 4, ky + 4, BLUE_CARD)         # chave azul no centro da sala da chave
    m.thing(L + 7, 10, YELLOW_CARD)            # chave amarela no abrigo
    m.thing(L + 7, -4, MOTO, 90)               # moto na garagem, de frente para a porta

    mons = []
    # labirinto: monstros esparsos nas células, grupos nas arenas e na sala da chave
    for i in range(COLS):
        for j in range(ROWS):
            c = (i, j)
            if c in especiais or c in armarios or dist.get(c, 0) < 2:
                continue
            if rng.random() < 0.42:
                cx, cy = _centro(i, j)
                tipo = SPECTRE if dist[c] % 7 == 6 else (DEMON if rng.random() < 0.18 else IMP)
                mons.append((cx - 1, cy, tipo))
                if rng.random() < 0.35:
                    mons.append((cx + 1, cy + 1, IMP))
    for b in arenas:
        i0 = min(c[0] for c in b)
        j0 = min(c[1] for c in b)
        x, y = _celula(i0, j0)
        for (dx, dy, t) in ((1, 1, IMP), (7, 1, IMP), (1, 7, IMP), (7, 7, IMP), (4, 2, DEMON), (4, 6, IMP), (2, 4, IMP)):
            mons.append((x + dx, y + dy, t))
    for (dx, dy, t) in ((1, 1, IMP), (7, 1, IMP), (1, 7, IMP), (7, 7, IMP), (4, 1, KNIGHT)):
        mons.append((kx + dx, ky + dy, t))
    # armários de emboscada
    for (c, _, _, com_chave) in emboscadas:
        x, y = _celula(*c)
        grupo = [(1, 1, IMP), (2, 2, IMP), (1, 2, DEMON if com_chave else IMP)]
        if com_chave:
            grupo.append((2, 1, IMP))
        for (dx, dy, t) in grupo:
            mons.append((x + dx, y + dy, t))
    # labirinto com 20% menos inimigos: tira um de cada cinco
    mons = [mn for n, mn in enumerate(mons) if n % 5 != 4]
    # corredor: grupos espalhados pelas três faixas centrais (as plataformas ficam fora)
    corr = []
    for x in range(20, L - 10, 12):
        for k, y in enumerate((8, 10, 12)):
            if (x // 12 + k) % 2 == 0:
                corr.append((x + k, y, DEMON if (x // 12 + k) % 9 == 0 else IMP))
    # +50% no corredor: mais inimigos entre os grupos, nas faixas 7 e 13
    extras = [(x + 6, 7 if (x // 12) % 2 else 13, DEMON if (x // 12) % 5 == 0 else IMP)
              for x in range(20, L - 10, 12)]
    n_extra = (len(corr) + 1) // 2
    passo = len(extras) / n_extra
    corr += [extras[int(i * passo)] for i in range(n_extra)]
    mons += corr
    for (x, y, t) in mons:
        assert (x, y) in m.grid, f"monstro fora do mapa em {(x, y)}"
        m.thing(x, y, t, 0)

    # barris nas galerias: duas fileiras, um barril a cada 3 células (corrente contínua)
    barris = 0
    for x in range(GAL_X0, GAL_X1, 3):
        for y in (LARGURA + 1, LARGURA + 2, -2, -3):
            m.thing(x, y, BARRIL)
            barris += 1

    # pontos de horda: arg0 = progresso 0..100 (labirinto até 40, corredor de 45 a 95)
    hordas = []
    for c, d in dist.items():
        if c in armarios or c in bloco_chave or d < 2 or (c[0] + c[1]) % 3:
            continue
        cx, cy = _centro(*c)
        hordas.append((cx, cy, int(40 * d / maxd)))
    for x in range(12, L - 8, 20):
        for y in (1, LARGURA - 2):
            hordas.append((x, y, 45 + 50 * x // L))
    for (x, y, prog) in hordas:
        assert (x, y) in m.grid, f"ponto de horda fora do mapa em {(x, y)}"
        m.thing(x, y, HORDA, 0, args=(prog,))

    # decoração
    for (x, y) in ((-11, 9), (-11, 19), (-2, 9), (-2, 19)):
        m.thing(x, y, TORCH_BLUE)
    for (x, y) in ((1, 1), (1, LARGURA - 2), (3, 1), (3, LARGURA - 2)):
        m.thing(x, y, TECH_LAMP)
    for (x, y) in ((-5, 3), (-5, 4)):
        m.thing(x, y, TORCH_RED)
    for x in range(10, L - 4, 24):
        for y in (0, LARGURA - 1):
            m.thing(x, y, TECH_LAMP)
    for (x, y) in ((L + 2, 1), (L + 2, LARGURA - 3), (L + 12, 1), (L + 12, LARGURA - 2), (L + 5, -6), (L + 8, -6)):
        m.thing(x, y, TECH_LAMP)
    for b in arenas:
        i0 = min(c[0] for c in b)
        j0 = min(c[1] for c in b)
        x, y = _celula(i0, j0)
        for (dx, dy) in ((0, 0), (8, 0), (0, 8), (8, 8)):
            m.thing(x + dx, y + dy, BARREL_FIRE)
    for (dx, dy) in ((0, 0), (8, 0), (0, 8), (8, 8)):
        m.thing(kx + dx, ky + dy, CANDELABRA)

    # ------------------------------------------------------------------
    # Linhas especiais
    # ------------------------------------------------------------------
    x_fundo = L + 15
    TEX_BOTAO = {"nicho1": "SW1METAL", "nicho2": "SW1COMP", "nicho3": "SW1TEK"}

    def especial(p0, p1, f, b):
        if {f, b} == {"portaSaida", "saida"}:
            return {"special": 243, "playercross": True}            # Exit_Normal ao passar pela porta
        if b in TRANCA and f in ("inicio", "vestibulo"):
            return {"special": 13, "arg0": 0, "arg1": 32, "arg2": 0, "arg3": TRANCA[b],
                    "playeruse": True, "playerpush": True, "repeatspecial": True}
        if b is None and f in TEX_BOTAO and p0[0] == p1[0] == x_fundo:
            # interruptor: a lógica fica no ZScript (Forte04Eventos intercepta a ativação)
            n = int(f[-1])
            return {"texturemiddle": TEX_BOTAO[f], "special": 80, "arg0": 900 + n,
                    "playeruse": True, "repeatspecial": True}
        return None

    m.especial_linha = especial

    m.dados = {
        "plataformas": plataformas, "emboscadas": emboscadas, "barris": barris,
        "chave": (kx + 4, ky + 4), "monstros": len(mons), "corredor": len(corr),
    }
    return m


def dados_zscript(m):
    """Constantes do mapa para o ZScript (incluídas no pk3 como forte04_dados.zs)."""
    d = m.dados
    px = ", ".join(f"{(x * S):.0f}" for x, _ in d["plataformas"])
    py = ", ".join(f"{(y * S):.0f}" for _, y in d["plataformas"])
    emb = d["emboscadas"]
    etag = ", ".join(str(t) for (_, _, t, _) in emb)
    # ponto de disparo: centro da célula vizinha ao armário (por onde o jogador passa)
    ex = ", ".join(f"{(_centro(*v)[0] * S + S / 2):.0f}" for (_, v, _, _) in emb)
    ey = ", ".join(f"{(_centro(*v)[1] * S + S / 2):.0f}" for (_, v, _, _) in emb)
    ech = ", ".join("1" if k else "0" for (_, _, _, k) in emb)
    # 10 imps isolados para a corrida final, espalhados pelo corredor
    imps = [(30 + 26 * i, 6 if i % 2 else 14) for i in range(10)]
    ix = ", ".join(f"{(x * S + S / 2):.0f}" for x, _ in imps)
    iy = ", ".join(f"{(y * S + S / 2):.0f}" for _, y in imps)
    return f"""// Gerado por forte04.py: não edite à mão.
class Forte04Dados
{{
	const CORR_X0 = {0 * S};            // início do corredor (vestíbulo)
	const CORR_X1 = {L * S};          // mureta: daqui para leste é o abrigo
	const CORR_Y0 = {-4 * S};          // borda sul das galerias
	const CORR_Y1 = {(LARGURA + 4) * S};           // borda norte das galerias
	const TAG_SECRETA = {TAG_SECRETA};
	const TAG_PLATAFORMA = {TAG_PLATAFORMA};
	const TAG_MURETA = {TAG_MURETA};
	const TAG_PORTA_MOTO = {TAG_PORTA_MOTO};
	const TAG_GALERIA = {TAG_GALERIA};
	const TAG_PORTA_A = {TAG_PORTA_A};
	const TAG_NICHO1 = {TAG_NICHO[1]};
	const TAG_NICHO2 = {TAG_NICHO[2]};
	const TAG_NICHO3 = {TAG_NICHO[3]};
	const ALTURA_PLATAFORMA = {ALTURA_PLATAFORMA};
	const ALTURA_MURETA = {ALTURA_MURETA};
	const MURETA_Y1 = {MURETA_Y1 * S};          // ao sul disto, atrás da mureta, o jogador está protegido
	const DANO_PRIMEIRA = {DANO_PRIMEIRA};
	const DANO_ONDA = {DANO_ONDA};
	static const double PLAT_X[] = {{ {px} }};
	static const double PLAT_Y[] = {{ {py} }};
	static const int EMB_TAG[] = {{ {etag} }};
	static const double EMB_X[] = {{ {ex} }};
	static const double EMB_Y[] = {{ {ey} }};
	static const int EMB_CHAVE[] = {{ {ech} }};
	static const double IMP_X[] = {{ {ix} }};
	static const double IMP_Y[] = {{ {iy} }};
}}
"""
