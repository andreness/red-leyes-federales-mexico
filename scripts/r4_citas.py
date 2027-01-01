"""Red de leyes, paso 4: extrae las citas de cada ley a sus propios artículos y a otras leyes.

  python -I scripts/r4_citas.py

Cada cita guarda el lugar exacto y el fragmento literal. El programa anota además si la atribución es segura:
es segura cuando el texto dice de qué ley es el artículo; no lo es cuando hay que deducirlo.
Salidas: datos/red/catalogo.json y datos/red/citas/CLAVE.json
"""
import bisect
import collections
import concurrent.futures as cf
import datetime
import difflib
import html
import json
import re
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RED = RAIZ / "datos/red"
MAX_PARRAFO = 60000                                                   # las tarifas de aduana no son texto normativo
IGUALES = [{"Quintus", "Quinquies", "Quinque"}, {"Sexies", "Sexties", "Sextus"}, {"Septies", "Septimus"}, {"Octies", "Octavus"}, {"Nonies", "Novenus"}]


def llano(s):
    """Minúsculas y sin acentos, letra por letra: conserva las posiciones. «15 A de» pasa a «15-a de»."""
    s = re.sub(r"(?<=[\do.º°sr]) (?=(?![YOE] \d)[A-ZÑ](?:[\s,;.)]|$))", lambda m: "-" if re.search(r"(?:\d[oº°]?\.?|[Bb]is|[Tt]er|BIS|\b[Bb]is \d+)$", s[max(0, m.start() - 8):m.start()]) else " ", s)
    return "".join((unicodedata.normalize("NFD", c)[0] if c not in "ñÑ" else "ñ").lower()[:1] or " " for c in s)


def limpia(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


# ---------------------------------------------------------------- catálogo de nombres

def termino(ficha, corte):
    """(fecha, motivo) si el índice de la Cámara dice que la ley ya no rige. Un plazo «que no exceda del…» no cuenta: no da la fecha exacta."""
    f = lambda patron: (m := re.search(patron + r" (\d\d)/(\d\d)/(\d{4})", ficha)) and f"{m[3]}-{m[2]}-{m[1]}"
    if d := f(r"\( ?Declaratoria de Invalidez de(?: la|l) \w+ DOF"):
        return d, "invalidada por la Suprema Corte"
    d = f(r"[Aa]brogad[oa] el") or f(r"[Aa]brogad[oa] DOF")
    return (d, "abrogada") if d and d <= corte else (None, None)


def catalogo():
    fuente = json.loads((RAIZ / "fuentes/leyes.json").read_text("utf-8"))
    leyes, corte = fuente["leyes"], fuente.get("consultado") or str(datetime.date.today())
    C, nombres = [], {}
    # una ley abrogada conserva su clave aunque la lista crezca: las revisiones guardadas dependen de ella
    previo = json.loads((RED / "catalogo.json").read_text("utf-8")) if (RED / "catalogo.json").exists() else []
    claves = {llano(x["nombre"]): x["id"] for x in previo if x["tipo"] == "abrogada"}

    def alta(nombre, dest, forma):
        k = llano(limpia(nombre)).strip(" .,")
        if len(k) > 7:
            nombres.setdefault(k, (dest, forma))

    corta = lambda n: re.split(r",? reglamentaria de[l ]", n, maxsplit=1, flags=re.I)[0] if not re.match(r"ley reglamentaria", n, re.I) else n
    for x in leyes:
        n = x["nombre"][0] + x["nombre"][1:]
        n = re.sub(r"^([A-ZÁÉÍÓÚÑ]+)", lambda m: m.group(1).capitalize(), n)
        antes = re.search(r'Antes "([^"]+)"', x["ficha"])
        fin, motivo = termino(x["ficha"], corte)
        C.append({"id": x["id"], "nombre": n, "corto": corta(n), "tipo": "ley", "publicada": x["publicada"], "url": x["url"], "ficha": x["ficha"], "antes": antes and antes.group(1),
                  "fin": fin, "motivo_fin": motivo})
    for x in C:
        alta(x["nombre"], x["id"], "actual"); alta(x["corto"], x["id"], "actual")
    for x in C:
        if x["antes"]:
            alta(x["antes"], x["id"], "anterior"); alta(corta(x["antes"]), x["id"], "anterior")
    for n, i in (("Constitución General de la República", "CPEUM"), ("Constitución Federal", "CPEUM"), ("Constitución General de los Estados Unidos Mexicanos", "CPEUM"), ("Carta Magna", "CPEUM"),
                 ("Constitución General", "CPEUM"), ("Constitución Política", "CPEUM"), ("Ley de Responsabilidades Administrativas", "LGRA"),
                 ("Ley Orgánica del Congreso", "LOCG"), ("Ley de los Trabajadores al Servicio del Estado", "LFTSE")):
        alta(n, i, "actual" if i == "CPEUM" else "variante")
    pag = (RAIZ / "fuentes/indice_abrogadas.htm").read_bytes().decode("cp1252", "replace")
    abro = {}
    for f in re.findall(r"<tr.*?</tr>", pag, re.S | re.I):
        t = re.sub(r"^\d[\d ]*\s", "", limpia(f))
        m = re.match(r"((?:LEY|Ley|C[ÓO]DIGO|ESTATUTO)\s.+?)\s+(?:\(Antes \"([^\"]+)\"\)\s+)?DOF\s", t)
        if not m:
            continue
        fechas = re.findall(r"(\d{2})\s?/\s?(\d{2})\s?/\s?(\d{4})", t)
        n = re.sub(r"^([A-ZÁÉÍÓÚÑ]+)", lambda q: q.group(1).capitalize(), re.sub(r"(?<=\d{3}) (?=\d\b)", "", m.group(1)))
        fin = max("-".join(reversed(q)) for q in fechas)
        k = llano(corta(n))
        if k in nombres or llano(n) in nombres:
            continue                                                  # hay una vigente con el mismo nombre
        if k not in abro or abro[k]["fin"] < fin:
            abro[k] = {"nombre": n, "corto": corta(n), "fin": fin, "antes": m.group(2), "publicada": "-".join(reversed(fechas[0]))}
    sig = max((int(i[3:]) for i in claves.values()), default=0)
    for k, x in sorted(abro.items()):
        if llano(x["nombre"]) not in claves:
            sig += 1
            claves[llano(x["nombre"])] = f"ABR{sig:03d}"
        x.update(id=claves[llano(x["nombre"])], tipo="abrogada", motivo_fin="abrogada")
    for x in sorted(abro.values(), key=lambda x: x["id"]):
        C.append(x)
        alta(x["nombre"], x["id"], "actual"); alta(x["corto"], x["id"], "actual")
        if x["antes"]:
            alta(x["antes"], x["id"], "anterior")
    return C, nombres


# ---------------------------------------------------------------- gramática de las citas (sobre texto llano)

LATS = r"(?:bis|ter|quater|quintus|quinquies|quinque|sexties|sexies|sextus|septies|septimus|octies|octavus|nonies|novenus|undecies|duodecies|terdecies|quaterdecies|quindecies|decies)"
NUM = re.compile(rf"(\d{{1,3}},\d{{3}}|\d{{1,4}})(?![\d%])(?:o\b|\s?[º°])?\.?((?:\s?-\s?[a-zñ]{{1,2}}(?![\w)])|\s?-?\s?{LATS}\b(?:\s?-?\s?\d{{1,2}}(?![\d%]))?){{0,3}})")
NO_ART = re.compile(r"\s?(?:%|por ciento|dias?\b|anos?\b|meses|horas|pesos|veces|salarios|unidades|toneladas|metros|kilo|de (?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\b|/\d)")
ROM = r"(?:[ivxlc]+(?:-[a-zñ]\b(?!\))|\s(?:bis|ter|quater))?)\b"
ORDI = r"(?:primer[oa]?|segund[oa]|tercer[oa]?|cuart[oa]|quint[oa]|sext[oa]|septim[oa]|octav[oa]|noven[oa]|decim[oa](?: \w+)?|ultim[oa]|penultim[oa]|antepenultim[oa])"
LET = r"[\"“'(]?[a-zñ]{1,2}[\"”']?\)?"
SUB = re.compile(rf"""\s*,?\s*(?:(?:y|o|e|en|en su|en sus|su|sus|ambos|del?|a|al|así como|la|las|los|el)\s+)?(?:
   fracci[o]n(?:es)?\s+{ROM}(?:\s*(?:,|;|y|o|e|u|a|al|y/o)\s*(?:la\s)?{ROM}\b)*
 | (?:sub)?incisos?\s+{LET}(?![\w])(?:\s*(?:,|y|o|e|u|a|al|y/o)\s*{LET}(?!\w))*
 | (?:numeral(?:es)?|puntos?|parrafos?)\s+\d{{1,2}}(?:\s*(?:,|y|o|a|al)\s*\d{{1,2}}(?=\s*(?:,|y|de|del|,)))*
 | apartados?\s+["“]?[a-z]["”]?\b\)?(?:\s*(?:,|y|o)\s*["“]?[a-z]["”]?(?!\w))*
 | bases?\s+{ROM}(?:\s*(?:,|y|o|a)\s*{ROM}\b)*
 | {ORDI}(?:\s*(?:,|y|o|a|al)\s*{ORDI})*\s+(?:parrafos?|fracci[o]n|apartado)
 | parrafos?\s+{ORDI}(?:\s*(?:,|y|o|a|al)\s*{ORDI})*
 | (?:y\s)?{ROM}(?=\s*(?:,|;|y\s|o\s|de\s|del\s))(?<![\sy]c)(?<!\si)
)""", re.X)
CON = re.compile(r"\s*(,\s*(?:y|o|e|u|asi como)(?: tambien)?|,|;\s*(?:y|o|asi como)?|y/o|y|o|e|u|a|al|hasta(?: el)?|asi como|en relacion con|en correlacion con|en concordancia con)\s+(?:(?:en |de |a |con |por )?(?:el|los|del|al)\s+)?(?:(?:diverso|numeral|articulo)s?\s+)?(?=\d)")
COLA = re.compile(r"(?:\s*,?\s*(?:ambos|todos|respectivamente|inclusive|(?:y |o )?(?:los )?(?:demas |sus )?(?:relativos|correlativos|aplicables|conducentes|subsecuentes|siguientes|concordantes)(?: y (?:aplicables|relativos|siguientes|demas aplicables|correlativos|concordantes))?|en su caso)\b)*\s*,?\s*")
COSA = r"(?:ley|codigo(?: nacional)?|ordenamiento(?: legal| juridico)?|estatuto|reglamento|constitucion|ordenanza|cuerpo (?:legal|normativo)|decreto|presupuesto|instrumento)"
PROPIA = re.compile(rf"(?:de|del|en|a|contra|segun|conforme a)\s+(?:la\s+|el\s+|lo\s+)?(?:esta|este|presente)(?:\s+(?:misma?|mismo|propia|propio))?\s+{COSA}\b")
MISMA = re.compile(rf"(?:de|del)\s+(?:la\s+|el\s+)?(?:(?:propi[oa]|mism[oa])\s+{COSA}\b|(?:mism[oa]|propi[oa])\b|est[ae]\b(?!\s\w+(?:o|a)\b\s(?:se|que)))")
ANAFORA = re.compile(rf"(?:de|del)\s+(?:la\s+|el\s+)?(?:(?:dich|citad|referid|mencionad|aludid|señalad|invocad|indicad|multicitad|antes citad)[oa]s?|es[ae]|aquel|aquella|es[ae] mism[oa]|ultim[oa])\s+{COSA}\b|(?:de|del)\s+(?:la|el)\s+{COSA}\s+(?:citad|referid|mencionad|en cita|aludid|señalad|invocad|en comento)")
SOLA = re.compile(r"(?:de|del)\s+(?:la\s+|el\s+)?(?:ley|codigo|ordenamiento)\b(?!\s+(?:de|del|federal|general|nacional|organica|sobre|para|que|en materia|reglamentaria|local|estatal|penal|civil|fiscal|aduanera|agraria|minera|monetaria)\b)")
AJENO = re.compile(r"(?:de|del)\s+(?:la\s+|el\s+|las\s+|los\s+|su\s+|sus\s+|dich[oa]\s+|cit\w+\s+)?(?:convenio|convencion|tratado|acuerdo|decreto|reglamento|estatuto|protocolo|anexo|contrato|reglas|norma|bases|pacto|declaracion|carta|lineamientos|codigo|ley|leyes|constitucion|legislacion|resolucion)\b")
TRANSI = re.compile(r"(?:,?\s*(?:de los\s+)?(?:articulos\s+)?transitorios?\b|\s*de las disposiciones transitorias)")
CONSTI = re.compile(r"\s*constitucional(?:es)?\b")
INICIO = re.compile(r"\barticulos?\s+(?=\d)")
VECINO = re.compile(r"\b(?:el |al |del )?(?:articulo\s+(?:inmediato\s+)?(anterior|siguiente|precedente|que antecede|que precede))\b(?!\s*(?:transitorio))")
GENERICA = re.compile(r"(?:Ley|Código|Reglamento|Estatuto|Constitución)(?:\s(?:de|del|la|las|los|el|en|y|para|sobre|contra|por|al?|e|con|que)(?=\s(?:de |del |la |las |los |el |en |y |a |al |su |sus )?[A-ZÁÉÍÓÚÑ0-9])|\s[A-ZÁÉÍÓÚÑ][\wáéíóúñü]+|,(?=\s(?:[A-ZÁÉÍÓÚÑ][\wáéíóúñ]+\s)+(?:y|e)\s[A-ZÁÉÍÓÚÑ]))+")
OTRO_LUGAR = re.compile(r"\s*,?\s*(?:del? (?:el )?estado\b|para el distrito federal|del distrito federal|de la ciudad de mexico|de las entidades|local|de cada|de los estados(?! unidos mex))")
FEDERAL = re.compile(r"(?:Ley (?:General|Federal|Nacional|Orgánica|Reglamentaria|de|del|en|para|sobre)|Código (?:Federal|Nacional|Penal|Fiscal|Civil|de))\b")


def etiqueta(num, suf):
    out = str(int(num.replace(",", "")))
    for x in re.sub(r"[-–.]", " ", suf or "").split():
        out += " " + x.capitalize() if len(x) > 2 else " " + x if x.isdigit() else "-" + x.upper()
    return out


def lee_lista(t, i):
    """Desde el primer número: [(etiqueta, ini, fin, es_rango)], posición final."""
    out, rango = [], False
    while m := NUM.match(t, i):
        if NO_ART.match(t, m.end()):
            break
        fin = i = m.end()
        while t[fin - 1] in " .":
            fin -= 1
        out.append((etiqueta(m.group(1), m.group(2)), m.start(), fin, rango))
        if t[fin:i].strip() == "." and not re.match(r"\s*(?:[,;]|[yoea]\s|al\s|del?\s|fracc|parraf|incis|apart|primer|segund|ultim|penult)", t[i:]):
            return out, fin                                           # el punto cierra la oración
        while (s := SUB.match(t, i)) and s.end() > i:
            i = s.end()
        c = CON.match(t, i)
        if not c or not NUM.match(t, c.end()):
            break
        rango = c.group(1).strip() in ("a", "al", "hasta", "hasta el")
        sig = NUM.match(t, c.end())
        if NO_ART.match(t, sig.end()):
            break
        i = c.end()
    return out, i


# ---------------------------------------------------------------- una ley

C = N = RX = None


def prepara():
    global C, N, RX
    C, N = catalogo()
    rx = "|".join(re.escape(k).replace(r"\ ", r"\s+").replace(",", ",?") for k in sorted(N, key=len, reverse=True))
    RX = re.compile(rf"\b(?:{rx})(?!\w)")


CLAVES = {}
CORTOS = {}                                                          # nombres cortos que la propia ley define: «Ley General: La Ley General de…»
DEFINE = re.compile(r"^(?:[IVXLC]+(?: Bis| Ter)?\.|[a-zñ]+\)|\d+\.)?\s*[«“\"]?((?:Ley|Código)(?: [A-ZÁÉÍÓÚÑ][\wáéíóúñ]+){1,3})[»”\"]?\s?[:.]-?\s(?:A la|Al|La|El|la|el)?\s?(?=(?:Ley|Código)\s)")


def cortos(ley, arts):
    CORTOS.clear()
    if ley in ("CNPCF", "CNPP"):
        CORTOS["Código Nacional"] = ley
    for a in arts:
        for o in a["p"]:
            if (m := DEFINE.match(o)) and (x := RX.match(llano(o), m.end())):
                k = re.sub(r"\s+", " ", x.group())
                if (d := N.get(k)) and d[0] and llano(m.group(1)) not in N:
                    CORTOS[m.group(1)] = d[0]


def nombradas(o, t):
    """Leyes nombradas en el párrafo: [(ini, fin, destino, forma, nombre)]"""
    out = []
    for m in RX.finditer(t):
        k = re.sub(r"\s+", " ", m.group())
        dest, forma = N.get(k) or CLAVES.setdefault(k, next((v for q, v in N.items() if q.replace(",", "") == k.replace(",", "")), (None, None)))
        if not o[m.start()].isupper() and k.split()[0] in ("ley", "codigo", "estatuto", "reglamento", "constitucion") and dest and len(k) < 26:
            continue
        if dest != "CPEUM" or not k.endswith("mexicanos"):
            if OTRO_LUGAR.match(t, m.end()):
                out.append((m.start(), m.end(), None, "otro lugar", o[m.start():m.end()] + OTRO_LUGAR.match(t, m.end()).group()))
                continue
        out.append((m.start(), m.end(), dest, forma, o[m.start():m.end()]))
    ocup = [(a, b) for a, b, *_ in out]
    for m in re.finditer(r"\bConstitución\b", o):
        if not any(a <= m.start() < b for a, b in ocup) and not re.match(r"\s*(?:pol[ií]tica del? (?:los )?estados?\b(?! unidos)|locale?s?|estatal|pol[ií]ticas?|del? (?:la |el |cada )?[A-ZÁÉÍÓÚe])", o[m.end():]) and not re.search(r"\b(?:[Ee]sta|[Pp]resente)\s$", o[:m.start()]):
            out.append((m.start(), m.end(), "CPEUM", "abreviada", "Constitución"))
            ocup.append((m.start(), m.end()))
    for m in GENERICA.finditer(o):
        g = re.split(r"\s(?:y|o|e|en|con)\s(?:(?:la|el|al|del?|los|las|sus?)\s)*(?:de la\s)?(?:Ley|Código|Reglamento|Presupuesto|Proyectos?|Estatuto|Tratados|Normas|Capítulo|Título|Municipio|Poderes)|\s[XVI]+$", m.group())[0].rstrip(" ,")
        if any(a < m.start() + len(g) and m.start() < b for a, b in ocup):
            # el nombre real sigue más allá del catalogado: «Ley General de Salud Mental»
            for j, x in enumerate(out):
                if x[0] == m.start() and x[2] and m.start() + len(g) > x[1] and re.match(r"\s(?:del?|en|para|sobre)\s(?!la (?:Ley|Constit)|el (?:C[oó]digo|Reg)|M[eé]xico|los T[eé]r)(?:la |el |los |las )?[A-ZÁÉÍÓÚÑ]", o[x[1]:m.start() + len(g)]) and x[2] != "CPEUM":
                    out[j] = (x[0], m.start() + len(g), None, "nombre más largo", g)
            continue
        if " " not in g or re.search(r"\b(?:[Ee]sta|[Ee]ste|[Pp]resente|[Pp]ropia)\s$", o[:m.start()]):
            continue                                                  # «esta Ley y su Reglamento»: habla de sí misma
        if g in CORTOS:
            out.append((m.start(), m.start() + len(g), CORTOS[g], "nombre corto", g))
            continue
        k = llano(g)
        inicio = {v[0] for q, v in N.items() if q.startswith(k + " ") or q.startswith(k + ",")} if len(k) > 20 else set()
        local = re.search(r"(?i)distrito federal|entidad|de los estados|del estado$|ética|conducta|ingresos|del tribunal$|del instituto$", g)
        if inicio and m.start() + len(g) >= len(o.rstrip()) - 1 and len(inicio) == 1:
            out.append((m.start(), m.start() + len(g), inicio.pop(), "variante", g))
            continue
        cerca = difflib.get_close_matches(k, N, 1, .93) if len(k) > 18 and FEDERAL.match(g) and not OTRO_LUGAR.match(t, m.end()) else None
        if cerca:
            out.append((m.start(), m.start() + len(g), N[cerca[0]][0], "variante", g))
        else:
            out.append((m.start(), m.start() + len(g), None, "no localizada" if not inicio and not local and FEDERAL.match(g) and len(g.split()) > 3 and not OTRO_LUGAR.match(t, m.end()) else "otro documento", g))
    return sorted(out)


def atribuye(o, t, i, noms, ini, yo, previa=False):
    """¿De qué ley son los artículos que terminan en i? -> (destino, segura, cómo, fin, nombre)"""
    m = TRANSI.match(t, i)
    if m:
        return "transitorio", True, "", m.end(), None
    m = CONSTI.match(t, i)
    if m:
        return "CPEUM", True, "«constitucional»", m.end(), None
    j = COLA.match(t, i).end()
    if m := TRANSI.match(t, j):
        return "transitorio", True, "", m.end(), None
    antes = [x for x in noms if x[1] <= ini]
    for a, b, d, forma, nom in noms:
        if a >= j and re.fullmatch(r"\s*(?:de|del|en|a|segun)\s+(?:la\s+|el\s+|las\s+|los\s+)?(?:(?:citad|referid|propi|mencionad|vigente|mism|dich)\w*\s+)?", t[j:a]):
            return d, bool(d) and forma in ("actual", "abreviada"), forma, b, nom
        if a > j:
            break
    if m := PROPIA.match(t, j):
        return yo, True, "propia", m.end(), None
    ultima = next((x for x in reversed(antes) if x[2] and x[2] != yo), None)
    if m := ANAFORA.match(t, j):
        return (ultima[2], False, "se refiere a la ley nombrada antes", m.end(), None) if ultima else (None, False, "«dicha ley» sin nombre antes", m.end(), None)
    if m := MISMA.match(t, j):
        return (ultima[2], False, "«la misma» después de nombrar otra ley", m.end(), None) if ultima else (yo, True, "propia", m.end(), None)
    if m := SOLA.match(t, j):
        return yo, False, "«la Ley», sin decir cuál", m.end(), None
    if m := AJENO.match(t, j):
        return None, False, "otro documento", m.end(), o[m.start():m.end()]
    if antes and ini - antes[-1][1] < 45 and re.fullmatch(r"[\s,]*(?:y\s)?(?:en particular|particularmente|en especial|especificamente|concretamente)?[\s,]*(?:en|conforme a|por|de acuerdo con|segun)?\s*(?:lo dispuesto (?:en|por)\s*)?(?:sus?|los|el)\s*", t[antes[-1][1]:ini]):
        return antes[-1][2], False, "la ley se nombra antes del artículo", i, None
    frase = max(t.rfind(". ", 0, ini), t.rfind("; ", 0, ini))
    otra = ultima and ultima[0] > frase or previa
    return yo, not otra, "sin nombre de ley" if not otra else "sin nombre de ley, después de nombrar otra", i, None


def una(ley):
    d = json.loads((RED / f"leyes/{ley}.json").read_text("utf-8"))
    arts, out = d["articulos"], []
    cortos(ley, arts)
    for k, a in enumerate(arts):
        previa = False                                                # ¿ya se nombró otra ley en este artículo?
        if a["der"] or ley == "LIGIE_2022" and a["et"] == "1":        # la tarifa de aduana no es texto normativo
            continue
        for q, o in enumerate(a["p"]):
            if len(o) > MAX_PARRAFO:
                continue
            t = llano(o)
            if not re.search(r"articulo|ley|codigo|constituc|estatuto|carta magna|reglamento", t):
                continue
            if re.match(r"\[+art", t):                                # rótulos entre corchetes de decretos invalidados
                continue
            noms = nombradas(o, t)
            usados, hasta = set(), 0
            pos = [m for m in INICIO.finditer(t)]
            for m in pos:
                if m.start() < hasta:
                    continue
                ini, i = m.start(), m.end()
                while True:
                    lista, fin = lee_lista(t, i)
                    if not lista:
                        break
                    dest, segura, como, f2, nom = atribuye(o, t, fin, noms, ini, ley, previa)
                    if dest == "transitorio":
                        hasta = f2
                        break
                    for x in noms:
                        if fin <= x[0] < f2:
                            usados.add(x)
                    previo = t[max(0, ini - 130):ini]
                    ctx = "deroga" if re.search(r"\b(?:se |quedan? |fue(?:ron)? )?(?:derog|abrog)\w*[^.;]{0,120}$", previo) else None
                    out.append({"a": k, "p": q, "ini": ini, "fin": max(f2, fin), "ley": dest, "segura": segura, "como": como, "nombre": nom, "ctx": ctx,
                                "arts": [[e, r] for e, _, _, r in lista]})
                    hasta = max(f2, fin)
                    # «…5 y 6 de la Ley X; 14 y 15 del Código Y»
                    c = re.match(r"\s*(?:,|;)?\s*(?:y|o|asi como|e)?\s*(?:(?:los|el|en los|en el|de los|del)\s+)?(?:articulos?\s+)?(?=\d)", t[hasta:]) if f2 > fin and dest != ley else None
                    if not c or not c.group().strip():
                        break
                    i = hasta + c.end()
                    prueba, pf = lee_lista(t, i)
                    if not prueba or not (c.group().strip().endswith(("articulo", "articulos")) or re.match(r"\s*,?\s*de(?:l| la)\b", t[pf:])):
                        break
                    ini = prueba[0][1]
            previa = previa or any(x[2] != ley and x[3] != "otro documento" for x in noms)
            for m in VECINO.finditer(t):
                j = k - 1 if m.group(1) != "siguiente" else k + 1
                if 0 <= j < len(arts) and not re.match(r"\s*(?:de(?:l| la)\s|,? transit)", t[m.end():]):
                    out.append({"a": k, "p": q, "ini": m.start(), "fin": m.end(), "ley": ley, "segura": True, "como": "vecino", "nombre": None, "ctx": None, "arts": [[arts[j]["et"], False]]})
            for x in noms:
                if x not in usados and x[2] != ley:
                    out.append({"a": k, "p": q, "ini": x[0], "fin": x[1], "ley": x[2], "segura": x[3] in ("actual", "abreviada"), "como": x[3], "nombre": x[4], "ctx": "deroga" if re.search(r"(?:derog|abrog)\w*[^.;]{0,120}$", t[max(0, x[0] - 130):x[0]]) else None, "arts": []})
    # el nombre de otra ley contiene «Artículo 105 de la Constitución»: no es una cita aparte
    out = [c for c in out if c["ley"] or c["nombre"] not in (None, "de la Constitución", "de la Ley", "del Reglamento", "Ley de", "de", "de acuerdo")]
    out.sort(key=lambda c: (c["a"], c["p"], c["ini"], -c["fin"]))
    (RED / f"citas/{ley}.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8")
    return ley, len(out), collections.Counter((c["como"], bool(c["arts"])) for c in out)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    (RED / "citas").mkdir(parents=True, exist_ok=True)
    cat, _ = catalogo()
    (RED / "catalogo.json").write_text(json.dumps(cat, ensure_ascii=False, indent=0), "utf-8")
    ids = sys.argv[1:] or sorted((x["id"] for x in cat if x["tipo"] == "ley"), key=lambda i: -(RED / f"leyes/{i}.json").stat().st_size)
    tot, n = collections.Counter(), 0
    with cf.ProcessPoolExecutor(6, initializer=prepara) as ex:
        for ley, k, c in ex.map(una, ids):
            n += k
            tot += c
    print(n, "citas en", len(ids), "leyes;", sum(x["tipo"] == "abrogada" for x in cat), "abrogadas en el catálogo")
    for k, v in tot.most_common():
        print(f"  {v:6d} {k}")


if __name__ == "__main__":
    main()
