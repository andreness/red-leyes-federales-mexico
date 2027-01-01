"""Doble lectura: compara la base (leída de los PDF) con las versiones Word que publica la Cámara: nombre y última reforma de cada ley,
texto y fecha de cada artículo, y transitorios.

  python base/doble.py [--carpeta CARPETA] [CLAVE ...]

Son dos archivos oficiales distintos y se leen con programas distintos (Poppler y LibreOffice): si el texto coincide letra por letra,
es muy difícil que la lectura esté mal. No descarta un error que la propia Cámara haya puesto en los dos.
Escribe base/doble.json y termina con código 1 si aparece una diferencia que no estaba en la comparación anterior.
Necesita LibreOffice (soffice). --carpeta conserva los Word descargados para no bajarlos otra vez.
"""
import collections
import concurrent.futures as cf
import datetime as dt
import difflib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

BASE = Path(__file__).resolve().parent
sys.path[:0] = [str(BASE), str(BASE.parent / "scripts")]
import actualizar as ac  # noqa: E402
import leer  # noqa: E402
import r3_articulos as r3  # noqa: E402

SALIDA = BASE / "doble.json"
RE_FECHA = re.compile(r"\d\d-\d\d-\d{4}")
NOTAS = set("dof fe de erratas al del la el las los articulo artículo párrafo fracción inciso reformado reformada adicionado adicionada derogado derogada recorrido "
            "actualizada actualizadas compilada compiladas cantidad cantidades multa multas cuota cuotas y por resolución miscelánea fiscal en con se suprimen incisos mismo d e publicada publicado notificada notificado para efectos legales".split())
RE_RESTO = re.compile(r"\(?(?:Ed\. ?Vesp|en la porci[oó]n normativa)", re.I)  # final de una nota que quedó en otro renglón


def letras(s):
    return re.sub(r"[\W_]+", "", s).lower()


def es_nota(l):
    return bool(r3.es_nota(l) or RE_RESTO.match(l) or r3.RE_CORTE1.match(l) and "SCJN" in l
                or RE_FECHA.search(l) and all(p.lower() in NOTAS for p in re.findall(r"[^\W\d_]+", l)))


def word(txt):
    """-> ({artículo: [párrafos sin notas]}, {artículo: fechas de sus notas}, portada, transitorios) de la versión Word convertida a texto.

    Ahí cada párrafo viene completo en un renglón."""
    L = [(1, re.sub(r"[\t\xa0]", " ", l).strip("\ufeff\x0c ")) for l in txt.split("\n")]
    fin = r3.corta_cuerpo(L)
    cab, out, fechas, act = r3.encabezados(L[:fin])[0], {}, collections.defaultdict(set), None
    for i, (_, l) in enumerate(L[:fin]):
        if i in cab:
            act = cab[i][0]
            out[act] = [l[cab[i][1]:]]
            fechas[act] |= set(RE_FECHA.findall(l))
        elif act is not None and l:
            if es_nota(l):
                fechas[act] |= set(RE_FECHA.findall(l))
            else:
                out[act].append(l)
    return out, fechas, " ".join(l for _, l in L[:min(cab)]), " ".join(l for _, l in L[fin:])


def generales(ley, portada, trans):
    """Lo que no es texto de un artículo: nombre, última reforma y transitorios."""
    out, d = [], lambda f: f and "-".join(reversed(f.split("-")))
    if letras(ley["nombre"]) not in letras(portada):
        out.append({"et": "", "tipo": "nombre distinto", "pdf": ley["nombre"], "word": portada[:200]})
    m = re.search(r"[ÚU]ltimas? reformas? publicadas?\D{0,12}(\d\d-\d\d-\d{4})", portada, re.I)
    p = re.search(r"publicad[oa]s? en el Diario Oficial de la Federaci[oó]n (?:el )?(?:d[ií]a )?(\d+)\D{0,3} de (\w+) (?:del? )?(\d{4})", portada, re.I)
    fecha = m[1] if m else f"{int(p[1]):02}-{leer.MESES.get(p[2].lower(), 0):02}-{p[3]}" if p else None
    if fecha != d(ley["reforma"]):
        out.append({"et": "", "tipo": "última reforma distinta", "pdf": d(ley["reforma"]), "word": fecha})
    w, suma = letras(trans), None
    for n, t in enumerate(ley["transitorios"], 1):
        x = letras(" ".join(t["texto"]))
        if x not in w:
            suma = suma or collections.Counter(w[i:i + 12] for i in range(len(w)))
            falta = sum(x[i:i + 12] not in suma for i in range(0, max(1, len(x) - 11)))
            out.append({"et": "", "tipo": "transitorios con diferencias", "bloque": n, "decreto": t["publicado"], "letras": len(x), "tramos_sin_pareja": falta})
    return out


def rotulo(s):
    return bool(re.match(r"(?:se ?deroga)?(?:libro|t[ií]tulo|cap[ií]tulo|secci[oó]n|apartado)", s))


def compara(ley, txt):
    """Artículos que no coinciden: [{et, tipo, pdf, word}]. Los títulos de capítulo que siguen al artículo no cuentan."""
    W, fechas, portada, trans = word(txt)
    out = generales(ley, portada, trans)
    divs = sorted({letras(x) for a in ley["articulos"] for d in a["lugar"].split(" / ") for x in (d, *d.split(", ", 1)) if len(letras(x)) > 3}, key=len, reverse=True)
    for a in ley["articulos"]:
        et, p = a["et"], letras(a["texto"])
        if et not in W:
            out.append({"et": et, "tipo": "no está en el Word"})
            continue
        if a["dof"] and "-".join(reversed(a["dof"].split("-"))) not in fechas[et]:
            out.append({"et": et, "tipo": "fecha de reforma distinta", "pdf": a["dof"], "word": ", ".join(sorted(fechas[et]))[:200]})
        w = letras(" ".join(W[et]))
        if p == w:
            continue
        if w.startswith(p):
            resto = w[len(p):]
            for d in [*divs, *map(letras, a["rotulos"])]:
                resto = resto.replace(d, "") if d else resto
            if not resto or rotulo(resto):
                continue
            out.append({"et": et, "tipo": "el Word trae texto de más al final", "pdf": "", "word": resto[:300]})
            continue
        if collections.Counter(p) == collections.Counter(w):
            out.append({"et": et, "tipo": "mismo texto en otro orden (tabla)"})
            continue
        if len(p) * len(w) > 4e7:
            difieren = sum((collections.Counter(p) - collections.Counter(w)).values()) + sum((collections.Counter(w) - collections.Counter(p)).values())
            out.append({"et": et, "tipo": "tabla extensa", "letras": len(p), "difieren": difieren})
            continue
        op = [(p[i:j], w[k:n]) for t, i, j, k, n in difflib.SequenceMatcher(None, p, w, False).get_opcodes() if t != "equal"]
        if all(not x and (rotulo(y) or y in divs) for x, y in op):
            continue
        out.append({"et": et, "tipo": "texto distinto", "pdf": " … ".join(x for x, _ in op if x)[:300], "word": " … ".join(y for _, y in op if y)[:300]})
    tiene = {a["et"] for a in ley["articulos"]}
    out += [{"et": et, "tipo": "está en el Word y no en la base", "word": letras(" ".join(x))[:200]} for et, x in W.items() if et not in tiene]
    return out


def una(t):
    k, carpeta = t
    d = json.loads((ac.LEYES / f"{k}.json").read_text("utf-8"))
    return k, len(d["articulos"]), compara(d, (carpeta / f"{k}.txt").read_text("utf-8"))


def convierte(t):
    n, docs, carpeta = t
    if docs:
        subprocess.run(["soffice", f"-env:UserInstallation=file://{carpeta}/perfil{n}", "--headless", "--convert-to", "txt:Text (encoded):UTF8", "--outdir", str(carpeta), *map(str, docs)],
                       check=True, capture_output=True, timeout=1500)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args, tmp = sys.argv[1:], tempfile.TemporaryDirectory()
    carpeta = Path(tmp.name)
    if args[:1] == ["--carpeta"]:
        carpeta, args = Path(args[1]).resolve(), args[2:]
        carpeta.mkdir(parents=True, exist_ok=True)
    pag = ac.pide(ac.r1.BASE + "index.htm")[0].decode("cp1252", "replace")
    doc = {}
    for f in ac.r1.filas(pag):
        if (c := ac.r1.catalogo(f)) and (m := re.search(r'href="(doc/[^"]+)"', f, re.I)):
            doc[c[0]["id"]] = m[1].replace(" ", "%20")
    est = json.loads(ac.ESTADO.read_text("utf-8"))
    ids = args or [k for k, v in est["leyes"].items() if v["vigente"] and k not in est["por_revisar"]]
    sin = [k for k in ids if k not in doc]

    def trae(k):
        if not (carpeta / f"{k}.doc").exists():
            (carpeta / f"{k}.doc").write_bytes(ac.pide(ac.r1.BASE + doc[k])[0])

    ids = [k for k in ids if k in doc]
    with cf.ThreadPoolExecutor(5) as ex:
        list(ex.map(trae, ids))
    faltan = [carpeta / f"{k}.doc" for k in ids if not (carpeta / f"{k}.txt").exists()]
    with cf.ThreadPoolExecutor(4) as ex:
        list(ex.map(convierte, [(n, faltan[n::4], carpeta) for n in range(4)]))
    with cf.ProcessPoolExecutor() as ex:
        R = list(ex.map(una, [(k, carpeta) for k in ids]))
    antes = {(k, x["et"], x["tipo"]) for k, L in json.loads(SALIDA.read_text("utf-8"))["diferencias"].items() for x in L} if SALIDA.exists() else set()
    dif = {k: L for k, _, L in R if L}
    total = sum(n for _, n, _ in R)
    n = len({(k, x["et"]) for k, L in dif.items() for x in L if x["et"] and not x["tipo"].startswith("está en")})
    nuevas = [(k, x) for k, L in dif.items() for x in L if (k, x["et"], x["tipo"]) not in antes]
    if not args:
        ac.escribe(SALIDA, {"revisado": dt.datetime.now(ZoneInfo("America/Mexico_City")).isoformat(timespec="minutes"), "leyes": len(R), "sin_word": sin, "articulos": total,
                            "coinciden": total - n, "diferencias": dif})
    print(f"{len(R)} leyes, {total} artículos: {total - n} coinciden letra por letra, {n} con alguna diferencia", dict(collections.Counter(x["tipo"] for L in dif.values() for x in L)))
    for k, x in nuevas[:60]:
        print("NUEVA DIFERENCIA", k, x)
    raise SystemExit(1 if nuevas and antes else 0)


if __name__ == "__main__":
    main()
