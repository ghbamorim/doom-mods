"""Gera aidirector.pk3 (nesta pasta do mod).

    python tools/build.py

1. Le diretor/regras.json e, do DOOM2.WAD, os mapas MAP01-MAP32: cada mapa
   ganha 4 zonas com pontos de spawn (tools/zonas.py).
2. Gera build/diretor_dados.acs + build/zonas.json e compila
   src/acs/diretor.acs com o ACC (../jogo/tools/acc.exe) em build/DIRETOR.o.
3. Gera o mapa DIRIA01 (UDMF): 4 salas (zonas) ligadas em anel por corredores.
4. Empacota src/ + ACS compilado + mapa em aidirector.pk3.
"""
import json
import os
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import zonas as zonas_mod  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
BUILD = ROOT / "build"
OUT = ROOT / "aidirector.pk3"
JOGO = ROOT.parent / "jogo"
ACC = Path(os.environ.get("ACC_EXE", JOGO / "tools" / "acc.exe"))
REGRAS = json.loads((ROOT / "diretor" / "regras.json").read_text(encoding="utf-8"))

FLAT_JOGADOR = 1
TIC = 35


# ---------------------------------------------------------------- ACS
def gerar_dados_acs(mapas):
    """Gera build/diretor_dados.acs (para o ACS) e build/zonas.json (para o Python)."""
    monstros = REGRAS["monstros"]
    tokens = REGRAS["tokens_fatality"]
    lim = REGRAS["limites"]

    def arr(tipo, nome, valores):
        corpo = ", ".join(f'"{v}"' if tipo == "str" else str(v) for v in valores)
        return f"{tipo} {nome}[{len(valores)}] = {{ {corpo} }};"

    nomes, p0, p1, zona_nome, px, py, pz = [], [], [], [], [], [], []
    for mapa, zonas in mapas.items():
        nomes.append(mapa)
        p0.append(len(px))
        for i, z in enumerate(zonas):
            zona_nome.append(z["nome"])
            for x, y in z["pontos"]:
                px.append(x); py.append(y); pz.append(i)
        p1.append(len(px))

    linhas = [
        "// GERADO por tools/build.py (diretor/regras.json + DOOM2.WAD). Nao edite.",
        f"#define NUM_MAPAS {len(nomes)}",
        f"#define NUM_ZONAS {zonas_mod.NUM_ZONAS}",
        f"#define NUM_TIPOS {len(monstros)}",
        f"#define NUM_TOKENS {len(tokens)}",
        f"#define QTD_MAX {lim['qtd_max_por_spawn']}",
        f"#define VIVOS_MAX {lim['vivos_max']}",
        f"#define FUGA_TICS {REGRAS['fuga_segundos'] * TIC}",
        arr("str", "MAPA_NOME", nomes),
        arr("int", "MAPA_P0", p0),
        arr("int", "MAPA_P1", p1),
        arr("str", "ZONA_NOME", zona_nome),
        arr("int", "PT_X", px),
        arr("int", "PT_Y", py),
        arr("int", "PT_ZONA", pz),
        arr("str", "TIPO_CLASSE", monstros),
        arr("str", "FATAL_TOKEN", tokens),
    ]
    (BUILD / "diretor_dados.acs").write_text("\n".join(linhas) + "\n", encoding="ascii")
    (BUILD / "zonas.json").write_text(
        json.dumps({m: [z["nome"] for z in zs] for m, zs in mapas.items()}, indent=1), encoding="utf-8")


def compilar_acs():
    if not ACC.exists():
        sys.exit(f"ACC nao encontrado em {ACC}. Baixe em https://github.com/ZDoom/acc/releases "
                 "e coloque acc.exe (com os .acs) em jogo/tools/, ou defina ACC_EXE.")
    saida = BUILD / "DIRETOR.o"
    cmd = [str(ACC), "-i", str(ACC.parent), "-i", str(BUILD),
           str(SRC / "acs" / "diretor.acs"), str(saida)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not saida.exists():
        erro = (BUILD / "acs.err")
        detalhe = erro.read_text(errors="replace") if erro.exists() else ""
        sys.exit(f"Falha ao compilar ACS:\n{r.stdout}\n{r.stderr}\n{detalhe}")
    return saida


# ---------------------------------------------------------------- mapa
class Mapa:
    """Gerador UDMF minimo: setores retangulares que compartilham arestas."""

    def __init__(self):
        self.vertices, self.vidx = [], {}
        self.linhas = {}            # (a, b) -> {"front": setor, "back": setor}
        self.setores, self.things = [], []

    def v(self, p):
        if p not in self.vidx:
            self.vidx[p] = len(self.vertices)
            self.vertices.append(p)
        return self.vidx[p]

    def retangulo(self, x0, y0, x1, y1, setor, cortes=()):
        """Adiciona um setor retangular percorrido em sentido horario.
        cortes: pontos extras sobre as bordas (aberturas de corredores)."""
        s = len(self.setores)
        self.setores.append(setor)
        bordas = [
            sorted([p for p in cortes if p[0] == x0 and y0 < p[1] < y1], key=lambda p: p[1]),
            sorted([p for p in cortes if p[1] == y1 and x0 < p[0] < x1], key=lambda p: p[0]),
            sorted([p for p in cortes if p[0] == x1 and y0 < p[1] < y1], key=lambda p: -p[1]),
            sorted([p for p in cortes if p[1] == y0 and x0 < p[0] < x1], key=lambda p: -p[0]),
        ]
        cantos = [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]
        pontos = []
        for canto, extras in zip(cantos, bordas):
            pontos.append(canto)
            pontos.extend(extras)
        for a, b in zip(pontos, pontos[1:] + pontos[:1]):
            va, vb = self.v(a), self.v(b)
            if (vb, va) in self.linhas:
                self.linhas[(vb, va)]["back"] = s
            else:
                self.linhas[(va, vb)] = {"front": s, "back": None}

    def thing(self, x, y, tipo, angulo=0, tid=0):
        self.things.append((x, y, tipo, angulo, tid))

    def texturas(self):
        t = {s["parede"] for s in self.setores}
        f = {s["chao"] for s in self.setores} | {s["teto"] for s in self.setores}
        return t, f

    def textmap(self):
        out = ['namespace = "zdoom";']
        for x, y in self.vertices:
            out.append(f"vertex {{ x = {x}.0; y = {y}.0; }}")
        lados = []
        for (va, vb), l in self.linhas.items():
            f, b = l["front"], l["back"]
            sf = len(lados)
            if b is None:
                lados.append(f'sidedef {{ sector = {f}; texturemiddle = "{self.setores[f]["parede"]}"; }}')
                out.append(f"linedef {{ v1 = {va}; v2 = {vb}; sidefront = {sf}; blocking = true; }}")
            else:
                for s in (f, b):
                    tex = self.setores[s]["parede"]
                    lados.append(f'sidedef {{ sector = {s}; texturetop = "{tex}"; texturebottom = "{tex}"; }}')
                out.append(f"linedef {{ v1 = {va}; v2 = {vb}; sidefront = {sf}; sideback = {sf + 1}; twosided = true; }}")
        out.extend(lados)
        for s in self.setores:
            out.append(f'sector {{ heightfloor = 0; heightceiling = {s["altura"]}; texturefloor = "{s["chao"]}"; '
                       f'textureceiling = "{s["teto"]}"; lightlevel = {s["luz"]}; }}')
        for x, y, tipo, ang, tid in self.things:
            out.append(f"thing {{ x = {x}.0; y = {y}.0; type = {tipo}; angle = {ang}; id = {tid}; "
                       "skill1 = true; skill2 = true; skill3 = true; skill4 = true; skill5 = true; "
                       "single = true; coop = true; dm = true; }")
        return "\n".join(out) + "\n"


def wad(lumps):
    dados, dir_ = b"", b""
    off = 12
    for nome, conteudo in lumps:
        dir_ += struct.pack("<ii8s", off + len(dados), len(conteudo), nome.encode())
        dados += conteudo
    return struct.pack("<4sii", b"PWAD", len(lumps), off + len(dados)) + dados + dir_


VISUAL = {
    "patio":   {"parede": "BROWN1",   "chao": "FLOOR4_8", "teto": "F_SKY1",   "luz": 192},
    "armazem": {"parede": "STARTAN3", "chao": "FLOOR5_1", "teto": "CEIL3_5",  "luz": 160},
    "capela":  {"parede": "MARBLE1",  "chao": "FLOOR7_2", "teto": "CEIL5_1",  "luz": 144},
    "torre":   {"parede": "STONE2",   "chao": "FLAT5_4",  "teto": "FLAT20",   "luz": 176},
}
CORREDOR = {"parede": "METAL", "chao": "FLOOR0_1", "teto": "CEIL5_2", "luz": 128, "altura": 128}
ITENS = {  # zona -> [(dx, dy, tipo)] relativos ao centro da sala
    "patio":   [(-160, -160, 2001), (-160, 160, 2049), (160, -160, 2048), (160, 160, 2012)],
    "armazem": [(-160, 160, 2002), (160, 160, 2048), (160, -160, 2046), (-160, -160, 2011)],
    "capela":  [(0, 192, 2003), (-160, -160, 2012), (160, -160, 2049), (192, 0, 8)],
    "torre":   [(-160, 160, 2004), (160, 160, 2047), (-160, -160, 2012), (160, -160, 2049)],
}


def gerar_mapa():
    zonas = {z["nome"]: z for z in REGRAS["zonas"]}
    m = Mapa()
    # Corredores (largura 128) entre salas vizinhas: anel patio-armazem-capela-torre.
    corr = [
        (512, 192, 768, 320),    # patio <-> armazem
        (960, 512, 1088, 768),   # armazem <-> capela
        (512, 960, 768, 1088),   # torre <-> capela
        (192, 512, 320, 768),    # patio <-> torre
    ]
    cortes = [p for x0, y0, x1, y1 in corr for p in ((x0, y0), (x0, y1), (x1, y0), (x1, y1))]
    for nome, z in zonas.items():
        setor = dict(VISUAL[nome], altura=256)
        m.retangulo(z["x0"], z["y0"], z["x1"], z["y1"], setor, cortes)
        cx, cy = (z["x0"] + z["x1"]) // 2, (z["y0"] + z["y1"]) // 2
        for dx, dy, tipo in ITENS[nome]:
            m.thing(cx + dx, cy + dy, tipo)
    for x0, y0, x1, y1 in corr:
        m.retangulo(x0, y0, x1, y1, dict(CORREDOR), cortes)
    p = zonas["patio"]
    m.thing(p["x0"] + 256, p["y0"] + 64, FLAT_JOGADOR, 90)
    return m


def ler_texturas_doom2():
    caminho = JOGO / "DOOM2.WAD"
    if not caminho.exists():
        return None, None
    d = caminho.read_bytes()
    _, n, o = struct.unpack("<4sii", d[:12])
    lumps = [struct.unpack("<ii8s", d[o + 16 * i:o + 16 * i + 16]) for i in range(n)]
    nomes = [l[2].rstrip(b"\0").decode() for l in lumps]
    tx = lumps[nomes.index("TEXTURE1")]
    blob = d[tx[0]:tx[0] + tx[1]]
    cnt = struct.unpack("<i", blob[:4])[0]
    offs = struct.unpack(f"<{cnt}i", blob[4:4 + 4 * cnt])
    texs = {blob[x:x + 8].rstrip(b"\0").decode() for x in offs}
    return texs, set(nomes[nomes.index("F_START"):nomes.index("F_END")])


def main():
    BUILD.mkdir(exist_ok=True)
    mapas = zonas_mod.todas(REGRAS, JOGO / "DOOM2.WAD")
    gerar_dados_acs(mapas)
    acs_o = compilar_acs()

    mapa = gerar_mapa()
    texs, flats = ler_texturas_doom2()
    if texs is not None:
        t, f = mapa.texturas()
        faltando = (t - texs) | (f - flats)
        assert not faltando, f"texturas inexistentes no DOOM2.WAD: {sorted(faltando)}"
    mapa_wad = wad([("DIRIA01", b""), ("TEXTMAP", mapa.textmap().encode()), ("ENDMAP", b"")])

    arquivos = sorted(p for p in SRC.rglob("*") if p.is_file() and p.suffix != ".acs")
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for p in arquivos:
            z.write(p, p.relative_to(SRC).as_posix())
        z.write(SRC / "acs" / "diretor.acs", "acs_src/diretor.acs")
        z.write(acs_o, "acs/DIRETOR.o")
        z.writestr("maps/DIRIA01.wad", mapa_wad)
    print(f"{OUT} ({OUT.stat().st_size} bytes): arena com {len(mapa.setores)} setores; "
          f"diretor ativo em {len(mapas)} mapas")


if __name__ == "__main__":
    main()
