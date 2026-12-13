"""Zonas e pontos de spawn dos mapas do diretor.

- DIRIA01 (arena): as 4 salas de diretor/regras.json, com uma grade de pontos.
- Mapas do DOOM2.WAD: os pontos sao as posicoes originais de monstros e itens
  (chao valido, fora das paredes). Viram 4 zonas por k-means, nomeadas pela
  distancia ao inicio do jogador: entrada, meio, fundo, final.
"""
import struct

MONSTROS_DOOM2 = {3004, 9, 65, 3001, 3002, 58, 3006, 3005, 69, 3003, 68, 71, 66, 67, 64, 16, 7, 84}
ITENS_DOOM2 = {2001, 2002, 2003, 2004, 2005, 2006, 82, 2007, 2008, 2010, 2046, 2047, 2048, 2049,
               2011, 2012, 2014, 2015, 2018, 2019, 8, 17, 2013, 83, 2022, 2023, 2024, 2025, 2026}
JUNTAR = 96          # pontos mais proximos que isto viram um so
POR_ZONA = 8         # maximo de pontos por zona
NUM_ZONAS = 4


def ler_wad(caminho):
    d = caminho.read_bytes()
    _, n, o = struct.unpack("<4sii", d[:12])
    lumps = [struct.unpack("<ii8s", d[o + 16 * i:o + 16 * i + 16]) for i in range(n)]
    return d, [(l[2].rstrip(b"\0").decode(), l[0], l[1]) for l in lumps]


def things(d, lumps, mapa):
    nomes = [l[0] for l in lumps]
    i = nomes.index(mapa)
    _, off, tam = lumps[i + 1]
    assert lumps[i + 1][0] == "THINGS", mapa
    return [struct.unpack("<hhhhh", d[off + k * 10:off + k * 10 + 10]) for k in range(tam // 10)]


def _juntar(pontos):
    unicos = []
    for p in pontos:
        if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > JUNTAR ** 2 for q in unicos):
            unicos.append(p)
    return unicos


def _kmeans(pontos, k):
    # inicio deterministico: pontos mais afastados entre si
    centros = [pontos[0]]
    while len(centros) < k:
        centros.append(max(pontos, key=lambda p: min((p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2 for c in centros)))
    for _ in range(30):
        grupos = [[] for _ in range(k)]
        for p in pontos:
            j = min(range(k), key=lambda c: (p[0] - centros[c][0]) ** 2 + (p[1] - centros[c][1]) ** 2)
            grupos[j].append(p)
        novos = [(sum(p[0] for p in g) / len(g), sum(p[1] for p in g) / len(g)) if g else centros[j]
                 for j, g in enumerate(grupos)]
        if novos == centros:
            break
        centros = novos
    return grupos, centros


def zonas_doom2(d, lumps, mapa, nomes_zonas):
    ts = things(d, lumps, mapa)
    inicio = next(((t[0], t[1]) for t in ts if t[3] == 1), (0, 0))
    monstros = [(t[0], t[1]) for t in ts if t[3] in MONSTROS_DOOM2]
    itens = [(t[0], t[1]) for t in ts if t[3] in ITENS_DOOM2]
    pontos = _juntar(monstros + itens)
    # longe do inicio do jogador, para nao nascer nada na cara dele
    pontos = [p for p in pontos if (p[0] - inicio[0]) ** 2 + (p[1] - inicio[1]) ** 2 > 256 ** 2]
    if len(pontos) < NUM_ZONAS:
        return None
    grupos, centros = _kmeans(pontos, NUM_ZONAS)
    ordem = sorted(range(NUM_ZONAS),
                   key=lambda j: (centros[j][0] - inicio[0]) ** 2 + (centros[j][1] - inicio[1]) ** 2)
    zonas = []
    for nome, j in zip(nomes_zonas, ordem):
        g = sorted(grupos[j], key=lambda p: (p[0] - centros[j][0]) ** 2 + (p[1] - centros[j][1]) ** 2)
        zonas.append({"nome": nome, "pontos": g[:POR_ZONA]})
    if any(not z["pontos"] for z in zonas):
        return None
    return zonas


def zonas_arena(regras):
    zonas = []
    for z in regras["zonas"]:
        cx, cy = (z["x0"] + z["x1"]) // 2, (z["y0"] + z["y1"]) // 2
        grade = [(cx + dx, cy + dy) for dx in (0, -128, 128) for dy in (0, -128, 128)]
        zonas.append({"nome": z["nome"], "pontos": grade[:POR_ZONA]})
    return zonas


def todas(regras, doom2_wad):
    """{mapa: [ {nome, pontos[(x, y)]} x4 ]}"""
    mapas = {"DIRIA01": zonas_arena(regras)}
    if doom2_wad.exists():
        d, lumps = ler_wad(doom2_wad)
        nomes = {l[0] for l in lumps}
        for n in range(1, 33):
            mapa = f"MAP{n:02d}"
            if mapa in nomes:
                z = zonas_doom2(d, lumps, mapa, regras["zonas_doom2"])
                if z:
                    mapas[mapa] = z
    return mapas
