"""Lee con Blood Browser (sin abrir un navegador normal) las páginas oficiales y las compara con la base.

  python base/paginas.py [RUTA DE blood-browser]

Revisa el índice de la Cámara (nombre y fecha de cada ley) y la página del DOF de cada decreto pendiente (título y fecha).
Es una lectura independiente de la diaria, que toma los archivos directamente. No corre en GitHub Actions a propósito:
Blood Browser es nuevo y no tiene auditoría de seguridad, así que no debe ejecutarse donde haya contraseñas o permisos de escritura.
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

INDICE = "https://www.diputados.gob.mx/LeyesBiblio/index.htm"


def letras(s):
    return re.sub(r"[\W_]+", "", s).lower()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    bb = sys.argv[1] if len(sys.argv) > 1 else shutil.which("blood-browser")
    if not bb:
        raise SystemExit("No encuentro blood-browser: instálalo con npm install -g --ignore-scripts @context-dot-dev/blood-browser@0.1.14")
    est = json.loads((Path(__file__).resolve().parent / "estado.json").read_text("utf-8"))
    espera = {INDICE: [(k, (v["nombre"], v["ficha"])) for k, v in est["leyes"].items() if v["vigente"]]}
    for d in est["decretos"]:
        espera[d["url"]] = [(f"DOF {d['codigo']}", (d["titulo"], "Publicado el: " + "-".join(reversed(d["fecha"].split("-")))))]
    with tempfile.TemporaryDirectory() as t:
        urls = Path(t) / "urls.txt"
        urls.write_text("\n".join(espera) + "\n", "utf-8")
        r = subprocess.run([bb, "text", "--urls-file", str(urls), "-j", "4"], capture_output=True, timeout=600)
    pags = {}
    for l in r.stdout.decode("utf-8", "replace").splitlines():
        try:
            p = json.loads(l)
            pags[p["url"]] = letras(p.get("content") or "")
        except (ValueError, KeyError):
            pass
    mal = [f"{u}: no se pudo leer" for u in espera if not pags.get(u)]
    n = 0
    for u, L in espera.items():
        for quien, datos in L if pags.get(u) else []:
            n += 1
            mal += [f"{quien}: en la página no aparece «{x}»" for x in datos if letras(x) not in pags[u]]
    print(f"{len(pags)} de {len(espera)} páginas leídas, {n} fichas comparadas, {len(mal)} diferencias", *mal, sep="\n")
    raise SystemExit(1 if mal else 0)


if __name__ == "__main__":
    main()
