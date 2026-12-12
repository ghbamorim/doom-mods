"""Gera os sons do Coop Finder (WAV 16-bit mono 22050 Hz) em src/sounds/.

    python tools/gerar_sons.py
"""
import math
import struct
import wave
from pathlib import Path

RATE = 22050
OUT = Path(__file__).resolve().parent.parent / "src" / "sounds"


def tone(freq, dur, vol=0.5, fade=0.01):
    n = int(RATE * dur)
    f = int(RATE * fade)
    out = []
    for i in range(n):
        env = min(1.0, i / f if f else 1.0, (n - i) / f if f else 1.0)
        # onda quadrada suavizada (soma de harmonicos impares) = som de "radio"
        s = sum(math.sin(2 * math.pi * freq * k * i / RATE) / k for k in (1, 3, 5))
        out.append(s * 0.7 * vol * env)
    return out


def silence(dur):
    return [0.0] * int(RATE * dur)


def save(name, samples):
    OUT.mkdir(parents=True, exist_ok=True)
    with wave.open(str(OUT / name), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(
            struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767)) for s in samples))


# Chamado: tres bipes subindo, repetidos duas vezes
ping = []
for _ in range(2):
    ping += tone(880, 0.09) + silence(0.03) + tone(1175, 0.09) + silence(0.03) \
        + tone(1568, 0.14) + silence(0.12)
save("cfping.wav", ping)

# Localizar: varredura curta tipo radar
scan = []
n = int(RATE * 0.35)
for i in range(n):
    t = i / RATE
    freq = 500 + 1400 * (i / n)
    env = min(1.0, i / 200, (n - i) / 2000)
    scan.append(math.sin(2 * math.pi * freq * t) * 0.35 * env)
save("cfscan.wav", scan)

# Renascer perto do aliado
save("cfspawn.wav", tone(660, 0.08) + tone(990, 0.16))
print("Sons gerados em", OUT)
