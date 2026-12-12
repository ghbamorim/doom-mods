"""Empacota src/ em coopfinder.pk3 (na pasta deste mod) (zip com barras '/', como o GZDoom espera).

    python tools/build.py
"""
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
OUT = ROOT / "coopfinder.pk3"

files = sorted(p for p in SRC.rglob("*") if p.is_file())
OUT.parent.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for p in files:
        z.write(p, p.relative_to(SRC).as_posix())
    z.write(ROOT / "LEIAME.txt", "LEIAME.txt")
print(f"{OUT} ({OUT.stat().st_size} bytes, {len(files) + 1} arquivos)")
