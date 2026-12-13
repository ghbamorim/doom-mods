"""Regras do diretor: prompt, validacao da resposta e a IA padrao (local)."""
import json
import random
from pathlib import Path

AQUI = Path(__file__).resolve().parent
REGRAS = json.loads((AQUI / "regras.json").read_text(encoding="utf-8"))
MONSTROS = REGRAS["monstros"]
LIM = REGRAS["limites"]
_MONSTRO_IDX = {m.lower(): i for i, m in enumerate(MONSTROS)}


def _carregar_zonas():
    """Zonas de cada mapa, geradas pelo build (build/zonas.json)."""
    arq = AQUI.parent / "build" / "zonas.json"
    if arq.exists():
        return json.loads(arq.read_text(encoding="utf-8"))
    return {"DIRIA01": [z["nome"] for z in REGRAS["zonas"]]}


ZONAS_POR_MAPA = _carregar_zonas()
ZONAS_GENERICAS = REGRAS["zonas_doom2"]


def zonas_do(estado):
    return ZONAS_POR_MAPA.get(str(estado.get("mapa", "")).upper(), ZONAS_GENERICAS)


def _sistema(mapa, zonas):
    if mapa == "DIRIA01":
        geo = "Arena em anel: " + "-".join(zonas) + f"-{zonas[0]}."
    else:
        geo = (f"Mapa {mapa} do Doom II. Zonas em ordem do inicio ao fim do mapa: "
               f"{', '.join(zonas)}. O jogador avanca da primeira para a ultima; "
               "a zona seguinte a dele e por onde ele vai passar.")
    return f"""Voce e o DIRETOR de uma partida de Brutal Doom, como o diretor de Left 4 Dead:
controla o ritmo. Alterne tensao e alivio, surpreenda e reaja ao jogador.
{geo}
Taticas (escolha uma por resposta e varie): "emboscada" (na zona seguinte a
do jogador), "cerco" (atras dele, na zona de onde veio), "pressao" (na zona dele),
"respiro" (nada ou quase nada, quando ele estiver mal), "chefe" (1 monstro duro).
Leia o historico: se a ultima onda quase o matou, alivie; se ele limpou facil, endureca.
Monstros permitidos (do mais fraco ao mais forte): {", ".join(MONSTROS)}.
Limites: qtd de 1 a {LIM["qtd_max_por_spawn"]} por item, no maximo {LIM["qtd_max_por_onda"]} por resposta.
"radio": frase curta em portugues (ate {LIM["radio_max_chars"]} caracteres), tom de transmissao
militar, que combine com a tatica, sem revelar numeros.
Responda SO com JSON:
{{"tatica":"emboscada","spawns":[{{"tipo":"DoomImp","qtd":2,"zona":"{zonas[1]}"}}],"radio":"texto"}}"""


def mensagens(estado, historico=()):
    zonas = zonas_do(estado)
    curto = {k: estado.get(k) for k in ("zona", "vida", "municao", "kills", "vivos", "vivos_diretor")}
    curto["historico"] = list(historico)
    return [
        {"role": "system", "content": _sistema(str(estado.get("mapa", "")).upper(), zonas)},
        {"role": "user", "content": json.dumps(curto, ensure_ascii=False)},
    ]


def validar(texto, estado=None):
    """Converte a resposta da IA em decisao segura. ValueError se inutil."""
    estado = estado or {}
    zonas = zonas_do(estado)
    zona_idx = {z.lower(): i for i, z in enumerate(zonas)}
    texto = (texto or "").strip()
    if texto.startswith("```"):
        texto = texto.strip("`").split("\n", 1)[-1]
    ini, fim = texto.find("{"), texto.rfind("}")
    if ini < 0 or fim < ini:
        raise ValueError("sem JSON")
    dados = json.loads(texto[ini:fim + 1])
    if not isinstance(dados, dict):
        raise ValueError("JSON nao e objeto")

    spawns, total = [], 0
    vagas = max(0, LIM["vivos_max"] - int(estado.get("vivos_diretor") or 0))
    teto = min(LIM["qtd_max_por_onda"], vagas)
    for s in dados.get("spawns") or []:
        if not isinstance(s, dict):
            continue
        tipo = _MONSTRO_IDX.get(str(s.get("tipo", "")).strip().lower())
        zona = zona_idx.get(str(s.get("zona", "")).strip().lower())
        try:
            qtd = int(s.get("qtd", 1))
        except (TypeError, ValueError):
            continue
        if tipo is None or zona is None or qtd < 1:
            continue
        qtd = min(qtd, LIM["qtd_max_por_spawn"], teto - total)
        if qtd <= 0:
            break
        spawns.append({"tipo": MONSTROS[tipo], "tipo_idx": tipo, "qtd": qtd,
                       "zona": zonas[zona], "zona_idx": zona})
        total += qtd
    radio = str(dados.get("radio") or "").strip()[:LIM["radio_max_chars"]]
    tatica = str(dados.get("tatica") or "").strip().lower()[:20]
    if not spawns and not radio:
        raise ValueError("nada aproveitavel (tipos/zonas fora da lista?)")
    return {"spawns": spawns, "radio": radio, "tatica": tatica}


# ------------------------------------------------------------ IA padrao
FRACOS = ["Zombieman", "ShotgunGuy", "DoomImp", "Demon"]
MEDIOS = ["ChaingunGuy", "DoomImp", "Spectre", "Cacodemon", "LostSoul"]
FORTES = ["HellKnight", "Revenant", "Fatso", "Arachnotron", "BaronOfHell"]
FRASES = {
    "respiro": ["Central: segura ai, soldado. Mandando so os retardatarios.",
                "Sinais fracos no setor. Respira e recarrega."],
    "emboscada": ["Central: movimentacao hostil adiante.",
                  "Atencao, contatos chegando pelos corredores."],
    "chefe": ["Central: voce chamou atencao demais. Pesados a caminho!",
              "Alerta vermelho! Algo grande vem ai."],
}


def ia_padrao(estado):
    """Diretor local por regras, usado quando a Groq nao responde."""
    zonas = zonas_do(estado)
    vida = int(estado.get("vida") or 0)
    vivos = int(estado.get("vivos_diretor") or 0)
    kills = int(estado.get("kills") or 0)
    mun = estado.get("municao") or {}
    municao = sum(int(v or 0) for v in mun.values()) if isinstance(mun, dict) else int(mun or 0)
    atual = zonas.index(estado["zona"]) if estado.get("zona") in zonas else 0
    seguinte = zonas[min(atual + 1, len(zonas) - 1)]
    anterior = zonas[max(atual - 1, 0)]

    if vida < 40 or municao < 20:
        tatica, lista, qtd = "respiro", FRACOS, 1 if vivos > 4 else 2
    elif kills > 25 and vida > 70:
        tatica, lista, qtd = "chefe", FORTES, 1
    else:
        tatica, lista, qtd = "emboscada", MEDIOS, 3
    if vivos >= LIM["vivos_max"] - 2:
        qtd = 0
    spawns = []
    if qtd:
        spawns.append({"tipo": random.choice(lista), "qtd": qtd, "zona": seguinte})
        if tatica != "respiro":
            spawns.append({"tipo": random.choice(FRACOS), "qtd": 2, "zona": anterior})
    resposta = json.dumps({"tatica": tatica, "spawns": spawns, "radio": random.choice(FRASES[tatica])})
    return validar(resposta, estado)
