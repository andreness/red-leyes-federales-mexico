"""Etapa 3: comprueba que ninguna cita múltiple quede incompleta.

No usa el lector de e3_remisiones.py. Vuelve a leer cada fragmento con reglas
propias y más simples, y exige que cada número, letra u ordinal del texto tenga
su destino. Revisa también los plurales, las cantidades expresas ("dos párrafos
anteriores") y si la lista sigue después del fragmento.
Termina con error si algo falta.
"""
import collections
import json
import re
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
UNI = "primer segund tercer cuart quint sext septim octav noven".split()
DEC = "decim vigesim trigesim cuadragesim quincuagesim".split()
ROM = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
PLURAL = r"\b(?:articulos|fracciones|incisos|parrafos|apartados|bases|transitorios|numerales|preceptos)\b"


def llano(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower()


def romano(s):
    v = [ROM[c] for c in s]
    return sum(-a if a < b else a for a, b in zip(v, v[1:] + [0]))


def ordinal(w):
    """Valor de una palabra ordinal, o None."""
    w = w.replace(" ", "")
    if re.fullmatch(r"(ante)?penultim[oa]|ultim[oa]s?|unico", w):
        return {"a": -3, "p": -2, "u": -1}[w[0]] if w != "unico" else 0
    for i, d in enumerate(DEC, 1):
        if w.startswith(d):
            u = next((k for k, x in enumerate(UNI, 1) if re.match(r"(?:[oa]s?)?" + x, w[len(d):])), 0)
            return 10 * i + u
    return next((k for k, x in enumerate(UNI, 1) if re.fullmatch(x + r"([oa]s?)?", w)), None)


def etiquetas(frag):
    """Etiquetas escritas en el fragmento, con los rangos desplegados: {('n', 107), ('r', 10), ('l', 'c')}"""
    frag = re.sub(r"\bpor lo que (?:se refiere|hace) [^;]*?(?=\s+y\s+[XVI\d]+\s*[;,])", " ", frag)
    frag = re.sub(r"(Constituci[oó]n|Ley|C[oó]digo|Decreto|Reglamento)\b.*$", " ", frag) if not re.search(r"Ley y \d", frag) else frag
    piezas = []
    rx = re.compile(r"(\d+)\s?[oº°]?\.?(?:\s?([Bb]is(?:\s\d)?))?|\b(Bis \d)\b|\b((?-i:[IVXLC]+)(?:-(?-i:[A-ZÑ])\b)?(?:\s?Bis)?)(?![a-zñ\w])|\b(l{2,3})\b|(?<![\wáéíóú])[\"“']?([a-zñ])[\"”']?\)|"
                    r"(?:[Aa]partados?|APARTADOS?|(?<=[a-z]\s[A-Z]\s)y|(?<=[A-Z]\s)y)\s+[\"“']?((?-i:[A-Z]))\b|(?:fracci[oó]n|inciso)\s+[\"“']?([A-J])\b(?!\w)|"
                    r"\b((?:d[eé]cim|vig[eé]sim|trig[eé]sim|cuadrag[eé]sim|quincuag[eé]sim)[oa]s?\s(?:primer|segund|tercer|cuart|quint|sext|s[eé]ptim|octav|noven)[oa]?|[a-záéíóú]{4,})\b", re.I)
    for m in rx.finditer(frag):
        num, bis, bis_solo, rom, eles, letra, apart, frlet, palabra = m.groups()
        v = None
        if num:
            v = ("n", int(num), (bis or "").lower().replace(" ", ""))
        elif bis_solo:
            base = next((q[0] for q in reversed(piezas) if q[0][0] == "n"), None)
            v = ("n", base[1], bis_solo.lower().replace(" ", "")) if base else None
        elif rom and rom[0].isupper() and re.match(r"[IVXLC]+", rom):
            if len(rom) == 1 and rom in "CDLIVX" and re.search(r"(?i)apartado\s*$", frag[:m.start()]):
                v = ("l", rom.lower())
            else:
                c = re.match(r"([IVXLC]+)(.*)", rom)
                v = ("r", romano(c[1]), c[2].lower().replace(" ", ""))
        elif eles:
            v = ("r", len(eles), "")
        elif letra or apart or frlet:
            v = ("l", (letra or apart or frlet).lower())
        elif palabra:
            o = ordinal(llano(palabra))
            v = ("o", o) if o is not None else None
        if v:
            piezas.append((v, m.start(), m.end()))
    out = []
    for k, (v, a, _) in enumerate(piezas):
        if k:
            w, _, fin = piezas[k - 1]
            if re.fullmatch(r"\)?\s*al?\s+(?:la\s+|el\s+)?[\"“']?", frag[fin:a]) and v[0] == w[0]:
                if v[0] == "l":
                    out += [("l", chr(c)) for c in range(ord(w[1]) + 1, ord(v[1]))]
                else:
                    out += [(v[0], c, "") if v[0] != "o" else ("o", c) for c in range(w[1] + 1, v[1])]
        out.append(v)
    return out


def halladas(c):
    """Etiquetas presentes en las rutas registradas; cada una, con las rutas distintas que llegan a ella."""
    out, marca = collections.defaultdict(set), None
    for d in c["destinos"]:
        pasos = d["ruta"].split(", ")
        for k, paso in enumerate(pasos):
            marca = tuple(pasos[:k + 1])
            m = re.match(r"(\S+) (.+)", paso)
            if not m:
                continue
            nv, e = m[1], m[2]
            q = re.fullmatch(r"(-?\d+)(?: (Bis(?: \d)?))?", e)
            if q:
                n = int(q[1])
                out["n", n, (q[2] or "").lower().replace(" ", "")].add(marca)
                out["o", n].add(marca)
            q = re.fullmatch(r"([IVXLC]+)(-[A-ZÑ]|Bis)?", e)
            if q and nv in ("fracción", "base"):
                out["r", romano(q[1]), (q[2] or "").lower()].add(marca)
            if e == "Único":
                out["o", 0].add(marca)
            if len(e) == 1 and e.isalpha():
                out["l", e.lower()].add(marca)
            if nv == "transitorio" and e.isdigit():
                out["n", int(e), ""].add(marca)
    return out


def limite_mal(c, N, hijos):
    """En «anteriores» y «siguientes» en plural: destinos hermanos, seguidos y hasta el extremo que dice la regla."""
    lim = [x for x in c["limites"] if not x.startswith(("uno", "indeterminado"))]
    if not lim or not re.search(r"(?i)anterior|siguiente|anteced|preceden|subsecuen", c["fragmento"]) or re.search(r"\) y|\by\b", c["fragmento"]):
        return None
    ids = [d["candidatos"][0] for d in c["destinos"] if len(d["candidatos"]) == 1]
    if len(ids) != len(c["destinos"]):
        return "algún destino del plural no es único"
    if len({N[i]["padre"] for i in ids}) != 1 or len({N[i]["tipo"] for i in ids}) != 1:
        return "los destinos no son de la misma lista"
    serie = [h for h in hijos[N[ids[0]]["padre"]] if N[h]["tipo"] == N[ids[0]]["tipo"]]
    a, b = serie.index(ids[0]), serie.index(ids[-1])
    if serie[a:b + 1] != ids:
        return "hay un salto entre los destinos"
    sube = bool(re.search(r"(?i)anterior|anteced|preceden", c["fragmento"]))
    propio, i = None, c["origen"]                                   # posición de quien cita dentro de esa lista
    while i:
        if i in serie:
            propio = serie.index(i)
        i = N[i]["padre"]
    if propio is None:                                              # quien cita está fuera de la lista: vale el elemento más cercano
        orden = list(N)
        yo = orden.index(c["origen"])
        antes = [k for k, h in enumerate(serie) if orden.index(h) < yo]
        propio = len(antes) if sube else len(antes) - 1
    if propio is not None and (b + 1 if sube else a - 1) != propio:
        return "los destinos no empiezan junto a quien cita"
    if "toda" in lim[0] or "misma lista" in lim[0] or "completa" in lim[0]:
        if sube and a != 0 or not sube and b != len(serie) - 1:
            return "no llega al extremo de la lista"
    return None


def revisar(c, texto, N, hijos):
    """Avisos de una cita."""
    f, t, n, av = c["fragmento"], texto[c["origen"]], len(c["destinos"]), []
    pide, tiene = etiquetas(f), halladas(c)
    faltan = [e for e, v in collections.Counter(pide).items() if len(tiene.get(e, ())) < v]
    if faltan:
        av.append(f"etiquetas sin destino: {faltan}")
    ll = llano(f)
    card = re.search(r"\b(dos|tres|cuatro|cinco)\s+(?:" + PLURAL[2:-2] + r")", ll)
    if card and n != {"dos": 2, "tres": 3, "cuatro": 4, "cinco": 5}[card[1]]:
        av.append(f"dice «{card[1]}» y hay {n}")
    posibles = sum(max(1, len(d["candidatos"])) for d in c["destinos"])
    if re.search(PLURAL, ll.replace("de los articulos transitorios", "")) and posibles < 2:
        av.append("está en plural y tiene un solo destino")
    sigue = re.match(r"\s*,?\s*(?:y|e|o|ó|al?)\s+(?:(?:el|la|los|las)\s+)?(?:\d+\b(?!\s+de\s+[a-z]+\s+de)|[IVXLC]+\b(?!\s*[a-z]{3})|[a-z]\)|Bis\b|anterior|siguiente)", t[c["fin"]:c["fin"] + 40])
    if sigue:
        av.append(f"la lista parece seguir: «{t[c['fin']:c['fin'] + 40]}»")
    if re.search(r"\b(este|esta|presente) \w+ y\b", f) and n < 2:
        av.append("«este ... y ...» con un solo destino")
    m = limite_mal(c, N, hijos)
    return av + ([m] if m else [])


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    nodos = json.loads((RAIZ / "datos/nodos.json").read_text("utf-8"))["nodos"]
    N = {n["id"]: n for n in nodos}
    texto = {i: n.get("texto", "") for i, n in N.items()}
    hijos = {}
    for n in nodos:
        hijos.setdefault(n["padre"], []).append(n["id"])
    revisados = json.loads((RAIZ / "parametros/alcance.json").read_text("utf-8"))["avisos_revisados"]
    citas = [c for c in json.loads((RAIZ / "datos/citas.json").read_text("utf-8"))["citas"] if c["clase"] == "disposición"]
    varias = [c for c in citas if len(c["destinos"]) > 1]
    etqs = sum(len(etiquetas(c["fragmento"])) for c in citas)
    todos = [(c, m) for c in citas for m in revisar(c, texto, N, hijos)]
    fallas = [(c, m) for c, m in todos if f"{c['origen']}: {c['fragmento']}" not in revisados]
    # prueba del propio comprobador: se quita un destino cada vez y debe avisar
    quitas = [(c, k) for c in varias for k in range(len(c["destinos"]))]
    ciegas = [(c, k) for c, k in quitas if len(revisar({**c, "destinos": c["destinos"][:k] + c["destinos"][k + 1:]}, texto, N, hijos)) <= len(revisar(c, texto, N, hijos))]
    print(f"prueba del comprobador: detecta {len(quitas) - len(ciegas)} de {len(quitas)} destinos quitados")
    for c, k in ciegas:
        print("    no detecta:", c["id"], c["origen"], "«" + c["fragmento"][:110] + "»", c["destinos"][k]["ruta"])
    print(f"{len(citas)} citas a disposiciones; {len(varias)} con varios destinos; {etqs} etiquetas comprobadas; {len(fallas)} avisos")
    for c, m in fallas:
        print(f"  {c['id']} {c['origen']}: «{c['fragmento'][:140]}» -> {m}")
    (RAIZ / "datos/reporte_completitud.json").write_text(json.dumps(
        {"citas": len(citas), "con_varios_destinos": len(varias), "etiquetas": etqs,
         "avisos": [{"cita": c["id"], "origen": c["origen"], "fragmento": c["fragmento"], "aviso": m} for c, m in todos],
         "destinos_quitados_en_prueba": len(quitas), "detectados": len(quitas) - len(ciegas)}, ensure_ascii=False, indent=1) + "\n", "utf-8")
    return len(fallas)


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
