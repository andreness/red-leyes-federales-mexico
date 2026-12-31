"""Red de leyes, paso 2: dos lecturas de cada PDF con pdftotext (con y sin acomodo de página).

La primera sirve para separar artículos; la segunda, independiente del acomodo, para comprobar los problemas.
"""
import concurrent.futures as cf
import json
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SAL = RAIZ / "datos/red/texto"


def una(x):
    for modo, op in (("a", ["-layout"]), ("b", ["-raw"])):
        p = SAL / f"{x['id']}.{modo}.txt"
        if not p.exists():
            subprocess.run(["pdftotext", "-enc", "UTF-8", *op, str(RAIZ / x["archivo"]), str(p)], check=True, capture_output=True)
    return x["id"], (SAL / f"{x['id']}.a.txt").stat().st_size


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    SAL.mkdir(parents=True, exist_ok=True)
    leyes = json.loads((RAIZ / "fuentes/leyes.json").read_text("utf-8"))["leyes"]
    with cf.ThreadPoolExecutor(8) as ex:
        t = list(ex.map(una, leyes))
    print(len(t), "leyes;", sum(n for _, n in t) // 10**6, "MB de texto; casi vacías:", [i for i, n in t if n < 3000])


if __name__ == "__main__":
    main()
