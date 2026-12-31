"""Etapa 1: busca en los índices diarios del DOF decretos que toquen la CPEUM
o la Ley de Amparo desde la fecha de la última reforma de la LAmp
(la más antigua de las dos) hasta el corte. Recorre todas las ediciones.

Resultado: fuentes/cotejo_dof.json. Cada día queda como revisado, sin edición
o con error; un error nunca se cuenta como "sin reformas".
"""
import datetime as dt
import html
import json
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "fuentes" / "cotejo_dof.json"
BASE = "https://dof.gob.mx/index.php?year={:%Y}&month={:%m}&day={:%d}"
CONEXIONES = 8  # simultáneas; moderado para no cargar el servidor
NOTA = re.compile(r'<a[^>]*href="(/nota_detalle\.php\?codigo=[^"]+)"[^>]*>(.*?)</a>', re.S)
INTERES = re.compile(r"Constituci[oó]n Pol[ií]tica de los Estados Unidos Mexicanos|Ley de Amparo", re.I)
MODIFICA = re.compile(r"\b(reforma|adiciona|deroga|expide|abroga|fe de erratas|aclaraci[oó]n)", re.I)


def bajar(url):
    for intento in range(3):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except OSError as e:
            error = e
            time.sleep(3 * (intento + 1))
    raise error


def notas(pagina):
    for enlace, texto in NOTA.findall(pagina):
        titulo = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", texto)).split())
        yield "https://dof.gob.mx" + html.unescape(enlace), titulo


def revisar(dia):
    """Devuelve (día, estado, hallazgos) tras leer todas las ediciones del día."""
    url = BASE.format(dia, dia, dia)
    try:
        p = bajar(url)
        if "No hay datos para la fecha" in p:
            return dia, "sin edición", []
        vistas = dict(notas(p))
        eds = sorted(set(re.findall(r"edicion=([A-Z]+)", p)))
        for e in eds:
            vistas.update(notas(bajar(f"{url}&edicion={e}")))
    except OSError as e:
        return dia, f"ERROR: {e}", []
    if not vistas:
        return dia, "ERROR: página sin notas reconocibles", []
    return dia, f"revisado: {len(vistas)} notas, ediciones {eds or 'única'}", [
        {"fecha": str(dia), "titulo": t, "url": u}
        for u, t in vistas.items() if INTERES.search(t) and MODIFICA.search(t)]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    t0 = time.time()
    m = json.loads((RAIZ / "fuentes" / "manifiesto.json").read_text("utf-8"))
    inicio = min(dt.date.fromisoformat(f["ultima_reforma"]) for f in m["fuentes"].values())
    fin = dt.date.fromisoformat(m["corte"])
    fechas = [inicio + dt.timedelta(days=i) for i in range((fin - inicio).days + 1)]
    with ThreadPoolExecutor(CONEXIONES) as ex:
        res = list(ex.map(revisar, fechas))
    dias = {str(d): estado for d, estado, _ in res}
    hallazgos = [h for _, _, hs in res for h in hs]
    errores = {d: v for d, v in dias.items() if v.startswith("ERROR")}
    SALIDA.write_text(json.dumps({
        "desde": str(inicio), "hasta": str(fin),
        "consultado": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "errores": errores, "hallazgos": hallazgos, "dias": dias,
    }, ensure_ascii=False, indent=2) + "\n", "utf-8")
    print(f"{len(dias)} días, {sum(v.startswith('revisado') for v in dias.values())} revisados, "
          f"{sum(v == 'sin edición' for v in dias.values())} sin edición, {len(errores)} errores, "
          f"{time.time() - t0:.0f} s")
    for h in hallazgos:
        print(h["fecha"], "|", h["titulo"], "|", h["url"])
    for d, v in errores.items():
        print(d, v)


if __name__ == "__main__":
    main()
