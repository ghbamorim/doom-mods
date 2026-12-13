"""Ponte Python <-> GZDoom (Brutal Doom).

O ViZDoom nao carrega o Brutal Doom v21 (exige GZDoom 4), entao a ponte usa
o proprio GZDoom com a mesma ideia da API do ViZDoom:

- send_game_command("pukename ..."): o comando vai para runtime/comandos.cfg,
  que o alias "diretor_poll" (diretor_boot.cfg) executa a cada 10 tics.
- ler_eventos(): le o log do jogo (+logfile runtime/gzdoom.log) e devolve os
  JSON que o ACS escreve com Log("[DIRETOR] {...}") (estado, acks).

Cada pukename leva um seq unico como 1o argumento; o ACS lembra os ultimos
seqs vistos, entao reexecutar o arquivo e inofensivo. Ao receber o ack, o
comando sai do arquivo.
"""
import json
import os
import re
import threading
import time
from pathlib import Path

PREFIXO = "[DIRETOR] "
TEXTO_SEGURO = re.compile(r'[^0-9A-Za-zÀ-ÿ !?.,:()\-\'/%]')


class PonteGZDoom:
    def __init__(self, pasta_runtime: Path):
        self.pasta = Path(pasta_runtime)
        self.pasta.mkdir(parents=True, exist_ok=True)
        self.arq_cmd = self.pasta / "comandos.cfg"
        self.arq_log = self.pasta / "gzdoom.log"
        # seq cresce com o relogio: um diretor reiniciado nao fica abaixo do
        # ultimo seq que o ACS ja viu (cabe em int32 por decadas).
        self._seq = (int(time.time()) % 100_000_000) * 10
        self._pendentes = []          # [(seq ou None, linha, criado_em)]
        self._trava = threading.Lock()
        # Ignora o que ja estava no log (partida anterior).
        self._pos_log = self.arq_log.stat().st_size if self.arq_log.exists() else 0
        self._resto = ""
        self._escrever()

    # ---------------------------------------------------- jogo <- Python
    def proximo_seq(self):
        self._seq += 1
        return self._seq

    def send_game_command(self, comando: str, seq=None):
        """Agenda um comando de console (mesmo nome da API do ViZDoom)."""
        comando = comando.replace("\n", " ").replace("\r", " ")
        with self._trava:
            self._pendentes.append((seq, comando, time.time()))
            self._escrever()

    def puke(self, script: str, *args, unico=False):
        """pukename com seq. unico=True descarta pedidos iguais ainda pendentes
        (ex.: DIR_Estado acumulado enquanto o jogo esta fechado)."""
        seq = self.proximo_seq()
        argumentos = " ".join(str(int(a)) for a in (seq,) + args)
        if unico:
            with self._trava:
                self._pendentes = [p for p in self._pendentes
                                   if not p[1].startswith(f"pukename {script} ")]
        self.send_game_command(f"pukename {script} {argumentos}", seq)
        return seq

    def radio(self, texto: str, info: str = ""):
        texto = TEXTO_SEGURO.sub("", texto)[:120].strip()
        info = TEXTO_SEGURO.sub("", info.replace("[", "(").replace("]", ")"))[:140].strip()
        seq = self.proximo_seq()
        with self._trava:
            # "set" e o pukename ficam juntos e saem juntos no ack.
            agora = time.time()
            self._pendentes.append((seq, f'set diretor_radio "{texto}"', agora))
            self._pendentes.append((seq, f'set diretor_info "{info}"', agora))
            self._pendentes.append((seq, f"pukename DIR_Radio {seq}", agora))
            self._escrever()
        return texto

    def _confirmar(self, seq):
        with self._trava:
            antes = len(self._pendentes)
            # Sai o comando deste seq; comandos sem seq saem no primeiro ack.
            self._pendentes = [p for p in self._pendentes if p[0] is not None and p[0] != seq]
            if len(self._pendentes) != antes:
                self._escrever()

    def _escrever(self):
        tmp = self.arq_cmd.with_suffix(".tmp")
        # Sempre com um comando mudo: arquivo vazio ou so com comentarios faz o
        # GZDoom acusar "Could not exec" no console a cada leitura.
        conteudo = "diretor_ping 1\n" + "".join(c + "\n" for _, c, _ in self._pendentes)
        tmp.write_text(conteudo, encoding="utf-8")
        for _ in range(20):        # o jogo pode estar lendo o arquivo
            try:
                os.replace(tmp, self.arq_cmd)
                return
            except PermissionError:
                time.sleep(0.02)

    # ---------------------------------------------------- jogo -> Python
    def expirar(self, idade=15.0):
        """Tira comandos sem ack ha muito tempo (jogo fechado ou mapa errado)."""
        limite = time.time() - idade
        with self._trava:
            if any(p[2] < limite for p in self._pendentes):
                self._pendentes = [p for p in self._pendentes if p[2] >= limite]
                self._escrever()

    def ler_eventos(self):
        """Devolve os eventos JSON novos do log do jogo."""
        self.expirar()
        if not self.arq_log.exists():
            return []
        tamanho = self.arq_log.stat().st_size
        if tamanho < self._pos_log:          # jogo reiniciado: log novo
            self._pos_log, self._resto = 0, ""
        with open(self.arq_log, "rb") as fh:
            fh.seek(self._pos_log)
            bruto = fh.read()
            self._pos_log = fh.tell()
        texto = self._resto + bruto.decode("utf-8", errors="replace")
        linhas = texto.split("\n")
        self._resto = linhas.pop()
        eventos = []
        for linha in linhas:
            i = linha.find(PREFIXO)
            if i < 0:
                continue
            try:
                ev = json.loads(linha[i + len(PREFIXO):].strip())
            except json.JSONDecodeError:
                continue
            if "ack" in ev:
                self._confirmar(int(ev["ack"]))
            eventos.append(ev)
        return eventos
