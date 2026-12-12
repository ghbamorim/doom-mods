"""
Gera os mapas da "Fortaleza Antiga" (formato UDMF) e empacota tudo em fortaleza.pk3.

Uso:  python gerar_mapa.py
  FORTE01 - a fortaleza (forte01.py)
  FORTE02 - a garagem e a estrada (forte02.py)
  FORTE04 - o labirinto e o grande corredor (forte04.py)
O desenho em grade fica em mapa_grade.py.
"""
import os
import struct
import zipfile

import forte01
import forte02
import forte04

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
# Arquivos do jogo (WADs) ficam na pasta comum "jogo", ao lado das pastas dos
# mods (doom-mods/jogo). Se não estiverem lá, procura na pasta deste mod.
JOGO = os.path.join(os.path.dirname(RAIZ), "jogo")


def arquivo_jogo(nome):
    caminho = os.path.join(JOGO, nome)
    return caminho if os.path.exists(caminho) else os.path.join(RAIZ, nome)

# --------------------------------------------------------------------------
# Mapas + validação de texturas contra o DOOM2.WAD
# --------------------------------------------------------------------------


def ler_nomes_doom2():
    caminho = arquivo_jogo("DOOM2.WAD")
    with open(caminho, "rb") as fh:
        d = fh.read()
    _, n, o = struct.unpack("<4sii", d[:12])
    lumps = [struct.unpack("<ii8s", d[o + 16 * i:o + 16 * i + 16]) for i in range(n)]
    nomes = [l[2].rstrip(bytes([0])).decode() for l in lumps]
    tx = lumps[nomes.index("TEXTURE1")]
    blob = d[tx[0]:tx[0] + tx[1]]
    cnt = struct.unpack("<i", blob[:4])[0]
    offs = struct.unpack("<%di" % cnt, blob[4:4 + 4 * cnt])
    texs = {blob[x:x + 8].rstrip(bytes([0])).decode() for x in offs}
    fs, fe = nomes.index("F_START"), nomes.index("F_END")
    return texs, set(nomes[fs:fe])


texs, flats = ler_nomes_doom2()
mapas_wad = {}
resumo = []
zscript_gerado = {}
for modulo in (forte01, forte02, forte04):
    mapa = modulo.criar()
    dados_wad, stats, t_usadas, f_usados = mapa.wad()
    assert mapa.linhas_especiais >= 1, f"{mapa.nome}: nenhuma linha especial (saída) foi criada"
    faltando = (t_usadas - texs) | (f_usados - flats)
    assert not faltando, f"{mapa.nome}: texturas inexistentes no DOOM2.WAD: {sorted(faltando)}"
    mapas_wad[mapa.nome] = dados_wad
    if hasattr(modulo, "dados_zscript"):
        zscript_gerado[f"{mapa.nome.lower()}_dados.zs"] = modulo.dados_zscript(mapa)
    resumo.append(stats)

# --------------------------------------------------------------------------
# Músicas: normais (MUS, aleatórias) + música da fúria (mp3)
# --------------------------------------------------------------------------


def ler_lump(wad_path, nome):
    with open(wad_path, "rb") as fh:
        d = fh.read()
    _, n, o = struct.unpack("<4sii", d[:12])
    for i in range(n):
        pos, tam, nm = struct.unpack("<ii8s", d[o + 16 * i:o + 16 * i + 16])
        if nm.rstrip(bytes([0])).decode() == nome:
            return d[pos:pos + tam]
    raise KeyError(f"{nome} não encontrado em {wad_path}")


def duracao_mus(b):
    """Duração de uma música MUS em tics de 1/140 s."""
    assert b[:4] == b"MUS" + bytes([0x1A])
    tam, ini = struct.unpack("<HH", b[4:8])
    i, fim, t = ini, ini + tam, 0
    while i < fim:
        ev = b[i]
        i += 1
        tipo = (ev >> 4) & 7
        if tipo == 0 or tipo in (2, 3):
            i += 1
        elif tipo == 1:
            nota = b[i]
            i += 1
            if nota & 0x80:
                i += 1
        elif tipo == 4:
            i += 2
        elif tipo == 6:
            break
        if ev & 0x80:
            d = 0
            while True:
                x = b[i]
                i += 1
                d = d * 128 + (x & 0x7F)
                if not x & 0x80:
                    break
            t += d
    return t


# Nenhuma música protegida por direitos autorais fica no repositório nem no
# fortaleza.pk3. D_IN_CIT e D_DEAD já estão no DOOM2.WAD (a IWAD carregada).
# D_E1M5 é extraída do DOOM.WAD do próprio usuário, e a música da fúria vem do
# fury-music.mp3 dele. As duas vão para fortaleza_music.pk3, pacote local e
# opcional que nunca é versionado.
MUSICAS = [  # (lump, wad de origem, extrair para o pk3 local?, duração padrão em tics)
    ("D_IN_CIT", "DOOM2.WAD", False, 9835),  # Map 09 - Into Sandy's City
    ("D_DEAD", "DOOM2.WAD", False, 9275),    # Map 10/16 - The Demon's Dead
    ("D_E1M5", "DOOM.WAD", True, 5775),      # E1M5 - Suspense (vem do Doom 1)
]
musicas_locais = {}
duracoes = []
for nome, wadn, extrair, padrao in MUSICAS:
    caminho_wad = arquivo_jogo(wadn)
    try:
        dados = ler_lump(caminho_wad, nome)
    except (OSError, KeyError):
        print(f"Aviso: {nome} não encontrado em {wadn}; usando duração padrão.")
        duracoes.append(padrao)
        continue
    duracoes.append(int(duracao_mus(dados) / 140 * 35) + 35)  # em tics de jogo, +1 s de folga
    if extrair:
        musicas_locais[f"music/{nome}.mus"] = dados
fury = os.path.join(RAIZ, "fury-music.mp3")
if os.path.exists(fury):
    with open(fury, "rb") as fh:
        musicas_locais["music/D_FURIA.mp3"] = fh.read()
else:
    print("Aviso: fury-music.mp3 não encontrado; o modo fúria ficará sem música própria.")

musicas_zs = "\n".join([
    "// Gerado por gerar_mapa.py - não editar à mão",
    "class MusicasFortaleza",
    "{",
    "\tstatic const String NOMES[] = {" + ", ".join(f'"{m[0]}"' for m in MUSICAS) + "};",
    "\tstatic const int TICS[] = {" + ", ".join(str(d) for d in duracoes) + "};",
    "}",
    "",
])
with open(os.path.join(AQUI, "musicas.zs"), "w", encoding="utf-8") as fh:
    fh.write(musicas_zs)
print("Durações (s):", [round(d / 35) for d in duracoes])

# Pacote do mod: só mapa e scripts, pode ser distribuído.
pk3 = os.path.join(RAIZ, "fortaleza.pk3")
with zipfile.ZipFile(pk3, "w", zipfile.ZIP_DEFLATED) as z:
    for nome, dados in mapas_wad.items():
        z.writestr(f"maps/{nome}.wad", dados)
    for nome, texto in zscript_gerado.items():
        z.writestr(nome, texto)
    for nome in ("ZSCRIPT.zs", "musicas.zs", "forte04.zs", "MAPINFO.txt", "LANGUAGE.txt"):
        caminho = os.path.join(AQUI, nome)
        if os.path.exists(caminho):
            z.write(caminho, nome)

# Pacote local de músicas: só para uso próprio, nunca distribuir.
pk3_musica = os.path.join(RAIZ, "fortaleza_music.pk3")
if musicas_locais:
    with zipfile.ZipFile(pk3_musica, "w", zipfile.ZIP_DEFLATED) as z:
        for caminho_pk3, dados in musicas_locais.items():
            z.writestr(caminho_pk3, dados)
    print(f"Gerado (local, não distribuir): {pk3_musica}")
elif os.path.exists(pk3_musica):
    os.remove(pk3_musica)

for linha in resumo:
    print(linha)
print(f"Gerado: {pk3}")
