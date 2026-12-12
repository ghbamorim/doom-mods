"""FORTE01 - Fortaleza Antiga: o Doomguy pacifista cruza a fortaleza até a torre de menagem."""
from mapa_grade import Mapa, SKY

IMP, DEMON, KNIGHT, SPECTRE = 3001, 3002, 69, 58
HORDA = 30100          # ponto de surgimento de hordas (definido em ZSCRIPT/MAPINFO)
TORCH_RED, TORCH_SHORT, CANDELABRA, BARREL_FIRE = 46, 57, 35, 70


def criar():
    m = Mapa("FORTE01")
    # --------------------------------------------------------------------------
    # Setores (propriedades). Chaves iguais em lugares diferentes = mesmo setor.
    # --------------------------------------------------------------------------
    m.setores = {
        # nome:      floor, ceil, chão,      teto,      parede,     luz
        "start":    (0,   320, "RROCK19", SKY,       "STONE6",   192),
        "moat":     (-24, 320, "FWATER1", SKY,       "STONE7",   176),
        "bridge":   (0,   320, "FLOOR7_2", SKY,      "STONE7",   192),
        "gate":     (0,   136, "MFLR8_1", "CEIL5_2", "STONE6",   144),
        "court":    (0,   320, "RROCK16", SKY,       "STONE7",   176),
        "alcove":   (0,   128, "MFLR8_1", "CEIL5_2", "GSTONE1",  112),
        "hallent":  (0,   144, "MFLR8_1", "CEIL5_2", "GSTONE1",  144),
        "hall":     (0,   288, "FLOOR7_2", "CEIL5_2", "MARBLE1", 160),
        "niche":    (0,   144, "DEM1_5",  "CEIL5_2", "MARBLE2",  112),
        "dais":     (16,  288, "DEM1_5",  "CEIL5_2", "MARBLE1",  176),
        "cata":     (16,  144, "MFLR8_3", "CEIL5_2", "GSTONE2",  104),
        "deadend":  (16,  128, "MFLR8_3", "CEIL5_2", "GSTVINE1",  88),
        "crypt":    (16,  192, "DEM1_5",  "CEIL5_2", "MARBLE3",  128),
        "ramp":     (144, 400, "RROCK09", SKY,       "STONE7",   200),
        "tower":    (144, 288, "MFLR8_1", "CEIL5_2", "STONE6",   144),
        "keep":     (144, 320, "FLOOR7_2", "CEIL5_2", "BIGBRIK2", 144),
        # fim da fase: recuo com teto baixo e uma porta fechada que só marca o fim
        "soleira":  (144, 272, "DEM1_5",  "CEIL5_2", "BIGBRIK2", 176),
        "portaFim": (144, 144, "FLAT20",  "FLAT20",  "DOORTRAK", 176),
    }
    # Degraus da escada (catacumbas -> muralha)
    for i in range(1, 9):
        f = 16 + 16 * i
        m.setores[f"step{i}"] = (f, f + 128, "FLAT5_1", "CEIL5_2", "STONE6", 128)
    m.riser = {f"step{i}": "STEP1" for i in range(1, 9)}

    # A. Pátio de chegada, fosso e ponte
    m.rect(0, 40, 14, 60, "start")
    m.rect(14, 28, 30, 72, "moat")
    m.rect(14, 46, 30, 54, "bridge")
    # B. Portão da fortaleza
    m.rect(30, 46, 34, 54, "gate")
    # C. Pátio interno com ruínas
    m.rect(34, 18, 74, 82, "court")
    for (px, py) in [(42, 28), (42, 70), (50, 38), (50, 60), (58, 28), (58, 70), (66, 40), (66, 58)]:
        m.rect(px, py, px + 2, py + 2, None)  # colunas em ruínas
    for ax in (38, 50, 62):
        m.rect(ax, 82, ax + 4, 86, "alcove")  # alcovas norte
        m.rect(ax, 14, ax + 4, 18, "alcove")  # alcovas sul
    # D. Entrada do grande salão (gargalo)
    m.rect(74, 47, 82, 53, "hallent")
    # E. Grande salão
    m.rect(82, 30, 120, 70, "hall")
    for cx in (88, 96, 104, 112):
        for cy in (38, 60):
            m.rect(cx, cy, cx + 2, cy + 2, None)  # colunas
    for nx in (88, 96, 104, 112):
        m.rect(nx, 70, nx + 4, 73, "niche")
        m.rect(nx, 27, nx + 4, 30, "niche")
    m.rect(114, 42, 120, 58, "dais")
    # F. Catacumbas (anel em volta da cripta + becos sem saída)
    m.rect(120, 47, 136, 53, "cata")      # entrada
    m.rect(132, 24, 136, 76, "cata")      # corredor oeste do anel
    m.rect(132, 24, 156, 28, "cata")      # sul
    m.rect(132, 72, 156, 76, "cata")      # norte
    m.rect(152, 24, 156, 76, "cata")      # leste
    m.rect(136, 48, 140, 52, "cata")      # ligação com a cripta
    m.rect(148, 48, 152, 52, "cata")
    m.rect(140, 44, 148, 56, "crypt")
    m.rect(124, 64, 132, 68, "deadend")   # becos sem saída
    m.rect(124, 32, 132, 36, "deadend")
    m.rect(140, 76, 144, 82, "deadend")
    m.rect(144, 18, 148, 24, "deadend")
    m.rect(156, 48, 160, 52, "cata")      # saída leste
    # G. Escadaria até a muralha (estreita)
    for i in range(1, 9):
        m.rect(160 + 2 * (i - 1), 48, 160 + 2 * i, 52, f"step{i}")
    # H. Caminho da muralha com duas torres
    m.rect(176, 47, 224, 53, "ramp")
    m.rect(186, 38, 194, 62, "tower")
    m.rect(206, 38, 214, 62, "tower")
    # I. Torre de menagem (saída)
    m.rect(224, 38, 244, 62, "keep")
    # Ao entrar no recuo diante da porta, a fase termina.
    m.rect(244, 46, 248, 54, "soleira")
    m.rect(248, 48, 249, 52, "portaFim")
    m.portas = {"portaFim": "BIGDOOR7"}

    # --------------------------------------------------------------------------
    # Coisas (things)
    # --------------------------------------------------------------------------

    m.thing(4, 50, 1, 0)  # jogador

    # Monstros iniciais: (célula x, célula y, tipo)
    mons = []
    # fosso: imps que cercam a ponte
    mons += [(16, 32, IMP), (20, 36, IMP), (26, 33, IMP), (17, 66, IMP), (23, 64, IMP), (28, 68, IMP),
             (24, 40, IMP), (20, 60, IMP)]
    # pátio
    mons += [(40, 24, IMP), (46, 34, IMP), (54, 26, IMP), (62, 34, IMP), (70, 24, IMP), (40, 76, IMP),
             (46, 66, IMP), (54, 74, IMP), (62, 66, IMP), (70, 76, IMP), (56, 50, IMP), (64, 50, IMP),
             (48, 50, DEMON), (60, 44, DEMON), (60, 56, DEMON), (70, 50, DEMON)]
    # salão
    for x in (86, 92, 100, 108, 116):
        mons += [(x, 34, IMP), (x, 66, IMP)]
    mons += [(92, 50, IMP), (100, 46, IMP), (100, 54, IMP), (108, 50, IMP), (116, 50, IMP),
             (90, 44, DEMON), (98, 56, DEMON), (106, 44, DEMON), (110, 56, DEMON), (117, 46, DEMON)]
    # catacumbas
    mons += [(134, 30, IMP), (134, 40, IMP), (134, 62, IMP), (134, 70, IMP), (140, 26, IMP),
             (148, 26, IMP), (140, 74, IMP), (148, 74, IMP), (154, 34, IMP), (154, 66, IMP),
             (142, 50, IMP), (146, 50, IMP), (134, 50, DEMON), (154, 50, DEMON), (144, 46, DEMON),
             (144, 54, DEMON)]
    # muralha e torres
    mons += [(180, 50, IMP), (184, 48, IMP), (190, 41, IMP), (190, 59, IMP), (188, 44, IMP), (192, 56, IMP),
             (198, 50, IMP), (202, 49, IMP), (210, 41, IMP), (210, 59, IMP), (208, 45, IMP), (212, 55, IMP),
             (218, 50, IMP), (190, 50, DEMON), (210, 50, DEMON)]
    # torre de menagem
    mons += [(228, 42, IMP), (228, 58, IMP), (234, 40, IMP), (234, 60, IMP), (240, 42, IMP), (240, 58, IMP),
             (232, 50, IMP), (236, 46, IMP), (236, 54, IMP), (238, 50, IMP),
             (230, 46, KNIGHT), (230, 54, KNIGHT), (241, 50, KNIGHT), (226, 50, DEMON)]
    for (x, y, t) in mons:
        m.thing(x, y, t, 180)

    # Pontos de horda (o "diretor" do ZScript escolhe entre eles conforme a posição do jogador)
    hordas = [
        (16, 30), (28, 30), (16, 70), (28, 70),                         # cantos do fosso
        (40, 84), (52, 84), (64, 84), (40, 15), (52, 15), (64, 15),     # alcovas do pátio
        (36, 20), (72, 20), (36, 80), (72, 80),                         # cantos do pátio
        (90, 71), (98, 71), (106, 71), (114, 71),                       # nichos do salão
        (90, 28), (98, 28), (106, 28), (114, 28),
        (84, 32), (84, 68),
        (126, 66), (126, 34), (142, 80), (146, 20),                     # becos das catacumbas
        (142, 46), (146, 54), (134, 26), (154, 74),
        (190, 40), (190, 60), (210, 40), (210, 60),                     # torres
        (226, 40), (226, 60), (242, 40), (242, 60),                     # menagem
    ]
    for (x, y) in hordas:
        m.thing(x, y, HORDA, 0)
    for (x, y, t) in mons:
        assert (x, y) in m.grid, f"monstro fora do mapa em {(x, y)}"
    for (x, y) in hordas:
        assert (x, y) in m.grid, f"ponto de horda fora do mapa em {(x, y)}"

    # Decoração
    for (x, y) in [(2, 41), (2, 58), (12, 41), (12, 58)]:
        m.thing(x, y, TORCH_RED)
    for (x, y) in [(35, 19), (72, 19), (35, 80), (72, 80), (44, 50), (68, 50)]:
        m.thing(x, y, BARREL_FIRE)
    for cx in (88, 96, 104, 112):
        m.thing(cx + 2, 40, TORCH_SHORT)
        m.thing(cx + 2, 59, TORCH_SHORT)
    for (x, y) in [(118, 43), (118, 56), (142, 45), (146, 45), (142, 55), (146, 55), (243, 39), (243, 60),
                   (225, 39), (225, 60)]:
        m.thing(x, y, CANDELABRA if x < 200 else TORCH_RED)

    def especial(p0, p1, f, b):
        if {f, b} == {"keep", "soleira"}:
            return {"special": 243, "playercross": True}   # Exit_Normal ao entrar no recuo da porta
        return None

    m.especial_linha = especial
    return m
