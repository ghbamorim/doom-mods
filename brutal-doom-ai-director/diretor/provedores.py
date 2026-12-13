"""Cliente Groq no formato OpenAI (POST /chat/completions) com modelos de reserva.

Configuracao no .env (veja .env.example):
  GROQ_API_KEY=...   GROQ_BASE_URL=...   GROQ_MODELOS=modelo1,modelo2
Os modelos sao tentados em ordem. Erro 429: espera o Retry-After se for curto;
se nao, pausa aquele modelo (a Groq limita por modelo) e passa para o proximo.
Sem nenhuma resposta valida, quem chama usa a IA padrao (diretor local).
"""
import json
import os
import time
import urllib.error
import urllib.request

BASE_PADRAO = "https://api.groq.com/openai/v1"
MODELOS_PADRAO = "openai/gpt-oss-20b,qwen/qwen3.8-27b,openai/gpt-oss-120b"


def extras_do_modelo(modelo):
    """Modelos com raciocinio: o minimo, para responder rapido e sem gastar tokens."""
    if modelo.startswith("openai/gpt-oss"):
        return {"reasoning_effort": "low"}
    if modelo.startswith("qwen/qwen3"):
        return {"reasoning_effort": "none"}
    return {}


class ErroProvedor(Exception):
    pass


class ClienteDiretor:
    def __init__(self, log=print):
        self.log = log
        self.chave = os.environ.get("GROQ_API_KEY", "").strip()
        self.base = os.environ.get("GROQ_BASE_URL", BASE_PADRAO).rstrip("/")
        self.modelos = [m.strip() for m in os.environ.get("GROQ_MODELOS", MODELOS_PADRAO).split(",")
                        if m.strip()]
        self.timeout = float(os.environ.get("DIRETOR_TIMEOUT", "8"))
        self.espera_max = float(os.environ.get("DIRETOR_ESPERA_429_MAX", "4"))
        self.geladeira = float(os.environ.get("DIRETOR_GELADEIRA_S", "60"))
        self.gelado_ate = {}            # modelo -> instante em que volta (429)
        self.desligado_ate = 0.0        # chave recusada (401/403)
        if not self.chave:
            self.log("[cliente] GROQ_API_KEY vazia no .env: so a IA padrao vai dirigir.")

    def pedir(self, mensagens, validar):
        """Percorre os modelos ate 'validar(texto)' aceitar uma resposta.
        Devolve (resultado, 'groq/modelo') ou (None, None)."""
        if not self.chave or time.time() < self.desligado_ate:
            return None, None
        for modelo in self.modelos:
            if time.time() < self.gelado_ate.get(modelo, 0):
                continue
            try:
                texto = self._chamar(modelo, mensagens)
                return validar(texto), f"groq/{modelo}"
            except ErroProvedor as e:
                self.log(f"[cliente] groq/{modelo}: {e}")
                if time.time() < self.desligado_ate:
                    break
            except ValueError as e:              # JSON invalido / fora das regras
                self.log(f"[cliente] groq/{modelo}: resposta invalida ({e})")
        return None, None

    def _chamar(self, modelo, mensagens, tentativa=0):
        corpo = {
            "model": modelo,
            "messages": mensagens,
            "temperature": 0.7,
            "max_tokens": 1024,
            "response_format": {"type": "json_object"},
            **extras_do_modelo(modelo),
        }
        req = urllib.request.Request(
            f"{self.base}/chat/completions",
            data=json.dumps(corpo).encode(),
            headers={
                "Authorization": f"Bearer {self.chave}",
                "Content-Type": "application/json",
                "User-Agent": "doom-ai-director/0.1",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                dados = json.loads(r.read().decode())
            return dados["choices"][0]["message"]["content"] or ""
        except urllib.error.HTTPError as e:
            if e.code == 429:
                espera = _retry_after(e)
                if espera <= self.espera_max and tentativa == 0:
                    self.log(f"[cliente] groq/{modelo}: 429, esperando {espera:.1f}s")
                    time.sleep(espera)
                    return self._chamar(modelo, mensagens, tentativa + 1)
                pausa = max(espera, self.geladeira)
                self.gelado_ate[modelo] = time.time() + pausa
                raise ErroProvedor(f"429 (limite): modelo pausado por {pausa:.0f}s")
            if e.code in (401, 403):
                self.desligado_ate = time.time() + 3600
                raise ErroProvedor(f"HTTP {e.code}: chave recusada, Groq desligada por 1h")
            raise ErroProvedor(f"HTTP {e.code}")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise ErroProvedor(f"rede: {e}")
        except (KeyError, IndexError, json.JSONDecodeError) as e:
            raise ErroProvedor(f"resposta fora do formato OpenAI: {e}")


def _retry_after(erro):
    valor = erro.headers.get("retry-after") if erro.headers else None
    try:
        return max(0.5, float(valor))
    except (TypeError, ValueError):
        return 2.0
