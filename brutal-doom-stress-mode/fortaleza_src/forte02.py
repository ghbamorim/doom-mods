"""
FORTE02 - A Estrada: os veículos estão trancados na garagem do início.

O jogador segue a pé (pacifista) para o norte até uma bifurcação: a oeste fica a
chave azul (moto), a leste a chave vermelha (tanque). Com uma chave ou as duas, ele
volta até o pátio inicial, abre a garagem e pega um veículo do Brutal Doom.

A porta da saída fica ao lado das garagens, mas é trancada pela chave amarela, que
está no fim da estrada (leste). Então ele percorre a estrada toda atropelando os
monstros, pega a chave amarela e volta pela estrada até a porta.

Mapa (células de 32 unidades; x para leste, y para norte):

    salaA ── trilha ── cruz ── trilha ── salaV          (chaves)
                         │
                      claustro
                         │
    praça ─── trilha ────┘
      │
    pátio (início)
    [porta azul] [porta vermelha]
         [garagem moto] [garagem tanque]
    [saída]═[porta amarela]═══════ estrada (3x mais longa) ═══════ fim (chave amarela)
"""
from mapa_grade import Mapa, SKY

IMP, DEMON, KNIGHT, SPECTRE = 3001, 3002, 69, 58
HORDA = 30100
BLUE_CARD, RED_CARD, YELLOW_CARD = 5, 13, 6
TANQUE, MOTO = 7261, 7265        # veículos do Brutal Doom v21
TORCH_BLUE, TORCH_RED, TECH_LAMP, CANDELABRA, BARREL_FIRE = 44, 46, 85, 35, 70

FECHADA = 0  # porta fechada: teto = chão
FIM = 580    # célula x onde a estrada termina (os veículos ficam em x = 4..15)


def criar():
    m = Mapa("FORTE02")
    m.setores = {
        # nome:       floor, ceil, chão,       teto,      parede,     luz
        "patio":     (0, 256, "RROCK19",  SKY,       "STONE6",   192),
        "portaA":    (0, FECHADA, "FLAT20", "FLAT20", "DOORBLU",  160),
        "portaV":    (0, FECHADA, "FLAT20", "FLAT20", "DOORRED",  160),
        "garagem":   (0, 192, "FLOOR4_8", "CEIL3_5", "BROWN1",   176),
        "estrada":   (0, 320, "RROCK09",  SKY,       "STONE7",   200),
        "acost":     (0, 160, "MFLR8_1",  "CEIL5_2", "STONE6",   128),
        "fim":       (0, 320, "FLOOR7_2", SKY,       "BIGBRIK2", 224),
        "soleira":   (0, 128, "FLOOR7_2", "CEIL5_2", "BIGBRIK2", 192),   # recuo da porta final
        "portaFim":  (0, FECHADA, "FLAT20", "FLAT20", "DOORYEL", 192),
        "saida":     (0, 128, "FLOOR7_2", "CEIL5_2", "BIGBRIK2", 224),
        "trilha":    (0, 144, "MFLR8_3",  "CEIL5_2", "GSTONE2",  112),
        "praca":     (0, 288, "RROCK16",  SKY,       "STONE7",   176),
        "claustro":  (0, 256, "FLOOR7_2", "CEIL5_2", "MARBLE1",  144),
        "nicho":     (0, 128, "DEM1_5",   "CEIL5_2", "GSTVINE1",  96),
        "cruz":      (0, 224, "DEM1_5",   "CEIL5_2", "MARBLE3",  144),
        "salaA":     (0, 224, "FLAT14",   "CEIL5_2", "COMPBLUE", 160),
        "salaV":     (0, 224, "FLAT5_3",  "CEIL5_2", "REDWALL",  160),
    }
    m.portas = {"portaA": "BIGDOOR2", "portaV": "BIGDOOR2", "portaFim": "BIGDOOR7"}
    # 130 = qualquer chave azul, 129 = qualquer vermelha, 131 = qualquer amarela
    TRANCA = {"portaA": 130, "portaV": 129, "portaFim": 131}

    # --- Estrada (quase reta, uma curva suave no meio) e acostamentos ---
    m.rect(0, 4, 90, 16, "estrada")
    m.rect(84, 8, FIM, 20, "estrada")
    for x in (30, 50, 70):
        m.rect(x, 1, x + 4, 4, "acost")
    for x in (40, 60):
        m.rect(x, 16, x + 4, 19, "acost")
    ACOST_SUL = list(range(110, FIM - 15, 30))
    ACOST_NORTE = list(range(100, FIM - 10, 30))
    for x in ACOST_SUL:
        m.rect(x, 5, x + 4, 8, "acost")
    for x in ACOST_NORTE:
        m.rect(x, 20, x + 4, 23, "acost")
    # Fim da estrada: pátio sem saída onde fica a chave amarela.
    m.rect(FIM, 8, FIM + 6, 20, "fim")
    # Porta da saída, na ponta oeste da estrada, ao lado das garagens: trancada pela
    # chave amarela. Abre com USAR ou só de encostar (o tanque não precisa parar).
    # Recuo e porta largos: o tanque (raio 64) passa. Cruzar a porta aberta termina o estágio.
    m.rect(-3, 5, 0, 15, "soleira")
    m.rect(-4, 6, -3, 14, "portaFim")
    m.rect(-8, 6, -4, 14, "saida")

    # --- Garagens (abertas para a estrada) e portas de chave ---
    m.rect(0, 16, 9, 27, "garagem")      # moto
    m.rect(11, 16, 20, 27, "garagem")    # tanque
    m.rect(2, 27, 8, 28, "portaA")
    m.rect(12, 27, 18, 28, "portaV")

    # --- Caminho a pé ---
    m.rect(0, 28, 20, 48, "patio")
    m.rect(8, 48, 12, 60, "trilha")
    m.rect(0, 60, 28, 84, "praca")
    for (px, py) in [(6, 66), (6, 76), (14, 71), (20, 66), (20, 76)]:
        m.rect(px, py, px + 2, py + 2, None)
    m.rect(28, 70, 50, 74, "trilha")
    m.rect(50, 62, 78, 92, "claustro")
    for px in (55, 63, 71):
        for py in (68, 77, 86):
            m.rect(px, py, px + 2, py + 2, None)
    for (x0, y0, x1, y1) in [(52, 92, 56, 95), (72, 92, 76, 95), (54, 59, 58, 62), (66, 59, 70, 62), (78, 66, 81, 70)]:
        m.rect(x0, y0, x1, y1, "nicho")
    m.rect(62, 92, 66, 112, "trilha")
    m.rect(56, 112, 72, 124, "cruz")
    m.rect(30, 116, 56, 120, "trilha")
    m.rect(16, 108, 30, 128, "salaA")
    m.rect(72, 116, 100, 120, "trilha")
    m.rect(100, 108, 114, 128, "salaV")

    # --- Coisas ---
    m.thing(10, 32, 1, 90)                 # jogador, olhando para o norte
    m.thing(4, 21, MOTO, 270)              # moto, de frente para a estrada
    m.thing(15, 21, TANQUE, 270)           # tanque
    m.thing(22, 118, BLUE_CARD)
    m.thing(107, 118, RED_CARD)
    m.thing(FIM + 3, 14, YELLOW_CARD)      # chave da porta da saída, no fim da estrada

    mons = []
    mons += [(3, 44, IMP), (16, 44, IMP), (4, 36, IMP), (17, 38, IMP)]                       # pátio
    mons += [(10, 52, IMP), (10, 57, IMP)]                                                   # trilha
    mons += [(3, 63, IMP), (12, 63, IMP), (24, 62, IMP), (3, 72, IMP), (10, 69, IMP), (17, 74, IMP),
             (25, 71, IMP), (3, 81, IMP), (11, 80, IMP), (24, 81, IMP), (10, 75, DEMON), (24, 68, DEMON),
             (16, 80, DEMON)]                                                                # praça
    mons += [(33, 72, IMP), (38, 71, IMP), (43, 72, IMP), (47, 71, IMP)]                     # corredor
    mons += [(52, 64, IMP), (59, 64, IMP), (67, 65, IMP), (75, 64, IMP), (52, 74, IMP), (60, 73, IMP),
             (68, 72, IMP), (75, 74, IMP), (53, 83, IMP), (60, 82, IMP), (68, 82, IMP), (75, 83, IMP),
             (58, 89, IMP), (70, 89, IMP), (56, 60, IMP), (68, 60, IMP), (79, 68, IMP),
             (59, 77, DEMON), (67, 78, DEMON), (59, 70, DEMON), (66, 89, DEMON)]               # claustro
    mons += [(64, 97, IMP), (64, 103, IMP), (64, 108, IMP)]                                  # trilha norte
    mons += [(58, 114, IMP), (70, 114, IMP), (58, 122, IMP), (70, 122, IMP), (62, 118, IMP), (66, 118, IMP),
             (60, 120, DEMON), (68, 116, DEMON)]                                             # bifurcação
    mons += [(50, 118, IMP), (44, 117, IMP), (38, 118, IMP), (33, 117, IMP)]                 # ramal oeste
    mons += [(18, 110, IMP), (27, 110, IMP), (18, 126, IMP), (27, 126, IMP), (20, 118, IMP), (26, 116, IMP),
             (24, 122, KNIGHT)]                                                              # sala azul
    mons += [(77, 118, IMP), (83, 117, IMP), (89, 118, IMP), (95, 117, IMP)]                 # ramal leste
    mons += [(102, 110, IMP), (111, 110, IMP), (102, 126, IMP), (111, 126, IMP), (104, 118, IMP), (110, 120, IMP),
             (108, 114, KNIGHT)]                                                             # sala vermelha
    # estrada: fileiras de demônios para atropelar
    for x in range(24, FIM - 3, 6):
        faixas = (6, 10, 14) if x < 86 else (10, 14, 18)
        for i, y in enumerate(faixas):
            mons.append((x, y, DEMON if (x // 6 + i) % 7 == 0 else IMP))
    for (x, y, t) in mons:
        m.thing(x, y, t, 180)

    # Pontos de horda: arg0 = progresso (0..100) ao longo do estágio
    hordas = [
        (2, 46, 5), (18, 46, 5),
        (2, 82, 15), (26, 82, 15), (2, 61, 12), (26, 61, 12),
        (30, 72, 22), (48, 72, 25),
        (54, 93, 32), (74, 93, 32), (56, 60, 30), (68, 60, 30), (80, 68, 34), (51, 90, 36), (77, 63, 34),
        (64, 110, 42), (57, 123, 48), (71, 123, 48),
        (32, 118, 52), (17, 109, 55), (29, 127, 55),
        (98, 118, 52), (101, 109, 55), (113, 127, 55),
    ]
    for x in (30, 50, 70):
        hordas.append((x + 2, 2, 60 + x * 40 // FIM))
    for x in (40, 60):
        hordas.append((x + 2, 17, 60 + x * 40 // FIM))
    for x in ACOST_SUL:
        hordas.append((x + 2, 6, 60 + x * 40 // FIM))
    for x in ACOST_NORTE:
        hordas.append((x + 2, 21, 60 + x * 40 // FIM))
    for (x, y, prog) in hordas:
        m.thing(x, y, HORDA, 0, args=(prog,))

    for (x, y, t) in mons:
        assert (x, y) in m.grid, f"monstro fora do mapa em {(x, y)}"
    for (x, y, _) in hordas:
        assert (x, y) in m.grid, f"ponto de horda fora do mapa em {(x, y)}"

    # Decoração
    for (x, y) in [(1, 29), (9, 29)]:
        m.thing(x, y, TORCH_BLUE)
    for (x, y) in [(11, 29), (19, 29)]:
        m.thing(x, y, TORCH_RED)
    for (x, y) in [(17, 109), (28, 109), (17, 126), (28, 126)]:
        m.thing(x, y, TORCH_BLUE)
    for (x, y) in [(101, 109), (112, 109), (101, 126), (112, 126)]:
        m.thing(x, y, TORCH_RED)
    for (x, y) in [(57, 113), (70, 113), (57, 122), (70, 122)]:
        m.thing(x, y, CANDELABRA)
    for x in range(8, 84, 16):
        m.thing(x, 4, TECH_LAMP)
    for x in range(96, FIM, 16):
        m.thing(x, 19, TECH_LAMP)
    for (x, y) in [(FIM + 1, 9), (FIM + 1, 18), (FIM + 5, 9), (FIM + 5, 18)]:
        m.thing(x, y, BARREL_FIRE)
    for y in (5, 14):
        m.thing(-2, y, TECH_LAMP)               # luzes dos dois lados da porta da saída
    for (x, y) in [(1, 83), (27, 83)]:
        m.thing(x, y, BARREL_FIRE)

    def especial(p0, p1, f, b):
        if {f, b} == {"portaFim", "saida"}:
            return {"special": 243, "playercross": True}            # Exit_Normal ao passar pela porta
        if b == "portaFim" and f == "soleira":
            return {"special": 13, "arg0": 0, "arg1": 32, "arg2": 0, "arg3": TRANCA[b],
                    "playeruse": True, "playerpush": True, "repeatspecial": True}
        if b is not None and b in m.portas:
            return {"special": 13, "arg0": 0, "arg1": 32, "arg2": 0, "arg3": TRANCA[b],
                    "playeruse": True, "repeatspecial": True}      # Door_LockedRaise, fica aberta
        return None

    m.especial_linha = especial
    return m
