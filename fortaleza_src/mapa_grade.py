"""
Construtor de mapas UDMF em grade.

O mapa é desenhado numa grade de células de 32 unidades; cada célula pertence a um setor.
As paredes (linedefs) são criadas automaticamente nas fronteiras entre setores diferentes.
"""
import struct
from collections import defaultdict

S = 32  # tamanho da célula em unidades do Doom
SKY = "F_SKY1"


class Mapa:
    def __init__(self, nome):
        self.nome = nome
        self.setores = {}   # nome: (floor, ceil, chão, teto, parede, luz)
        self.riser = {}     # setor -> textura de degrau (bottom) vista pelos vizinhos
        self.portas = {}    # setor de porta -> textura da face da porta
        self.tags = {}      # setor -> tag (id do setor no UDMF), para efeitos por script
        self.grid = {}
        self.things = []
        # função (p0, p1, frente, trás) -> dict com special/flags/"texturemiddle" ou None
        self.especial_linha = None

    # ----- desenho -----
    def rect(self, x0, y0, x1, y1, key):
        """Preenche células [x0,x1) x [y0,y1) com o setor key (None = vazio/parede)."""
        for x in range(x0, x1):
            for y in range(y0, y1):
                if key is None:
                    self.grid.pop((x, y), None)
                else:
                    self.grid[(x, y)] = key

    def thing(self, cx, cy, t, ang=0, args=None, flags=None):
        """flags: campos extras do UDMF, por exemplo {"ambush": True}."""
        self.things.append((cx * S + S / 2 if isinstance(cx, int) else cx * S,
                            cy * S + S / 2 if isinstance(cy, int) else cy * S, t, ang, args, flags))

    # ----- geometria -----
    def _arestas(self):
        grid = self.grid
        edges = []
        xs = [c[0] for c in grid]
        ys = [c[1] for c in grid]
        for x in range(min(xs), max(xs) + 2):
            for y in range(min(ys), max(ys) + 2):
                here = grid.get((x, y))
                west = grid.get((x - 1, y))
                south = grid.get((x, y - 1))
                # aresta vertical em x, entre (x-1,y) e (x,y)
                if here != west:
                    if here is not None and west is not None:
                        a, b = sorted([here, west])
                        if a == here:   # frente = leste -> sentido norte
                            edges.append(((x, y), (x, y + 1), here, west))
                        else:           # frente = oeste -> sentido sul
                            edges.append(((x, y + 1), (x, y), west, here))
                    elif here is not None:
                        edges.append(((x, y), (x, y + 1), here, None))
                    else:
                        edges.append(((x, y + 1), (x, y), west, None))
                # aresta horizontal em y, entre (x,y-1) e (x,y)
                if here != south:
                    if here is not None and south is not None:
                        a, b = sorted([here, south])
                        if a == south:  # frente = sul -> sentido leste
                            edges.append(((x, y), (x + 1, y), south, here))
                        else:           # frente = norte -> sentido oeste
                            edges.append(((x + 1, y), (x, y), here, south))
                    elif south is not None:
                        edges.append(((x, y), (x + 1, y), south, None))
                    else:
                        edges.append(((x + 1, y), (x, y), here, None))
        return edges

    def _linhas(self):
        """Junta arestas colineares consecutivas (só passando por vértices de grau 2)."""
        edges = self._arestas()
        grau = defaultdict(int)
        for (p, q, f, b) in edges:
            grau[p] += 1
            grau[q] += 1
        inicio_de = {}
        fim_em = {}
        for e in edges:
            inicio_de[(e[0], e[2], e[3])] = e
            fim_em[(e[1], e[2], e[3])] = e

        def direcao(e):
            return (e[1][0] - e[0][0], e[1][1] - e[0][1])

        usado = set()
        linhas = []
        for e in edges:
            if id(e) in usado:
                continue
            cur = e
            while True:
                prev = fim_em.get((cur[0], cur[2], cur[3]))
                if prev is None or id(prev) in usado or direcao(prev) != direcao(cur) or grau[cur[0]] != 2:
                    break
                cur = prev
            p0 = cur[0]
            f, b = cur[2], cur[3]
            d = direcao(cur)
            usado.add(id(cur))
            p1 = cur[1]
            while True:
                nxt = inicio_de.get((p1, f, b))
                if nxt is None or id(nxt) in usado or direcao(nxt) != d or grau[p1] != 2:
                    break
                usado.add(id(nxt))
                p1 = nxt[1]
            linhas.append((p0, p1, f, b))
        return linhas

    # ----- TEXTMAP -----
    def compilar(self):
        """Retorna (textmap, estatísticas, texturas usadas, flats usados)."""
        linhas = self._linhas()
        chaves = sorted(set(self.grid.values()))
        idx_setor = {k: i for i, k in enumerate(chaves)}
        vert_idx = {}
        vertices = []

        def V(p):
            if p not in vert_idx:
                vert_idx[p] = len(vertices)
                vertices.append(p)
            return vert_idx[p]

        def side(setor, vizinho):
            fl, ce, ff, cf, wt, li = self.setores[setor]
            s = {"sector": idx_setor[setor]}
            if vizinho is None:
                s["texturemiddle"] = wt
            else:
                s["texturetop"] = self.portas.get(vizinho, wt)
                s["texturebottom"] = self.riser.get(vizinho, wt)
            return s

        out = ['namespace = "zdoom";', ""]
        sidedefs = []
        linedefs = []
        self.linhas_especiais = 0
        for (p0, p1, f, b) in linhas:
            # a porta precisa ficar do lado de trás para abrir com tag 0
            if f in self.portas and b is not None and b not in self.portas:
                p0, p1, f, b = p1, p0, b, f
            ld = {"v1": V(p0), "v2": V(p1)}
            ld["sidefront"] = len(sidedefs)
            sidedefs.append(side(f, b))
            if b is None:
                ld["blocking"] = True
                if f in self.portas:
                    ld["dontpegbottom"] = True   # batentes da porta não se mexem
            else:
                ld["sideback"] = len(sidedefs)
                sidedefs.append(side(b, f))
                ld["twosided"] = True
                ld["dontpegtop"] = b not in self.portas
                if b in self.riser or f in self.riser:
                    ld["dontpegbottom"] = False
            if self.especial_linha:
                extra = self.especial_linha(p0, p1, f, b)
                if extra:
                    extra = dict(extra)
                    tm = extra.pop("texturemiddle", None)
                    if tm:
                        sidedefs[ld["sidefront"]]["texturemiddle"] = tm
                    ld.update(extra)
                    self.linhas_especiais += 1
            linedefs.append(ld)

        def bloco(nome, campos):
            linhas_b = [f"{nome}", "{"]
            for k, v in campos.items():
                if isinstance(v, bool):
                    v = "true" if v else "false"
                elif isinstance(v, str):
                    v = f'"{v}"'
                elif isinstance(v, float):
                    v = f"{v:.3f}"
                linhas_b.append(f"{k} = {v};")
            linhas_b.append("}")
            return "\n".join(linhas_b)

        for (x, y, t, ang, args, flags) in self.things:
            campos = {
                "x": float(x), "y": float(y), "angle": int(ang), "type": t,
                "skill1": True, "skill2": True, "skill3": True, "skill4": True, "skill5": True,
                "single": True, "coop": True, "dm": True,
                "class1": True, "class2": True, "class3": True, "class4": True,
            }
            for i, a in enumerate(args or ()):
                campos[f"arg{i}"] = a
            campos.update(flags or {})
            out.append(bloco("thing", campos))
        for (vx, vy) in vertices:
            out.append(bloco("vertex", {"x": float(vx * S), "y": float(vy * S)}))
        for ld in linedefs:
            out.append(bloco("linedef", ld))
        for sd in sidedefs:
            out.append(bloco("sidedef", sd))
        for k in chaves:
            fl, ce, ff, cf, wt, li = self.setores[k]
            campos = {
                "heightfloor": fl, "heightceiling": ce, "texturefloor": ff,
                "textureceiling": cf, "lightlevel": li,
            }
            if k in self.tags:
                campos["id"] = self.tags[k]
            out.append(bloco("sector", campos))
        textmap = "\n".join(out) + "\n"

        texturas = {v for sd in sidedefs for k, v in sd.items() if k.startswith("texture")}
        flats = {s[2] for s in self.setores.values()} | {s[3] for s in self.setores.values()}
        stats = f"{self.nome}: Setores: {len(chaves)}  Linhas: {len(linedefs)}  Vértices: {len(vertices)}  Coisas: {len(self.things)}"
        return textmap, stats, texturas, flats

    def wad(self):
        textmap, stats, texturas, flats = self.compilar()
        return wad([(self.nome, b""), ("TEXTMAP", textmap.encode()), ("ENDMAP", b"")]), stats, texturas, flats


def wad(lumps):
    """Monta um PWAD simples."""
    dados = b""
    dir_ = b""
    pos = 12
    for nome, conteudo in lumps:
        dir_ += struct.pack("<ii8s", pos, len(conteudo), nome.encode())
        dados += conteudo
        pos += len(conteudo)
    return struct.pack("<4sii", b"PWAD", len(lumps), 12 + len(dados)) + dados + dir_
