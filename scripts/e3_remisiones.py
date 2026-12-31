"""Etapa 3: extrae las remisiones con reglas de texto (sin modelos de IA).

Lee datos/nodos.json y escribe:
  datos/remisiones.json   una fila por destino citado
  datos/reporte_remisiones.json   menciones descartadas y sin cubrir

Una cita ("los artículos 103 y 107, fracción X, de la Constitución") produce
una fila por destino. Cada fila guarda todos los candidatos posibles; si no
hay ninguno, guarda la ruta que se buscó y hasta dónde sí existe.
Se leen artículos y transitorios. No se leen el preámbulo, las firmas ni el
texto dispositivo de los decretos ("Se reforma el artículo..."), que describe
cambios y no remite.
"""
import collections
import json
import re
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PARAM = json.loads((RAIZ / "parametros" / "alcance.json").read_text("utf-8"))
for _k in ("plural_anterior_sin_numero", "plural_siguiente_sin_numero", "articulos_en_plural_sin_numero"):
    if PARAM[_k] not in ("toda_la_lista", "contiguos", "indeterminado"):
        raise SystemExit(f"parametros/alcance.json: valor no reconocido en {_k}")
MESES = {m: i for i, m in enumerate("enero febrero marzo abril mayo junio julio agosto septiembre "
                                    "octubre noviembre diciembre".split(), 1)}


def llano(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c) or c == "\u0303").lower()


# ------------------------------------------------------------------ etiquetas

UNID = ["", "primer", "segund", "tercer", "cuart", "quint", "sext", "septim", "octav", "noven"]
DECE = ["", "decim", "vigesim", "trigesim", "cuadragesim", "quincuagesim"]
_u = r"(?:primer|segund|tercer|cuart|quint|sext|s[eé]ptim|octav|noven)(?:[oa]s?)?"
_d = r"(?:d[eé]cim|vig[eé]sim|trig[eé]sim|cuadrag[eé]sim|quincuag[eé]sim)"
ORD = rf"(?:(?:ante)?pen[uú]ltim[oa]|[uú]ltim[oa]s?|{_d}[oa]?s?\s?{_u}|{_d}[oa]s?|{_u}|[uú]nico)"
NUM = r"\d{1,3}(?!\d)(?:\s?[oº°](?![a-zñ])\.?)?(?:\s?[Bb]is(?:\s\d)?\b|-[A-Z]\b)?"
ROM = r"[IVXLC]+(?![a-zñA-Z])(?:-[A-ZÑ](?![a-zñ]))?(?:\s[Bb]is\b)?"
LET = r"(?:[\"“']?[a-zñ][\"”']?\)|[\"“'][a-zñA-Z][\"”']|[b-df-nñp-tv-xz](?=[\s,.;])|a(?=\s+del?\b))"
MAY = r"[\"“']?[A-Z](?![a-zñA-Z])[\"”']?\)?"


def orden(s):
    """Número de un ordinal; negativos cuentan desde el final. 'Único' = 0."""
    s = re.sub(r"\s+", "", llano(s))
    if s.startswith("unic"):
        return 0
    for pre, v in (("antepenultim", -3), ("penultim", -2), ("ultim", -1)):
        if s.startswith(pre):
            return v
    for i in range(len(DECE) - 1, 0, -1):
        if s.startswith(DECE[i]):
            r = s[len(DECE[i]):]
            r = r if r.startswith("octav") else re.sub(r"^[oa]", "", r)
            return 10 * i + next((k for k in range(1, 10) if r.startswith(UNID[k])), 0)
    return next((k for k in range(1, 10) if s.startswith(UNID[k])), None)


def romano(s):
    v = dict(I=1, V=5, X=10, L=50, C=100)
    return sum(-v[a] if v[a] < v.get(b, 0) else v[a] for a, b in zip(s, s[1:] + " "))


def a_romano(n):
    r = ""
    for v, t in ((100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= v:
            r, n = r + t, n - v
    return r


NIVEL = {"articulo": "art", "fraccion": "fr", "fraccione": "fr", "inciso": "inc", "apartado": "ap", "parrafo": "p",
         "base": "fr", "numeral": "num", "numerale": "num", "transitorio": "tr", "precepto": "art", "subinciso": "romi"}
KW = r"(?:art[ií]culos?\s+transitorios?(?=\s+(?:anterior|siguiente|primer|segund|tercer|cuart|quint|sext|s[eé]ptim|octav|noven|d[eé]cim))|(?<=siguiente )art[ií]culo\s+transitorio|art[ií]culos?|fracci[oó]n(?:es)?|incisos?|apartados?|p[aá]rrafos?|bases?|numeral(?:es)?|transitorios?|preceptos?)"
NOMBRE = {"art": "artículo", "fr": "fracción", "inc": "inciso", "ap": "apartado", "p": "párrafo", "num": "numeral", "tr": "transitorio",
          "romi": "subinciso"}


def nom(u):
    return "base" if u.get("base") else NOMBRE[u["nv"]]


NOMBRES_OK = {"art": ("artículo", "transitorio"), "tr": ("transitorio",), "fr": ("fracción",), "inc": ("inciso",), "ap": ("apartado",),
              "p": ("párrafo",), "num": ("numeral",), "romi": ("subinciso",)}


def nivel(palabra):
    w = llano(palabra)
    if "transitorio" in w:
        return "tr"
    return NIVEL.get(w) or NIVEL.get(w[:-1]) or NIVEL.get(w[:-2])


SEPL = r"(?:\s*,\s*en\s+materia\s+\w+,\s+(?=\d)|\s*,\s*(?:y|e|o|ó|u|y/o)\s+|\s*,\s*|\s+(?:y/o|y|e|o|ó|u|ni)\s+(?:el\s+|la\s+)?|\s+al?\s+(?:la\s+|el\s+)?)"


def lista(texto, i, rx):
    """Lee 'X, Y y Z' o 'X a Z' desde i. Devuelve [(etiqueta, es_fin_de_rango)], fin."""
    m = re.compile(rx, re.I if rx is ORD else 0).match(texto, i)
    if not m:
        return [], i
    out, i = [(m[0], False)], m.end()
    while True:
        b = re.compile(r"\s+[ye]\s+([Bb]is\s\d)\b").match(texto, i) if rx is NUM and "bis" in out[-1][0].lower() else None
        if b:                                                       # "41 Bis y Bis 1"
            out.append((re.match(r"\d+", out[-1][0])[0] + " " + b[1], False))
            i = b.end()
            continue
        s = re.compile(SEPL if rx is not NUM else SEPL[:-1] + r"|\s*;\s*(?:y\s+)?)").match(texto, i)
        if not s:
            break
        m = re.compile(rx, re.I if rx is ORD else 0).match(texto, s.end())
        if not m:
            break
        if rx is ORD and re.match(r"\s*(?:de\s+)?(?:p[aá]rrafo|fracci)", texto[m.end():m.end() + 12]) and "," in s[0]:
            break
        if rx in (LET, MAY) and not re.search(r"\)|[\"”']", m[0]) and re.match(r"\s+[a-zñ]", texto[m.end():m.end() + 3]) \
                and m[0].lower() in "aeouy":
            break                                                   # "inciso a) o e..." -> conjunción, no etiqueta
        out.append((m[0], bool(re.match(r"\s+al?\s", s[0]))))
        i = m.end()
    return out, i


def canon(nv, s):
    """Etiqueta comparable con la de los nodos."""
    s = s.strip()
    if nv == "art":
        m = re.match(r"(\d+)\s?[oº°]?\.?(?:\s?([Bb]is(?:\s\d)?)|(-[A-Z]))?", s)
        return m[1] + (" " + m[2].capitalize() if m[2] else "") + (m[3] or "")
    if nv == "fr" and re.fullmatch("l+", s):                       # errata de la fuente: "fracción ll" con eles
        return "I" * len(s)
    if nv == "fr":
        return re.sub(r"\s[Bb]is", "Bis", s)
    if nv in ("inc", "ap"):
        return re.sub(r"[^A-Za-zñÑ]", "", s).upper()
    if nv in ("p", "tr"):
        return int(re.match(r"\d+", s)[0]) if s[0].isdigit() else orden(s)
    if nv == "num":
        return re.match(r"\d+", s)[0] if s[0].isdigit() else s
    return s


def expandir(nv, etqs):
    out = []
    for s, rango in etqs:
        c = canon(nv, s)
        if rango and out:
            a = out[-1]
            if nv in ("p", "tr") and c is not None and a is not None:
                out += list(range(a + 1, c))
            elif nv in ("art", "num") and str(a).isdigit() and str(c).isdigit():
                out += [str(k) for k in range(int(a) + 1, int(c))]
            elif nv == "fr" and re.fullmatch("[IVXLC]+", a) and re.fullmatch("[IVXLC]+", c):
                out += [a_romano(k) for k in range(romano(a) + 1, romano(c))]
            elif nv in ("inc", "ap") and len(a) == len(c) == 1:
                abc = "ABCDEFGHIJKLMNÑOPQRSTUVWXYZ"
                out += list(abc[abc.index(a) + 1:abc.index(c)])
        out.append(c)
    return out


# ------------------------------------------------------------------ unidades: una palabra de nivel con sus etiquetas

CARD = {"dos": 2, "tres": 3, "cuatro": 4, "cinco": 5}
DEMO = r"(?:est[ea](?:\s+mism[oa])?|estos|estas|(?:el|la|los|las|del|al)?\s*presentes?|dich[oa]s?|(?:la|el|del|al|los|las)\s+(?:propi[oa]|mism[oa]|citad[oa]s?|referid[oa]s?|mencionad[oa]s?|aludid[oa]s?)|es[ea]|mism[oa]|propi[oa]|citad[oa]s?|referid[oa]s?)"
RE_REL_POST = re.compile(r"\s+(?:inmediat[oa]s?\s+)?(anterior(?:es)?|precedentes?|que\s+anteceden?|siguientes?|subsecuentes?)\b", re.I)
RE_REL_PRE = re.compile(rf"(?:(dos|tres|cuatro|cinco)\s+)?(siguientes?|subsecuentes?|anteriores)\s+({KW})\b", re.I)
RE_CARD = re.compile(rf"(dos|tres|cuatro|cinco)\s+(?:(primer[oa]s|[uú]ltim[oa]s)\s+)?({KW})\b", re.I)
RE_DEMO = re.compile(rf"({DEMO})\s+({KW})\b", re.I)
RE_KW = re.compile(rf"({KW})\b", re.I)
RE_ORDP = re.compile(rf"({ORD}(?:(?:\s*,\s*|\s+[yeo]\s+|\s+al\s+)(?:el\s+)?{ORD})*)\s+({KW})\b", re.I)
RE_ORD_TR = re.compile(rf"({ORD}(?:(?:\s*,\s*|\s+[yeo]\s+|\s+al?\s+)(?:el\s+)?{ORD})*)\s+(transitorios?)\b", re.I)


def unidad(t, i):
    """Intenta leer una unidad en i. Devuelve dict o None."""
    m = RE_ORD_TR.match(t, i)
    if m:
        es, _ = lista(m[1], 0, ORD)
        return {"nv": "tr", "etq": expandir("tr", es), "ini": i, "fin": m.end(), "plural": len(es) > 1}
    m = RE_ORDP.match(t, i)
    if m and nivel(m[2]) in ("p", "fr", "inc", "ap"):
        es, _ = lista(m[1], 0, ORD)
        return {"nv": nivel(m[2]), "etq": expandir("p", es), "ini": i, "fin": m.end(), "plural": len(es) > 1, "ordinal": True}
    m = RE_CARD.match(t, i)
    if m:
        nv, n = nivel(m[3]), CARD[m[1].lower()]
        r = RE_REL_POST.match(t, m.end())
        if m[2]:
            etq = list(range(1, n + 1)) if m[2].lower().startswith("primer") else list(range(-n, 0))
            return {"nv": nv, "etq": etq, "ini": i, "fin": m.end(), "plural": True, "ordinal": True}
        if r:
            return {"nv": nv, "rel": "ant" if r[1][:1].lower() in "apq" else "sig", "n": n, "ini": i, "fin": r.end(), "plural": True}
        return None
    m = RE_REL_PRE.match(t, i)
    if m:
        return {"nv": nivel(m[3]), "rel": "ant" if m[2].lower().startswith("ant") else "sig", "n": CARD.get((m[1] or "").lower(), 0 if m[3][-1].lower() == "s" else 1),
                "ini": i, "fin": m.end(), "plural": m[3][-1] == "s", "antepuesto": True}
    demo = None
    m = RE_DEMO.match(t, i)
    if m:
        demo, palabra, j = llano(m[1]), m[2], m.end()
    else:
        m = RE_KW.match(t, i)
        if not m:
            return None
        palabra, j = m[1], m.end()
    nv, plural = nivel(palabra), palabra[-1].lower() == "s"
    base = llano(palabra).startswith("base")
    r = RE_REL_POST.match(t, j)
    if r:
        return {"nv": nv, "rel": "ant" if r[1][:1].lower() in "apq" else "sig", "n": 0 if plural else 1, "ini": i, "fin": r.end(), "plural": plural}
    e = re.compile(r"\s+(?:n[uú]mero\s+)?").match(t, j)
    etqs, fin = [], j
    if e:
        k = e.end()
        opciones = {"art": [NUM, ORD], "fr": [ROM, ORD, r"[A-J](?![a-zñA-Z])", r"l{1,3}(?![a-zñ])"], "inc": [LET, ORD, NUM], "ap": [MAY, NUM, ORD], "p": [ORD, r"\d{1,2}[oº]?\b"],
                    "num": [NUM, ROM], "tr": [ORD, NUM], "romi": [r"[ivx]+\)?"]}[nv]
        for rx in opciones:
            etqs, fin = lista(t, k, rx)
            if etqs:
                break
        if etqs and base and rx is ORD and not etqs[0][0].lower().endswith("a"):
            etqs = []
    if etqs:
        u = {"nv": nv, "base": base, "ini": i, "fin": fin, "plural": plural or len(etqs) > 1, "rx": rx}
        if rx is ORD and nv != "p":
            u["ordinal"] = True
        if nv == "art" and rx is ORD:                  # "artículo Tercero (Transitorio)"
            s = re.compile(r"\s*,?\s*transitorios?\b", re.I).match(t, fin)
            u["nv"], u["transitorio_expreso"] = "tr", bool(s)
            if s:
                u["fin"] = s.end()
            u["etq"] = expandir("tr", etqs)
        elif nv == "art":
            s = re.compile(r"\s*,?\s*transitorios?\b", re.I).match(t, fin)
            if s:
                u["nv"], u["fin"], u["transitorio_expreso"] = "tr", s.end(), True
                u["etq"] = expandir("tr", etqs)
            else:
                u["etq"] = expandir("art", etqs)
        elif nv in ("ap", "inc") and rx is NUM:
            u["nv"], u["etq"] = "num", expandir("num", etqs)
        elif u.get("ordinal"):
            u["etq"] = expandir("p", etqs)
        else:
            u["etq"] = expandir(nv, etqs)
        if demo:
            u["demo"] = demo
        return u
    d = re.compile(r"\s+(?:antes\s+)?(?:mencionad|citad|referid|aludid)[oa]s?\b", re.I).match(t, j)
    if d and not demo:
        return {"nv": nv, "rel": "dicho", "n": 1, "ini": i, "fin": d.end(), "plural": plural}
    if demo and re.match(r"est|(?:(?:el|la|del|al)\s+)?present|presente", demo.strip()):
        fin = j
        if nv == "art":
            s = re.compile(r"\s+transitorio\b", re.I).match(t, j)
            fin = s.end() if s else j
        return {"nv": nv, "rel": "este", "n": 1, "ini": i, "fin": fin, "plural": plural}
    if demo:
        return {"nv": nv, "rel": "dicho", "n": 1, "ini": i, "fin": j, "plural": plural}
    return None


# ------------------------------------------------------------------ nombre de la ley citada

_CON = r"(?:(?:de|del|la|las|los|el|en|para|y|e|sobre|contra|a|con|por|que|al|su|sus|se)\s+)*"
NOMLEY = rf"(?:Ley(?:es)?|C[oó]digo|Reglamento|Estatuto|Convenci[oó]n|Tratado|Acuerdo|Pacto)(?:(?:,(?=\s+Reglamentaria))?(?!\s+y\s+(?:el|la|los|las|del?)\s+(?:Ley|C[oó]digo|Reglamento|Estatuto|Proyecto))\s+{_CON}[A-ZÁÉÍÓÚÑ][\wáéíóúñ]*(?:\s[IVX]+\b)?)+"
RE_LEY = [
    ("constitucional", re.compile(r"\s*,?\s*constitucional(?:es)?\b", re.I)),
    ("propia", re.compile(r"\s*,?\s*(?:todos\s+)?(?:de|en|a)\s+(?:est[ae]|la\s+presente|la\s+propia)\s+(Ley|Constituci[oó]n)\b", re.I)),
    ("propia", re.compile(r"\s*,?\s*(?:de|en)\s*l?\s+(?:presente|este)\s+(ordenamiento|C[oó]digo Pol[ií]tico)\b", re.I)),
    ("decreto_propio", re.compile(r"\s*,?\s*(?:contenid[oa]\s+en\s+el|todos\s+del|del|de|en\s+el|a\s+que\s+se\s+refiere\s+el)\s+(?:presente|este|propio|mismo)\s+(Decreto)(?:\s+de\s+Reformas)?\b", re.I)),
    ("const", re.compile(r"\s*,?\s*(?:todos\s+)?(?:de|en)\s+(?:la|nuestra)\s+(?:propia\s+|citada\s+|misma\s+)?Constituci[oó]n"
                         r"(\s+Pol[ií]tica\s+de\s+los\s+Estados\s+Unidos\s+Mexicanos|\s+General(?:\s+de\s+la\s+Rep[uú]blica)?|\s+Federal|\s+Pol[ií]tica\s+(?:de|del|de\s+la)\s+[A-Z]\w+(?:\s+de\s+[A-Z]\w+)?|\s+local)?")),
    ("nombre", re.compile(rf"\s*,?\s*(?:todos\s+)?(?:de|en|a)\s*(?:l|\s+la|\s+las|\s+el|\s+los)?\s+(?:propi[oa]\s+|citad[oa]\s+)?({NOMLEY})")),
    ("decreto", re.compile(r"\s*,?\s*(?:de\s+los\s+art[ií]culos\s+transitorios\s+)?(?:del|de\s+los|en\s+el)\s+(?:citado\s+|diverso\s+|referido\s+)?[\u201c\x22]?(Decretos?)\b", re.I)),
    ("anafora", re.compile(r"\s*,?\s*(?:del?|en)\s+(?:(?:la|el)\s+)?(?:mism[oa]|citad[oa]|referid[oa]|propi[oa]|dich[oa]|es[ea])\s+(ley|c[oó]digo|ordenamiento|constituci[oó]n|decreto|reglamento)\b", re.I)),
    ("anafora", re.compile(r"\s*,?\s*(?:de|en)(?:\s+la|\s+el|l)\s+mism[oa]\b(?=\s*(?:[,.;:)]|$)|\s+(?:y|o|se|para|no)\b)()", re.I)),
    ("sin_nombre", re.compile(r"\s*,?\s*(?:de|del)\s+(?:la\s+)?(?:(?:citad|referid|mencionad)[oa]\s+)?(ley|c[oó]digo)\b(?:\s+(?:reglamentaria|de la materia|anterior|que\s+se\s+abroga))?")),
]
RE_MENCION = re.compile(rf"(?:presente|este)\s+Decreto|Constituci[oó]n(?!\s+Pol[ií]tica\s+de(?:l| la))|{NOMLEY}")
RE_FECHA2 = re.compile(r"\s+de\s+fecha\s+(\d{1,2})[oº°]?\.?\s+de\s+(\w+)\s+de\s+(\d{4})", re.I)
RE_FECHA = re.compile(r"publicad[oa]s?\s+en\s+(?:el\s+)?(?:Diario\s+Oficial\s+de\s+la\s+Federaci[oó]n|DOF)[^.;]{0,25}?(\d{1,2})[oº°]?\.?\s+de\s+(\w+)\s+(?:de|del)\s+(?:a[nñ]o\s+)?(\d{4})", re.I)

RE_LEY_ENTERA = re.compile(rf"\b(?:la\s+)?(?:presente|[Ee]sta)\s+(?:Constituci[oó]n|Ley)\b|\b(?:la|La|nuestra|propia|misma)\s+Constituci[oó]n\b"
                           r"(?P<resto>\s+Pol[ií]tica\s+de\s+los\s+Estados\s+Unidos\s+Mexicanos|\s+General(?:\s+de\s+la\s+Rep[uú]blica)?|\s+Federal"
                           r"|\s+Pol[ií]tica\s+(?:del?\s+la|del?)\s+[A-Z]\w+(?:\s+de\s+[A-Z]\w+)?|\s+[Ll]ocal)?"
                           rf"|\b(?!Acuerdo|Pacto){NOMLEY}")

ENLACE = [
    ("DE", re.compile(r"\s*,?\s*(?:al\s+(?=art[ií]culo)|a\s+la\s+(?=base|fracci)|de\s+la|de\s+las|de\s+los|del?|ambos\s+del?|todos\s+del?|contenid[oa]s?\s+en\s+(?:el|la|los|las))\s*(?=\S)", re.I)),
    ("Y", re.compile(r"\s*,?\s*(?:y/o|y|e|o|u|ni|as[ií]\s+como)\s+(?:(?:de\s+|en\s+|a\s+|por\s+)?(?:el|la|los|las|al|del)\s+|en\s+su\s+|de\s+|en\s+)?", re.I)),
    ("C", re.compile(r"\s*[,;:]?\s*(?:en\s+su(?:s)?\s+|(?:el|la|los|las)\s+)?", re.I)),
]


def ley_en(t, i):
    for tipo, rx in RE_LEY:
        m = rx.match(t, i)
        if m:
            return {"tipo": tipo, "texto": m[0].strip(" ,"), "g": m[1] if rx.groups else None, "ini": i, "fin": m.end()}
    return None


def frase(t, i):
    """Lee una cita completa desde i: ramas de unidades (de fuera hacia dentro) y ley."""
    u = unidad(t, i)
    if not u:
        return None
    ramas = [[u]]
    grupos = []
    fin = u["fin"]
    m = re.compile(r"\s+y\s+(?:el|la)\s+(anterior|siguiente)\b").match(t, fin) if u.get("rel") == "este" else None
    if m:                                                           # "este apartado y el anterior"
        ramas.append([{**u, "rel": "ant" if m[1] == "anterior" else "sig", "tras_este": True, "ini": m.start(1), "fin": m.end()}])
        fin = m.end()
    plural_art = u if u["nv"] == "art" and u["plural"] and "etq" in u else None
    ley, ascendente, de_usado = None, False, False
    while True:
        if ley is None:
            ley = ley_en(t, fin)
            if ley:
                fin = ley["fin"]
                # "... de esta Ley y 107 de la Constitución"
                m = re.compile(rf"\s*,?\s+y\s+(?={NUM}\s*,?\s+(?:de\s|fracci))").match(t, fin)
                if plural_art and m:
                    grupos.append((ramas, ley))
                    es, f2 = lista(t, m.end(), NUM)
                    ramas, ley, fin = [[{"nv": "art", "etq": expandir("art", es), "ini": m.end(), "fin": f2, "plural": True}]], None, f2
                    continue
                if ley["tipo"] != "constitucional":
                    break
                v = unidad(t, re.compile(r"\s*,?\s*").match(t, fin).end())
                if not (v and "etq" in v and v["nv"] in ("ap", "fr", "p", "inc") and not re.match(r"\s+del?\b", t[v["fin"]:])):
                    break                                           # "artículo 123 Constitucional Apartado B" sí continúa
        m = re.compile(rf"\s+y\s+(?={ROM}\s+del?\s)").match(t, fin) if ascendente and ramas[-1][-1]["nv"] == "fr" else None
        if m:                                                       # "fracciones VIII del artículo 74 y II del artículo 76"
            grupos.append((ramas, None))
            es, f2 = lista(t, m.end(), ROM)
            ramas, fin, ascendente = [[{"nv": "fr", "etq": expandir("fr", es), "ini": m.end(), "fin": f2, "plural": False}]], f2, False
        sig, enlace = None, None
        for tipo, rx in ENLACE:
            m = rx.match(t, fin)
            if not m or (tipo != "C" and m.end() == fin):
                continue
            v = unidad(t, m.end())
            if v and not (tipo == "C" and not m[0].strip(" ") and v["nv"] != "p" and False):
                sig, enlace = v, tipo
                break
        if sig is None and ramas[-1][-1]["nv"] == "fr" and ramas[-1][-1]["plural"]:
            m = re.compile(rf"\s*,?\s+por\s+lo\s+que\s[^.;]{{0,160}}?\s+y\s+(?={ROM}\s*;)").match(t, fin)
            if m:
                es, f2 = lista(t, m.end(), ROM)
                sig, enlace = {"nv": "fr", "etq": expandir("fr", es), "ini": m.end(), "fin": f2, "plural": True}, "Y"
        if sig is None and plural_art:                              # "artículos 21, párrafo noveno y 73, fracción XXI"
            m = re.compile(rf"\s*(?:,\s*y|,|;|y|e|;\s*y)\s+(?={NUM}(?:[\s,;.]))").match(t, fin)
            if not m:                                               # "...; 110 y 111 por lo que hace a X, y 116, fracción IV"
                m = re.compile(rf"\s*,?\s+por\s+lo\s+que\s[^.;]{{0,160}}?(?:;|,\s*y|\s+y)\s+(?={NUM}\s*(?:[;,]\s*(?:\d|y\s|fracci|p[aá]rrafo|apartado)|y\s+\d))", re.I).match(t, fin)
            if m and (ramas[-1][-1] is not plural_art or "por" in m[0]):
                es, f2 = lista(t, m.end(), NUM)
                sig = {"nv": "art", "etq": expandir("art", es), "ini": m.end(), "fin": f2, "plural": True}
                enlace = "Y"
        if sig is None and any(x["nv"] == "fr" and x["plural"] and "etq" in x for x in ramas[-1][:-1]):
            m = re.compile(rf"\s*(?:,\s*y|,|;|y|e)\s+(?={ROM}(?:[\s,;.]))").match(t, fin)
            if m:
                es, f2 = lista(t, m.end(), ROM)
                sig = {"nv": "fr", "etq": expandir("fr", es), "ini": m.end(), "fin": f2, "plural": True}
                enlace = "Y"
        if sig is None:
            break
        if "rel" in sig and sig["rel"] in ("sig",) and enlace == "C":
            break
        if ascendente and enlace == "Y" and sig["nv"] not in ("art", "tr"):
            break                                                   # "base III del artículo 41 y párrafo octavo del...": es otra cita
        rama = ramas[-1]
        niveles = [x["nv"] for x in rama]
        if enlace == "DE":
            if rama[0]["nv"] in ("art", "tr"):
                break                                               # "artículo 5o. de la fracción..." no contiene
            for r in ramas:
                if r[0]["nv"] not in ("art", "tr") and (sig["nv"] not in [q["nv"] for q in r] or sig.get("base") and not any(q.get("base") for q in r)):
                    r.insert(0, sig)
            ascendente = sig["nv"] in ("art", "tr")
            de_usado = True
        elif de_usado and not ascendente and enlace == "Y" and sig["nv"] not in ("art", "tr"):
            ramas.append([sig])                                     # "párrafo tercero del Apartado B y el primer párrafo del Apartado C"
        elif sig["nv"] in niveles and not (enlace == "C" and sig["nv"] == "p" and niveles[-1] != "p"):
            k = niveles.index(sig["nv"])
            if "rel" in sig and "rel" in rama[k] and enlace == "C":
                break
            ramas.append(rama[:k] + [sig])
        elif enlace == "Y":
            if rama[0]["nv"] in ("art", "tr") and len(rama) > 1:
                ramas.append([rama[0], sig])
            elif rama[0]["nv"] in ("art", "tr"):
                break
            else:
                ramas.append([sig])
        else:
            if sig["nv"] in ("art", "tr"):
                if rama[0]["nv"] in ("art", "tr"):
                    break
                for r in ramas:                                     # "fracción X, artículo 107"
                    if r[0]["nv"] not in ("art", "tr"):
                        r.insert(0, sig)
            else:
                ult = rama[-1]
                if len(ult.get("etq", ())) > 1:                     # "artículos 94, 97 y 116, fracción III": solo el último lleva fracción
                    ramas.insert(-1, rama[:-1] + [{**ult, "etq": ult["etq"][:-1]}])
                    rama[-1] = {**ult, "etq": ult["etq"][-1:]}
                rama.append(sig)
        fin = sig["fin"]
        if sig["nv"] == "art" and sig["plural"] and "etq" in sig:
            plural_art = sig
    grupos.append((ramas, ley))
    return {"ini": i, "fin": fin, "grupos": grupos}


# ------------------------------------------------------------------ árbol de nodos

class Mapa:
    def __init__(self, nodos):
        self.n = {x["id"]: x for x in nodos}
        self.hijos = collections.defaultdict(list)
        for x in nodos:
            if x["padre"]:
                self.hijos[x["padre"]].append(x)
        self.arts = {ley: [x for x in nodos if x["ley"] == ley and x["tipo"] == "artículo"] for ley in ("CPEUM", "LAmp")}
        self.decs = [x for x in nodos if x["tipo"] == "decreto"]
        self.pos = {x["id"]: i for i, x in enumerate(nodos)}
        self.lista = nodos

    def ancestro(self, x, *tipos):
        while x and x["tipo"] not in tipos:
            x = self.n.get(x["padre"])
        return x

    def art(self, ley, etq):
        return next((a for a in self.arts[ley] if a["etiqueta"].replace("  ", " ") == etq), None)

    COMPAT = {"fr": ("fracción",), "inc": ("inciso", "apartado"), "ap": ("apartado", "inciso"), "num": ("numeral",), "romi": ("subinciso",)}

    def bajar(self, x, nv, etq, ordinal=False):
        """Hijos de x que corresponden a la etiqueta. Devuelve (nodos, hubo que saltar un nivel)."""
        hs = self.hijos[x["id"]]
        if x["tipo"] == "párrafo":                                   # "fracción I del párrafo segundo": la lista que sigue a ese párrafo
            sig, dentro = [], False
            for h in self.hijos[x["padre"]]:
                if h is x:
                    dentro = True
                elif dentro and h["tipo"] == "párrafo":
                    break
                elif dentro:
                    sig.append(h)
            hs = hs + sig
        if nv == "p":
            ps = [h for h in hs if h["tipo"] == "párrafo"]
            if etq is None or not ps:
                return [], False
            if etq < 0:
                return ([ps[etq]] if len(ps) >= -etq else []), False
            return ([ps[etq - 1]] if 0 < etq <= len(ps) else []), False
        tipos = self.COMPAT[nv]
        if ordinal:                                                  # "la última fracción", "la segunda base"
            c = [h for h in hs if h["tipo"] in tipos]
            return ([c[etq]] if etq < 0 and len(c) >= -etq else [c[etq - 1]] if 0 < etq <= len(c) else []), False
        igual = lambda h: h["etiqueta"].replace(" ", "") == str(etq).replace(" ", "")
        if nv == "fr" and any(h["tipo"] == "apartado" and h["etiqueta"] == str(etq) for h in hs) and not any(h["tipo"] == "fracción" for h in hs):
            tipos = ("apartado",)                                    # el art. 72 llama "fracción" a sus incisos A a J
        for t in tipos:
            c = [h for h in hs if h["tipo"] == t and igual(h)]
            if c:
                return c, False
        c, cola = [], [h for h in hs if h["tipo"] != "párrafo"]      # nivel intermedio omitido en la cita
        while cola and not c:
            c = [g for h in cola for g in self.hijos[h["id"]] if g["tipo"] in tipos and igual(g)]
            cola = [g for h in cola for g in self.hijos[h["id"]] if g["tipo"] != "párrafo"]
        return c, True


# ------------------------------------------------------------------ resolución

def t_fin_lista(x):
    return x["texto"].rstrip().endswith(":")


class Resolutor:
    def __init__(self, M):
        self.M = M
        self.exp = {}
        self.ult_decreto = {}                                        # último decreto con fecha citado en cada artículo
        for d in M.decs:                                             # decretos que expiden otra ley
            m = re.search(r"se expiden?\s+(?:la|el)\s+((?:Ley|C[oó]digo)[^;,]*)", d["titulo"])
            if m and d["ley"] == "LAmp" and re.match(r"DECRETO por el que se expid", d["titulo"]):
                self.exp[d["id"]] = m[1].split(" y ")[0].strip()

    def ley(self, L, origen, t, ini, nv):
        """-> (lista de leyes candidatas o decreto, estado, nombre)"""
        M = self.M
        propia = origen["ley"]
        dec = M.ancestro(origen, "decreto")
        ajena = self.exp.get(dec["id"]) if dec else None
        if L is None:
            if ajena and nv == "art":
                return [], "fuera", f"{ajena} (ley que expide el decreto)", "implícita"
            return [propia], None, None, "implícita"
        tipo, g = L["tipo"], L["g"]
        if tipo == "constitucional":
            return ["CPEUM"], None, None, "expresa"
        if tipo == "propia":
            if g and llano(g).startswith("constitucion"):
                return ["CPEUM"], None, None, "expresa"
            if ajena:
                return [], "fuera", ajena, "expresa"
            if propia == "CPEUM" and g and g.lower() == "ley":
                return [], "fuera", "ley no identificada", "expresa"
            return [propia], None, None, "expresa"
        if tipo == "const":
            g = llano(g or "")
            if not g.strip() or "estados unidos" in g or "general" in g or "federal" in g:
                return ["CPEUM"], None, None, "expresa"
            return [], "fuera", "Constitución" + L["texto"].split("nstitución", 1)[-1], "expresa"
        if tipo == "nombre":
            if re.match(r"Ley de Amparo", g):
                cola = t[L["ini"]:L["ini"] + 330]
                if re.search(r"10 de enero\s+de 1936", cola):
                    return [], "fuera", "Ley de Amparo de 1936 (abrogada)", "expresa"
                return ["LAmp"], None, None, "expresa"
            return [], "fuera", g, "expresa"
        if tipo == "sin_nombre":
            return [], "fuera", "ley no identificada", "expresa"
        if tipo == "decreto_propio":
            if nv == "art":                                          # "artículo 94 del presente Decreto": el artículo de la ley reformada
                return ([], "fuera", ajena, "expresa") if ajena else ([propia], None, None, "decreto_propio")
            return [dec["id"]] if dec else [], None if dec else "sin_resolver", None, "expresa"
        if tipo == "decreto":
            plano = lambda q: re.sub(r"[^a-z0-9ñ]", "", llano(q))
            cita = plano(t[L["fin"]:L["fin"] + 160])
            if len(cita) > 40:                                       # por título
                ds = [d["id"] for d in M.decs if plano(re.sub(r"^DECRETO", "", d["titulo"]))[:len(cita)] == cita
                      or cita.startswith(plano(re.sub(r"^DECRETO", "", d["titulo"]))[:-20]) and len(d["titulo"]) > 60]
                if ds:
                    return ds, None, "Decreto DOF " + "/".join(M.n[d]["fecha"] for d in ds), "expresa"
            if re.match(r"\s+(?:antes\s+)?(?:referido|citado|mencionado|señalado)", t[L["fin"]:]):
                ds = self.ult_decreto.get(M.ancestro(origen, "artículo", "transitorio")["id"])
                return (ds, None, "Decreto antes citado", "anáfora") if ds else ([], "sin_resolver", "Decreto citado sin antecedente", "anáfora")
            m = RE_FECHA.search(t, L["fin"], L["fin"] + 700) or RE_FECHA2.match(t, L["fin"])
            if m and llano(m[2]) in MESES:
                f = f"{m[3]}-{MESES[llano(m[2])]:02d}-{int(m[1]):02d}"
                ds = [d["id"] for d in M.decs if d["fecha"] == f]
                if len({M.n[d]["ley"] for d in ds}) > 1:
                    prop = [d for d in ds if M.n[d]["ley"] == propia]
                    ds = prop or ds
                if ds:
                    return ds, None, f"Decreto DOF {f}", "expresa"
                return [], "fuera", f"Decreto DOF {f} (no está en las fuentes)", "expresa"
            if re.match(r"\s+por el que se expid", t[L["fin"]:]):
                return [], "fuera", "Decreto que expide otra ley", "expresa"
            return [], "sin_resolver", "Decreto sin fecha reconocible", "expresa"
        if tipo == "anafora":
            sust = llano(g or "")
            menc = []                                                # leyes nombradas antes en el mismo párrafo, con o sin artículo
            art = M.ancestro(origen, "artículo", "transitorio")
            antes = "\n".join(y.get("texto", "") for y in M.lista[M.pos[art["id"]]:M.pos[origen["id"]]]) + "\n" + t[:ini]
            for m in RE_MENCION.finditer(antes):
                n = m[0]
                if n.startswith("Constituci"):
                    menc.append(("constitucion", (["CPEUM"], None, None)))
                elif re.match(r"(?:presente|este)\s+Decreto", n):
                    menc.append(("decreto", ([dec["id"]] if dec else [], None, None)))
                elif n.startswith("Ley de Amparo"):
                    menc.append(("ley", (["LAmp"], None, None)))
                else:
                    menc.append((llano(n.split()[0]), ([], "fuera", n)))
            if sust == "decreto" and dec and not any(k == "decreto" for k, _ in menc):
                return [dec["id"]], None, None, "anáfora"
            for k, v in reversed(menc):
                if not sust or sust == "ordenamiento" or k == sust:
                    if v[1] == "fuera" and not RE_MENCION.search(t[:ini]):  # antecedente en otro párrafo: todas las posibles
                        v = ([], "fuera", " o ".join(dict.fromkeys(q[2] for c, q in menc if c == k and q[1] == "fuera")))
                    return (*v, "anáfora")
            return [], "sin_resolver", "anáfora sin antecedente", "anáfora"
        raise ValueError(tipo)

    # -- destinos relativos: devuelve lista de destinos; cada destino es una lista de candidatos
    def relativo(self, u, x):
        """Destinos de "anterior", "siguiente" y "este". Con plural sin número, el límite lo fija parametros/alcance.json."""
        if u["rel"] in ("ant", "sig") and u["plural"] and not u.get("n"):
            en_cuerpo = u["nv"] == "art" and self.M.ancestro(x, "artículo", "transitorio")["tipo"] == "artículo"
            regla = PARAM["articulos_en_plural_sin_numero" if en_cuerpo else "plural_anterior_sin_numero" if u["rel"] == "ant" else "plural_siguiente_sin_numero"]
            if regla != "toda_la_lista" and not (u["rel"] == "sig" and t_fin_lista(x)):
                d = self._relativo({**u, "n": PARAM["cuantos_contiguos"]}, x)
                return d if regla == "contiguos" else [[c for q in d for c in q]]
        return self._relativo(u, x)

    def _relativo(self, u, x):
        M = self.M
        nv, rel, n = u["nv"], u["rel"], u.get("n", 1)
        art = M.ancestro(x, "artículo", "transitorio")
        tipos = {"fr": ("fracción",), "inc": ("inciso",), "ap": ("apartado",), "num": ("numeral",), "art": ("artículo", "transitorio"),
                 "tr": ("transitorio",), "p": ("párrafo",), "romi": ("subinciso",)}[nv]
        if rel == "este":
            a = M.ancestro(x, *tipos)
            if not a and nv in ("fr", "ap", "inc", "num"):           # la ley llama "base" o "apartado" a lo que numeró de otro modo
                a = M.ancestro(x, "fracción", "apartado", "inciso", "numeral")
            if not a and nv in ("fr", "ap", "inc"):                  # párrafo que cierra una lista: el elemento anterior
                prev = [y for y in M.lista[M.pos[art["id"]]:M.pos[x["id"]]] if y["tipo"] in tipos]
                a = prev[-1] if prev else None
            if not a and nv == "num":
                a = art
            return [[a]] if a else [[]]
        if nv in ("art", "tr"):
            if art["tipo"] == "artículo":
                serie = M.arts[x["ley"]]
            else:
                serie = [h for h in M.hijos[art["padre"]] if h["tipo"] == "transitorio"]
            i = serie.index(art)
            sel = (serie[max(0, i - n) if n else 0:i] if rel == "ant" else serie[i + 1:i + 1 + n if n else None])
            return [[s] for s in sel] or [[]]
        if nv == "p":
            cont = M.n[x["padre"]]
            ps = [h for h in M.hijos[cont["id"]] if h["tipo"] == "párrafo"]
            i = ps.index(x)
            if rel == "ant":
                if i == 0:                                           # primer párrafo de una fracción: mirar hacia fuera
                    previos = [y for y in M.lista[M.pos[art["id"]]:M.pos[x["id"]]] if y["tipo"] == "párrafo"]
                    if not previos:
                        return [[]]
                    sup = [h for h in M.hijos[cont["padre"]] if h["tipo"] == "párrafo" and M.pos[h["id"]] < M.pos[x["id"]]]
                    c = [previos[-1]] + ([sup[-1]] if sup and sup[-1] is not previos[-1] else [])
                    return [c] if (n == 1 or not u["plural"]) else [[p] for p in previos[-(n or 1):]]
                if not u["plural"]:
                    c = [ps[i - 1]]
                    ult = M.lista[M.pos[x["id"]] - 1]                # si hay una lista en medio, su último párrafo también es candidato
                    if ult is not ps[i - 1] and ult["tipo"] == "párrafo":
                        c.append(ult)
                    return [c]
                return [[p] for p in (ps[max(0, i - n):i] if n else ps[:i])]
            sel = ps[i + 1:i + 1 + (n or (len(ps) if u["plural"] else 1))]
            if sel:
                return [[s] for s in sel]
            return [[]]
        cont = M.n[x["padre"]]
        if rel == "sig" and not n:                                   # "las siguientes bases:" abre una lista en el mismo nivel
            abre = [h for h in M.hijos[cont["id"]] if h["tipo"] != "párrafo" and M.pos[h["id"]] > M.pos[x["id"]]]
            if abre and (abre[0]["tipo"] in tipos or t_fin_lista(x)):
                return [[h] for h in abre if h["tipo"] == abre[0]["tipo"]]
        propio = M.ancestro(x, *tipos)
        if propio:
            serie = [h for h in M.hijos[propio["padre"]] if h["tipo"] in tipos]
            i = serie.index(propio)
            if rel == "ant":
                sel = serie[max(0, i - n):i] if n else serie[:i]
            else:
                sel = serie[i + 1:i + 1 + n] if n else serie[i + 1:]
                if not n or not sel:                                 # "las bases siguientes" dentro de una fracción: su propia lista
                    propios = [h for h in M.hijos[x["padre"]] if h["tipo"] in tipos and M.pos[h["id"]] > M.pos[x["id"]]]
                    sel = propios or sel
            if rel == "ant" and n == 1 and sel and cont["tipo"] in ("inciso", "numeral") and nv == "fr":
                herm = [h for h in M.hijos[cont["padre"]] if h["tipo"] == cont["tipo"]]
                k = herm.index(cont)                                 # "la fracción anterior" escrita dentro de un inciso o numeral
                return [[sel[0]] + ([herm[k - 1]] if k else [])]
            return [[s] for s in sel] or [[]]
        while cont and cont["tipo"] not in ("ley", "decreto"):
            serie = [h for h in M.hijos[cont["id"]] if h["tipo"] in tipos]
            if rel == "ant":
                sel = [h for h in serie if M.pos[h["id"]] < M.pos[x["id"]]]
                if u.get("tras_este"):                               # "del presente Apartado y el anterior": el último ya es "el presente"
                    sel = sel[:-1]
                sel = sel[-n:] if n else sel
            else:
                sel = [h for h in serie if M.pos[h["id"]] > M.pos[x["id"]]]
                sel = sel[:n] if n else sel
            if sel:
                return [[s] for s in sel]
            cont = M.n.get(cont["padre"])
        return [[]]

    def rama(self, rama, leyes, x, previos, L=None):
        """Resuelve una rama. -> lista de (ruta legible, candidatos, prefijo existente, saltos)"""
        M = self.M
        cab, resto = rama[0], rama[1:]
        art = M.ancestro(x, "artículo", "transitorio")
        raices = []                                                  # [(ruta, [candidatos], prefijo)]
        if "rel" in cab:
            if cab["rel"] == "dicho":
                afines = {"art": {"art", "tr"}, "inc": {"inc", "ap"}}.get(cab["nv"], {cab["nv"]})
                c = [p for p in previos if (afines & p["nv"] if isinstance(p, dict) else None) or not isinstance(p, dict) and any(M.n[q]["tipo"] in {"art": ("artículo", "transitorio"), "tr": ("transitorio",), "fr": ("fracción",), "inc": ("inciso", "apartado"),
                                                                   "ap": ("apartado",), "p": ("párrafo",), "num": ("numeral",), "romi": ("subinciso",)}[cab["nv"]] for q in p)]
                if c and isinstance(c[-1], dict):
                    self.traza = []
                    return [("(ya citado)", {"fuera": c[-1]["fuera"]}, None, False)]
                if c:
                    raices = [("(ya citado)", [M.n[q] for q in c[-1]], None)]
                else:
                    raices = [("(ya citado)", [], None)]
            else:
                raices = [("", c, None) for c in self.relativo(cab, x)]
        elif cab["nv"] == "art":
            for e in cab["etq"]:
                c = [a for a in (M.art(ley, e) for ley in leyes if ley in M.arts) if a]
                raices.append((f"artículo {e}", c, None))
        elif cab["nv"] == "tr" and L is not None and not cab.get("transitorio_expreso") and L["tipo"] in ("constitucional", "const", "propia") \
                and cab.get("ordinal"):                              # "artículo cuarto constitucional"
            for e in cab["etq"]:
                c = [a for a in (M.art(ley, str(e)) for ley in leyes if ley in M.arts) if a]
                raices.append((f"artículo {e}", c, None))
        elif cab["nv"] == "tr":
            ds = [d for d in leyes if d not in M.arts]
            if not ds:
                d = M.ancestro(x, "decreto")
                if d and x["ley"] in leyes:
                    ds = [d["id"]]
                else:                                                # "artículo 3o. transitorio de la Constitución": decreto original
                    ds = [q["id"] for q in M.decs if q["ley"] in leyes and q["titulo"].startswith("Texto original")]
            for e in cab["etq"]:
                c = [h for d in ds for h in M.hijos[d] if h["tipo"] == "transitorio" and h["orden"] == e]
                raices.append((f"transitorio {e or 'Único'}", c, ds[0] if len(ds) == 1 else None))
        else:
            # sin artículo: se busca en el ámbito más cercano que lo contenga
            for e in cab["etq"]:
                c, amb = [], M.n[x["padre"]]
                while amb and amb["tipo"] not in ("ley", "decreto"):
                    r, salto = M.bajar(amb, cab["nv"], e, cab.get("ordinal"))
                    if r and not salto:
                        c += [q for q in r if q not in c]
                        if cab["nv"] != "p":
                            break
                    amb = M.n.get(amb["padre"])
                if not c and L is not None and L["tipo"] in ("propia", "const") and cab["nv"] != "p":
                    c = [h for ley in leyes if ley in M.arts for a in M.arts[ley] for h in M.bajar(a, cab["nv"], e)[0]
                         if h["padre"] == a["id"]]                    # la cita omite el artículo: todos los que tengan esa división
                if not c and art:
                    c, _ = M.bajar(art, cab["nv"], e, cab.get("ordinal"))
                raices.append((f"{nom(cab)} {e}", c, art["id"] if art else None))
        out = []
        self.traza = [[q["id"] for q in c] for _, c, _ in raices if c]
        for ruta, cands, pref in raices:
            estado = [(ruta, cands, pref, False)]
            for u in resto:
                nuevo = []
                for ruta2, cs, pref2, salto in estado:
                    if "rel" in u:                                   # "la fracción anterior de este artículo"
                        for c in self.relativo(u, x):
                            nuevo.append((ruta2, c, pref2, salto))
                        continue
                    for e in u["etq"]:
                        r, s2 = [], False
                        for c in cs:
                            q, s = M.bajar(c, u["nv"], e, u.get("ordinal"))
                            r += q
                            s2 = s2 or (s and bool(q))
                        if r:
                            self.traza.append([q["id"] for q in r])
                        nuevo.append((f"{ruta2}, {nom(u)} {e}".strip(", "), r, (cs[0]["id"] if cs and not r else pref2), salto or s2))
                estado = nuevo
            out += estado
        return out


# ------------------------------------------------------------------ recorrido

ABRE = re.compile(rf"(?<![\wáéíóúñ])(?={KW}|{ORD}\s|(?:dos|tres|cuatro|cinco)\s|siguientes?\s|subsecuentes?\s|anteriores\s|{DEMO}\s)", re.I)
RE_TITULO = re.compile(r"(?:Ley(?:\s+de\s+Amparo)?,?\s+Reglamentaria\s+(?:de|del)\b|(?:Decretos?|decretos?)\s+(?:por\s+(?:el|los)\s+(?:que|cual(?:es)?)|que|mediante\s+el\s+cual)\b)[^;]*?"
                       r"(?:Constituci[oó]n Pol[ií]tica de los Estados Unidos Mexicanos|Constitucional(?:es)?|,?\s+publicad)", re.I)


def extraer(nodos):
    M = Mapa(nodos)
    R = Resolutor(M)
    filas, descartes, cub = [], [], {}
    ncita = 0
    previos_art = {}
    for x in nodos:
        if x["tipo"] != "párrafo" or re.search(r"\.(?:res|firma|preambulo)\b", x["id"]):
            continue
        t, i = x["texto"], 0
        zona = "transitorio" if ".dec" in x["id"] else "cuerpo"
        titulos = [m.span() for m in RE_TITULO.finditer(t)]
        art = M.ancestro(x, "artículo", "transitorio")
        previos = previos_art.setdefault(art["id"], [])
        for m in RE_FECHA.finditer(t):
            if zona == "transitorio" and llano(m[2]) in MESES and re.search(r"Decreto\b", t[max(0, m.start() - 700):m.start()]):
                f0 = f"{m[3]}-{MESES[llano(m[2])]:02d}-{int(m[1]):02d}"
                ds = [d["id"] for d in M.decs if d["fecha"] == f0]
                if ds:
                    R.ult_decreto[art["id"]] = ds
        cubiertos = []
        frases = []
        while True:
            m = ABRE.search(t, i)
            if not m:
                break
            f = frase(t, m.start())
            if not f:
                i = m.start() + 1
                continue
            frases.append(f)
            i = f["fin"]
            if re.fullmatch(r"\W*Se\s+deroga\W*", t[f["fin"]:]) and not t[:f["ini"]].strip(" ("):
                frases.pop()                                        # "Párrafo tercero. Se deroga.": rótulo, no remisión
                descartes.append({"origen": x["id"], "texto": t, "motivo": "rótulo de texto derogado"})
        # ley compartida: "fracción I del artículo 5o., así como la II del artículo 6o. de la Constitución"
        for a, b in zip(frases, frases[1:]):
            if a["grupos"][-1][1] is None and b["grupos"][0][1] is not None and "etq" in a["grupos"][-1][0][0][0] and \
                    a["grupos"][-1][0][0][0]["nv"] == "art" and \
                    re.fullmatch(r"\s*,?\s*(?:as[ií]\s+como|y|o|e|en\s+relaci[oó]n\s+con)\s+(?:(?:en|de|a|por|con)\s+)?(?:el|la|los|las|al|del)?\s*", t[a["fin"]:b["ini"]], re.I):
                a["compartida"] = b["grupos"][0][1]
        for f in frases:
            ncita += 1
            for ramas, L in f["grupos"]:
                nv0 = ramas[0][0]["nv"] if "etq" in ramas[0][0] else None
                leyes, estado, nombre, modo = R.ley(L, x, t, f["ini"], nv0)
                if L is None and f.get("compartida") and not estado:
                    l2, e2, n2, _ = R.ley(f["compartida"], x, t, f["ini"], nv0)
                    if e2 is None:
                        leyes, modo = leyes + [q for q in l2 if q not in leyes], "compartida"
                relativa = all("rel" in u for r in ramas for u in r)
                vistos = set()
                for r in ramas:
                    clave = tuple((u["nv"], u["ini"], str(u.get("etq"))) for u in r)
                    if clave in vistos:
                        continue
                    vistos.add(clave)
                    comun = dict(cita=f"C{ncita:04d}", clase="disposición", origen=x["id"], pag=x["pag"], zona=zona, ini=f["ini"], fin=f["fin"],
                                 fragmento=t[f["ini"]:f["fin"]], ley_modo=modo, en_titulo=any(a <= f["ini"] < b for a, b in titulos))
                    r0 = r[0]
                    comun["limite"] = limite(r, x, M)
                    if estado in ("fuera", "sin_resolver") and not (relativa and L is None):
                        rutas = producto(r)
                        if estado == "fuera":
                            previos.append({"fuera": nombre, "nv": {u["nv"] for u in r}})
                        for ruta in rutas:
                            filas.append({**comun, "ruta": ruta, "ley": None, "ley_citada": nombre, "candidatos": [],
                                          "existe_hasta": None, "salto": False, "nombre_distinto": False, "situacion": "fuera_del_alcance" if estado == "fuera" else "sin_resolver"})
                        continue
                    if r0.get("rel") == "este" and r0["plural"]:
                        descartes.append({"origen": x["id"], "texto": f["ini"] and t[max(0, f["ini"] - 30):f["fin"] + 20], "motivo": "plural genérico"})
                        continue
                    if "rel" in r0 and r0["rel"] == "sig" and r0["nv"] != "p" and r0["plural"] and r0["nv"] not in ("art", "tr"):
                        if not any(R.relativo(r0, x)[0]):
                            descartes.append({"origen": x["id"], "texto": t[max(0, f["ini"] - 30):f["fin"] + 20], "motivo": "anuncia una lista sin numeración"})
                            continue
                    for ruta, c, pref, salto in R.rama(r, leyes, x, previos, L):
                        if isinstance(c, dict):
                            for q in producto(r[1:]) if len(r) > 1 else [""]:
                                filas.append({**comun, "ruta": ", ".join(filter(None, (ruta, q))), "ley": None, "ley_citada": c["fuera"], "candidatos": [],
                                              "existe_hasta": None, "salto": False, "nombre_distinto": False, "situacion": "fuera_del_alcance"})
                            continue
                        ids = [q["id"] for q in c]
                        if not ruta:
                            ruta = f"{NOMBRE[r[-1]['nv']]} ({ {'ant': 'anterior', 'sig': 'siguiente', 'este': 'este mismo'}.get(r[-1].get('rel'), '')})"
                        filas.append({**comun, "ruta": ruta, "ley": M.n[ids[0]]["ley"] if ids else (leyes[0] if leyes else None),
                                      "ley_citada": nombre, "candidatos": ids, "existe_hasta": pref if not ids else None, "salto": salto, "nombre_distinto": bool(ids) and r[-1].get("rel") == "este" and c[0]["tipo"] not in NOMBRES_OK[r[-1]["nv"]],
                                      "situacion": "destino_unico" if len(ids) == 1 else "varios_candidatos" if ids else "sin_resolver" if ruta.startswith("(ya citado)") and pref is None else "sin_destino"})
                    if "etq" in r[-1]:
                        previos += R.traza
            cubiertos.append((f["ini"], f["fin"]))
        # leyes citadas completas, sin artículo
        for m in RE_LEY_ENTERA.finditer(t):
            if any(a < m.end() and m.start() < b for a, b in cubiertos):
                continue
            q = m[0]
            if re.search(r"^(?:la\s+)?(?:propia\s+)?(?:presente|esta)\b", q, re.I):
                L = {"tipo": "propia", "g": "Constitución" if "onstituc" in q else "Ley", "ini": m.start(), "fin": m.end(), "texto": q}
            elif "onstituc" in q[:16]:
                L = {"tipo": "const", "g": m["resto"], "ini": m.start(), "fin": m.end(), "texto": q}
            else:
                L = {"tipo": "nombre", "g": q, "ini": m.start(), "fin": m.end(), "texto": q}
            leyes, estado, nombre, _ = R.ley(L, x, t, m.start(), None)
            ncita += 1
            filas.append(dict(cita=f"C{ncita:04d}", clase="ley completa", limite=None, origen=x["id"], pag=x["pag"], zona=zona, ini=m.start(), fin=m.end(), fragmento=q,
                              ley_modo="expresa", en_titulo=any(a <= m.start() < b for a, b in titulos), ruta="ley completa",
                              ley=leyes[0] if leyes else None, ley_citada=nombre, candidatos=leyes, existe_hasta=None, salto=False, nombre_distinto=False,
                              situacion="fuera_del_alcance" if estado else "destino_unico"))
        cub[x["id"]] = cubiertos
    for k, f in enumerate(filas, 1):
        f["id"] = f"R{k:04d}"
    # títulos y capítulos: al final, para no mover los identificadores ya usados; "esta Constitución" deja de contar aparte
    div = citas_a_divisiones(nodos, ncita)
    tramos = collections.defaultdict(list)
    for k, f in enumerate(div, len(filas) + 1):
        f["id"] = f"R{k:04d}"
        tramos[f["origen"]].append((f["ini"], f["fin"]))
    filas = [f for f in filas if not (f["clase"] == "ley completa" and any(a < f["fin"] and f["ini"] < b for a, b in tramos[f["origen"]]))] + div
    for i, ts in tramos.items():
        cub[i] += ts
    # palabras de nivel que ninguna cita cubrió: sirve para detectar omisiones
    sueltas = []
    for x in nodos:
        if x["id"] in cub:
            for m in re.finditer(rf"\b{KW}\b", x["texto"], re.I):
                if not any(a <= m.start() < b for a, b in cub[x["id"]]):
                    sueltas.append({"origen": x["id"], "palabra": m[0], "contexto": x["texto"][max(0, m.start() - 50):m.end() + 60]})
    titulos = [{"origen": f["origen"], "texto": f["fragmento"], "destino": f["candidatos"]} for f in div]
    return filas, descartes, sueltas, titulos


NUMDIV = rf"(?:{ORD}|[IVX]+\b)"
RE_DIV = re.compile(rf"(?:\b(?P<c1>Cap[ií]tulo)\s+(?P<n1>{NUMDIV})\s+(?:del\s+T[ií]tulo\s+(?P<n2>{NUMDIV})|de\s+este\s+T[ií]tulo)"
                    rf"|\b(?P<t3>T[ií]tulo|Cap[ií]tulo|Secci[oó]n)\s+(?P<n3>{NUMDIV})(?=\W)"
                    r"|\b(?:presente|est[ea])\s+(?P<t4>T[ií]tulo|Cap[ií]tulo|Secci[oó]n)\b|\b(?P<t5>t[ií]tulo|cap[ií]tulo|secci[oó]n)\s+(?P<r5>anterior|siguiente)\b)"
                    rf"(?:\s+de\s+(?P<ley>esta\s+(?:Ley|Constituci[oó]n)|la\s+(?:Constituci[oó]n|{NOMLEY})))?", re.I)


def citas_a_divisiones(nodos, ncita):
    """Citas a títulos, capítulos y secciones: "el Título Cuarto de esta Constitución", "el presente Capítulo"."""
    N = {x["id"]: x for x in nodos}
    nv = lambda w: {"t": "tit", "c": "cap", "s": "sec"}[w[0].lower()]
    TIPO = {"tit": "título", "cap": "capítulo", "sec": "sección"}
    filas = []
    for x in nodos:
        if x["tipo"] != "párrafo" or re.search(r"\.(?:res|firma|preambulo)\b", x["id"]):
            continue
        a = x
        while a and a["tipo"] not in ("artículo", "transitorio"):
            a = N.get(a["padre"])
        cadena, d = {}, a.get("division")
        while d and N[d]["tipo"] != "ley":
            cadena[re.match(r"[a-z]+", d.split(".")[-1])[0]] = d
            d = N[d]["padre"]
        for m in RE_DIV.finditer(x["texto"]):
            num = lambda s: romano(s) if re.fullmatch("[IVX]+", s) else orden(s)
            externa = m["ley"] and not re.match(r"esta\b|la\s+Constituci", m["ley"], re.I)
            ley = "CPEUM" if m["ley"] and re.match(r"la\s+Constituci", m["ley"], re.I) else x["ley"]
            if m["c1"]:
                tit = f"{ley}.tit{num(m['n2'])}" if m["n2"] else cadena.get("tit")
                i, ruta = f"{tit}.cap{num(m['n1'])}", f"título {tit.split('tit')[-1]}, capítulo {num(m['n1'])}"
            elif m["t3"]:
                k = nv(m["t3"])
                base = ley if k == "tit" else cadena.get("tit" if k == "cap" else "cap")
                i, ruta = f"{base}.{k}{num(m['n3'])}", f"{TIPO[k]} {num(m['n3'])}"
            elif m["t4"]:
                k = nv(m["t4"])
                i, ruta = cadena.get(k), f"{TIPO[k]} (este mismo)"
            else:
                k = nv(m["t5"])
                b, n = re.match(r"(.*?)(\d+)$", cadena[k]).groups() if k in cadena else ("", 0)
                i, ruta = f"{b}{int(n) + (1 if m['r5'].lower() == 'siguiente' else -1)}", f"{TIPO[k]} ({m['r5'].lower()})"
            ncita += 1
            hay = not externa and i in N
            filas.append(dict(cita=f"C{ncita:04d}", clase="división", limite=None, origen=x["id"], pag=x["pag"],
                              zona="transitorio" if ".dec" in x["id"] else "cuerpo", ini=m.start(), fin=m.end(), fragmento=m[0],
                              ley_modo="expresa" if m["ley"] else "implícita", en_titulo=False, ruta=ruta, ley=None if externa else ley,
                              ley_citada=m["ley"][3:] if externa else None, candidatos=[i] if hay else [], existe_hasta=None, salto=False,
                              nombre_distinto=False, situacion="fuera_del_alcance" if externa else "destino_unico" if hay else "sin_destino",
                              id_buscado=None if hay or externa else i))
    return filas


def producto(rama):
    """Una ruta por cada combinación: "incisos a) y b) del artículo 131" -> dos rutas."""
    rutas = [""]
    for u in rama:
        rutas = [", ".join(filter(None, (q, f"{nom(u)} {e}"))) for q in rutas
                 for e in (u["etq"] if "etq" in u else [{"ant": "anterior", "sig": "siguiente"}.get(u["rel"], "ya citado")])]
    return rutas


def limite(rama, x, M):
    """De dónde sale el número de destinos de "anterior" o "siguiente"."""
    for u in rama:
        if u.get("rel") in ("ant", "sig"):
            if not u["plural"]:
                return "uno: está en singular"
            if u.get("n"):
                return f"expreso: el texto dice cuántos ({u['n']})"
            if u["rel"] == "sig" and t_fin_lista(x):
                return "la lista que abre este párrafo, completa"
            en_cuerpo = u["nv"] == "art" and M.ancestro(x, "artículo", "transitorio")["tipo"] == "artículo"
            regla = PARAM["articulos_en_plural_sin_numero" if en_cuerpo else "plural_anterior_sin_numero" if u["rel"] == "ant" else "plural_siguiente_sin_numero"]
            n = PARAM["cuantos_contiguos"]
            hasta = "desde el inicio de la misma lista" if u["rel"] == "ant" else "hasta el final de la misma lista"
            return {"toda_la_lista": f"por regla: {hasta}; el texto no dice cuántos", "contiguos": f"por regla: los {n} más cercanos; el texto no dice cuántos",
                    "indeterminado": f"indeterminado: el texto no dice cuántos; se anotan los {n} más cercanos como posibles"}[regla]
    return None


def agrupar(filas):
    """Una entrada por cita, con todos sus destinos juntos."""
    citas = {}
    for f in filas:
        c = citas.setdefault(f["cita"], {k: f[k] for k in ("clase", "origen", "pag", "zona", "ini", "fin", "fragmento")} | {"id": f["cita"], "limites": [], "destinos": []})
        if f["limite"] and f["limite"] not in c["limites"]:
            c["limites"].append(f["limite"])
        c["destinos"].append({"remision": f["id"], **{k: f[k] for k in ("ruta", "candidatos", "ley_citada", "existe_hasta", "situacion")}})
    return list(citas.values())


def id_buscado(f, ids):
    """Primer identificador de la ruta citada que no existe (Lean comprueba que no existe)."""
    act = f["ley"]
    for paso in f["ruta"].split(", "):
        nv, etq = paso.split(" ", 1)
        nv = "fr" if nv == "base" else next(k for k, v in NOMBRE.items() if v == nv)
        if nv == "fr" and etq.isdigit():
            etq = a_romano(int(etq))
        act += "." + nv + etq.replace(" ", "")
        if act not in ids:
            return act
    raise ValueError(f"{f['id']}: la ruta sí existe")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    datos = json.loads((RAIZ / "datos" / "nodos.json").read_text("utf-8"))
    filas, descartes, sueltas, titulos = extraer(datos["nodos"])
    texto = {n["id"]: n.get("texto") for n in datos["nodos"]}
    for f in filas:
        f["id_buscado"] = f.get("id_buscado") or (id_buscado(f, texto) if f["situacion"] == "sin_destino" else None)
        assert texto[f["origen"]][f["ini"]:f["fin"]] == f["fragmento"]
        assert not re.search(r"\w$", texto[f["origen"]][:f["ini"]]) or not f["fragmento"][0].isalnum(), "fragmento a media palabra"
        assert all(c in texto for c in f["candidatos"])
    (RAIZ / "datos" / "remisiones.json").write_text(json.dumps(
        {"corte": datos["corte"], "fuentes": datos["fuentes"], "remisiones": filas}, ensure_ascii=False, indent=1) + "\n", "utf-8")
    (RAIZ / "datos" / "citas.json").write_text(json.dumps(
        {"corte": datos["corte"], "parametros": PARAM, "citas": agrupar(filas)}, ensure_ascii=False, indent=1) + "\n", "utf-8")
    (RAIZ / "datos" / "reporte_remisiones.json").write_text(json.dumps(
        {"descartes": descartes, "sin_cubrir": sueltas, "titulos_y_capitulos": titulos}, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"{len({f['cita'] for f in filas})} citas, {len(filas)} remisiones; sin cubrir: {len(sueltas)}; descartes: {len(descartes)}; a títulos o capítulos: {len(titulos)}")
    c = collections.Counter((f["clase"], f["origen"].split(".")[0], f["zona"], f["situacion"]) for f in filas)
    for k, v in sorted(c.items()):
        print("  ", *k, v)


if __name__ == "__main__":
    main()
