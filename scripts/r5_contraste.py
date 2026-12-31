"""Mide el extractor de la red contra la auditoría fina de la Constitución y la Ley de Amparo (cuerpo, por artículo)."""
import collections, json, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
R = Path(__file__).resolve().parent.parent
N = {n["id"]: n for n in json.loads((R / "datos/nodos.json").read_text("utf-8"))["nodos"]}
def art(i):
    while i and N[i]["tipo"] != "artículo": i = N[i]["padre"]
    return i and i.split(".")[0] + ".art" + N[i]["etiqueta"]
fina, red = collections.defaultdict(set), collections.defaultdict(set)
for r in json.loads((R / "datos/remisiones.json").read_text("utf-8"))["remisiones"]:
    if r["zona"] == "cuerpo" and r["clase"] == "disposición" and r["candidatos"] and "artículo" in r["ruta"].lower() + r["fragmento"].lower():
        o = art(r["origen"])
        for c in r["candidatos"]:
            if art(c) and art(c) != o: fina[(o, art(c))].add(r["fragmento"])
for r in json.loads((R / "datos/red/remisiones.json").read_text("utf-8")):
    if r["art"].split(".")[0] in ("CPEUM", "LAmp") and r["candidatos"] and ".art" in r["candidatos"][0] and r["candidatos"][0].split(".")[0] in ("CPEUM", "LAmp") and r["candidatos"][0] != r["art"]:
        red[(r["art"], r["candidatos"][0])].add(r["fragmento"])
a, b = set(fina), set(red)
print(f"enlaces entre artículos: auditoría fina {len(a)}, red {len(b)}, en ambas {len(a & b)}")
print("faltan en la red:", [(k, list(fina[k])[:1]) for k in sorted(a - b)][:40])
print("solo en la red:", [(k, list(red[k])[:1]) for k in sorted(b - a)][:40])
