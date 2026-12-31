"""Etapa 2, comprobación aparte: no usa el separador, solo su resultado.

Vuelve a leer el PDF en otro modo (-simple2) y exige que el texto de cada
párrafo aparezca literal, completo y en el mismo orden que en la fuente.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
junto = lambda s: re.sub(r"\s+", "", s)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    nodos = json.loads((RAIZ / "datos" / "nodos.json").read_text("utf-8"))["nodos"]
    ids = {n["id"] for n in nodos}
    fallas = []
    if len(ids) != len(nodos):
        fallas.append("hay identificadores repetidos")
    fallas += [f"{n['id']}: padre inexistente" for n in nodos if n["padre"] and n["padre"] not in ids]
    # encabezados: ninguno quedó como texto de un artículo, y cada serie de títulos y capítulos es continua
    fallas += [f"{n['id']}: parece un encabezado leído como texto" for n in nodos
               if ".res" not in n["id"] and re.match(r"(?:T[ií]tulo|T[IÍ]TULO|Cap[ií]tulo|CAP[IÍ]TULO|Secci[oó]n)\s+[A-ZI]", n.get("texto", ""))]
    series = {}
    for n in nodos:
        if n["tipo"] in ("título", "capítulo", "sección", "parte"):
            series.setdefault((n["padre"], n["tipo"]), []).append(int(n["etiqueta"]))
    fallas += [f"{k}: numeración {v}" for k, v in series.items() if v != list(range(1, len(v) + 1))]
    print(f"{sum(map(len, series.values()))} títulos, capítulos, secciones y partes; series continuas: {all(v == list(range(1, len(v) + 1)) for v in series.values())}")
    for ley in ("CPEUM", "LAmp"):
        t = subprocess.run(["pdftotext", "-enc", "UTF-8", "-simple2", str(RAIZ / f"fuentes/originales/{ley}.pdf"), "-"],
                           capture_output=True, check=True).stdout.decode("utf-8").replace("\r", "")
        cuerpo = ""
        for pag in t.split("\f"):
            ls = [x for x in pag.split("\n") if x.strip()]
            if ls:
                k = next(i for i, x in enumerate(ls) if x.strip() == "Secretaría de Servicios Parlamentarios")
                cuerpo += "".join(ls[k + 1:-1])
        cuerpo, pos, n_ok = junto(cuerpo), 0, 0
        for n in nodos:
            if n["ley"] != ley or not (n.get("texto") or n.get("marcador")):
                continue
            s = junto(n.get("marcador", "") + n.get("texto", ""))
            i = cuerpo.find(s, pos)
            if i < 0:
                fallas.append(f"{n['id']}: no aparece literal y en orden")
            else:
                pos, n_ok = i + len(s), n_ok + 1
        print(f"{ley}: {n_ok} textos literales y en orden")
    print("FALLAS:" if fallas else "Sin fallas")
    print("\n".join(fallas[:40]))
    sys.exit(bool(fallas))


if __name__ == "__main__":
    main()
