"""Red de leyes, paso 1: catálogo oficial y descarga de las leyes federales vigentes.

  python -I scripts/r1_catalogo.py

Lee la lista de la Cámara de Diputados, descarga cada PDF una sola vez y anota dirección, fecha y huella
en fuentes/leyes.json. Un PDF ya descargado solo se reemplaza si su huella no es la anotada.
"""
import concurrent.futures as cf
import datetime as dt
import hashlib
import html
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BASE = "https://www.diputados.gob.mx/LeyesBiblio/"
CARPETA = RAIZ / "fuentes" / "leyes"
SALIDA = RAIZ / "fuentes" / "leyes.json"
INDICE = RAIZ / "fuentes" / "indice_leyes.htm"
ABROGADAS = RAIZ / "fuentes" / "indice_abrogadas.htm"


def baja(url, intentos=4):
    for i in range(intentos):
        try:
            pet = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(pet, timeout=120) as r:
                return r.read(), r.headers.get("Last-Modified")
        except Exception:
            if i == intentos - 1:
                raise
            time.sleep(3 * (i + 1))


def limpia(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def filas(pagina):
    return re.findall(r"<tr.*?</tr>", pagina, re.S | re.I)


def catalogo(pagina):
    out = []
    for f in filas(pagina):
        pdf = re.findall(r'href="(pdf/[^/"]+\.pdf)"', f, re.I)
        ref = re.search(r'<a[^>]+href="ref/([^".]+)\.htm"[^>]*>(.*?)</a>', f, re.S | re.I)
        if not pdf or not ref:
            continue
        todo = limpia(f)
        resto = todo.split(limpia(ref.group(2)), 1)[-1]
        fechas = re.findall(r"(\d{2})/(\d{2})/(\d{4})", resto)
        clave = ref.group(1)
        out.append({"id": {"cpeum": "CPEUM", "lamp": "LAmp"}.get(clave, clave.upper()), "numero": todo.split()[0],
                    "nombre": limpia(ref.group(2)), "pdf": pdf[0], "ficha": resto.strip(),
                    "publicada": "-".join(reversed(fechas[0])) if fechas else None,
                    "abrogada": bool(re.search(r"Ley Abrogada", resto, re.I))})
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    CARPETA.mkdir(parents=True, exist_ok=True)
    for p, u in ((INDICE, "index.htm"), (ABROGADAS, "abroga.htm")):
        if not p.exists():
            p.write_bytes(baja(BASE + u)[0])
    cat = catalogo(INDICE.read_bytes().decode("cp1252", "replace"))
    ids = [c["id"] for c in cat]
    if len(ids) != len(set(ids)):
        raise SystemExit("claves repetidas: " + ", ".join(sorted({i for i in ids if ids.count(i) > 1})))
    previas = {x["id"]: x for x in json.loads(SALIDA.read_text("utf-8"))["leyes"]} if SALIDA.exists() else {}
    fijas = json.loads((RAIZ / "fuentes/manifiesto.json").read_text("utf-8"))["fuentes"]

    def una(c):
        reg = previas.get(c["id"])
        fijo = c["id"] in fijas and not (reg and reg["archivo"].startswith("fuentes/leyes/"))   # las dos leyes del mapa a detalle, mientras no se reformen
        p = RAIZ / "fuentes/originales" / f"{c['id']}.pdf" if fijo else CARPETA / f"{c['id']}.pdf"
        h = hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None
        if fijo and h and h != fijas[c["id"]]["sha256"]:
            raise SystemExit(f"{p}: la huella no coincide")
        if h and (fijo or not reg or h == reg["sha256"]):
            if reg:
                return reg
            mod = None
        else:
            cuerpo, mod = baja(BASE + c["pdf"])
            if not cuerpo.startswith(b"%PDF"):
                raise SystemExit(f"{c['pdf']}: la respuesta no es un PDF")
            h = hashlib.sha256(cuerpo).hexdigest()
            p.write_bytes(cuerpo)
        return {**c, "url": BASE + c["pdf"], "archivo": p.relative_to(RAIZ).as_posix(), "bytes": p.stat().st_size, "sha256": h,
                "http_last_modified": mod, "descargado": dt.datetime.now().astimezone().isoformat(timespec="seconds")}

    with cf.ThreadPoolExecutor(5) as ex:
        leyes = list(ex.map(una, cat))
    SALIDA.write_text(json.dumps({"indice": BASE + "index.htm", "leyes": leyes}, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"{len(leyes)} documentos, {sum(x['bytes'] for x in leyes) / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
