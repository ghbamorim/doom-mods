"""Diretor IA: laco principal.

    python -m diretor            (na pasta do mod; o launcher .bat ja faz isso)
    python -m diretor --teste    (so testa a Groq, sem o jogo)

Fluxo: o ACS manda o estado quando o jogador troca de zona; a cada 10-15 s o
diretor pede o estado (DIR_Estado). Cada estado vira uma consulta a IA
(Groq, com modelos de reserva -> IA padrao) e a resposta validada vira
DIR_Spawn (um por item) e DIR_Radio.
"""
import os
import random
import sys
import threading
import time
from collections import deque
from pathlib import Path

from . import decisao
from .ponte import PonteGZDoom
from .provedores import ClienteDiretor

RAIZ = Path(__file__).resolve().parent.parent
INTERVALO = (10.0, 15.0)
INTERVALO_MIN_IA = 3.0       # evita rajadas quando o jogador fica entre zonas


def carregar_env(caminho):
    """Le KEY=valor do .env para os.environ (sem sobrescrever o ambiente)."""
    if not caminho.exists():
        return False
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, valor = linha.split("=", 1)
        os.environ.setdefault(chave.strip(), valor.strip().strip('"').strip("'"))
    return True


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def decidir(cliente, estado, historico=()):
    if os.environ.get("DIRETOR_SO_PADRAO") == "1":     # para comparar com a IA
        return decisao.ia_padrao(estado), "ia-padrao"
    decisao_ia, origem = cliente.pedir(decisao.mensagens(estado, historico),
                                       lambda t: decisao.validar(t, estado))
    if decisao_ia is None:
        return decisao.ia_padrao(estado), "ia-padrao"
    return decisao_ia, origem


def resumo(d):
    return ", ".join(f'{s["qtd"]} {s["tipo"]} em {s["zona"]}' for s in d["spawns"]) or "nenhum spawn"


def aplicar(ponte, d, origem):
    for s in d["spawns"]:
        ponte.puke("DIR_Spawn", s["tipo_idx"], s["qtd"], s["zona_idx"])
    quem = "IA PADRAO" if origem == "ia-padrao" else origem.upper().replace("GROQ/", "GROQ ")
    tatica = f" ({d['tatica']})" if d.get("tatica") else ""
    ponte.radio(d["radio"] or "...", f"[{quem}]{tatica} {resumo(d)}")


def teste(cliente):
    estado = {"mapa": "MAP01", "zona": "entrada", "vida": 100,
              "municao": {"balas": 50, "cartuchos": 8}, "kills": 3, "vivos": 20, "vivos_diretor": 0}
    d, origem = decidir(cliente, estado)
    log(f"[teste] {origem}: {d}")


def main():
    if not carregar_env(RAIZ / ".env"):
        log("[aviso] .env nao encontrado: copie .env.example para .env e preencha as chaves.")
    cliente = ClienteDiretor(log)
    if "--teste" in sys.argv:
        return teste(cliente)

    ponte = PonteGZDoom(RAIZ / "runtime")
    log("Diretor IA pronto. Esperando o jogo (runtime/gzdoom.log)...")
    ocupado = threading.Event()
    historico = deque(maxlen=3)     # ultimas ondas, para a IA ver o efeito delas
    ultimo_ia = 0.0
    proximo_pedido = time.time() + random.uniform(*INTERVALO)

    def trabalhar(estado):
        try:
            d, origem = decidir(cliente, estado, list(historico))
            aplicar(ponte, d, origem)
            historico.append({"tatica": d.get("tatica", ""), "onda": resumo(d),
                              "vida_na_hora": estado.get("vida"), "kills_na_hora": estado.get("kills")})
            log(f"[{origem}] {d.get('tatica', '')}: {resumo(d)} | radio: {d['radio']}")
        except Exception as e:   # o laco nunca pode morrer
            log(f"[erro] {e!r}")
        finally:
            ocupado.clear()

    while True:
        for ev in ponte.ler_eventos():
            evento = ev.get("evento")
            if not evento:
                continue
            log(f"[jogo] {evento}: mapa={ev.get('mapa')} zona={ev.get('zona')} vida={ev.get('vida')} "
                f"kills={ev.get('kills')} vivos={ev.get('vivos')} do_diretor={ev.get('vivos_diretor')}")
            if evento == "inicio":
                historico.clear()
            if evento == "fatality":
                continue        # o ACS ja mandou os monstros fugirem
            proximo_pedido = time.time() + random.uniform(*INTERVALO)
            if ocupado.is_set() or time.time() - ultimo_ia < INTERVALO_MIN_IA:
                continue
            if ev.get("vida", 1) <= 0:
                continue
            ultimo_ia = time.time()
            ocupado.set()
            threading.Thread(target=trabalhar, args=(ev,), daemon=True).start()
        if time.time() >= proximo_pedido:
            ponte.puke("DIR_Estado", unico=True)
            proximo_pedido = time.time() + random.uniform(*INTERVALO)
        time.sleep(0.2)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
