"""Red de leyes, paso 3: separa cada ley en divisiones, artículos y párrafos.

  python -I scripts/r3_articulos.py [CLAVE ...]

Solo el cuerpo de la ley: los transitorios y los decretos de reforma quedan fuera.
Un encabezado cuenta solo si respeta el orden de los artículos (la cadena creciente más larga);
así una línea que empieza con «Artículo 5 de la Ley…» no se toma por un artículo nuevo.
Salidas: datos/red/leyes/CLAVE.json y datos/red/reporte_articulos.json
"""
import bisect
import collections
import concurrent.futures as cf
import json
import re
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
TXT, SAL = RAIZ / "datos/red/texto", RAIZ / "datos/red/leyes"
LAT = ("bis", "ter", "quater", "quintus", "quinquies", "quinque", "sexties", "sexies", "sextus", "septies", "septimus", "octies", "octavus", "nonies", "novenus",
       "decies", "undecies", "duodecies", "terdecies", "quaterdecies", "quindecies")
_l = r"(?:" + "|".join(sorted((x.replace("quater", "qu[aá]ter") for x in LAT), key=len, reverse=True)) + r")"
# 15, 1o., 1,099, 15-A, 15 A, 15 Bis, 15 Bis 1, 32-B Bis, 684-A, 26-LL. En «Artículo 74- El Ejecutivo» o «890- Se deroga» el guion solo separa: no hay 74-EL ni 890-SE
SUF = rf"(?:\s*[-–]\s*(?-i:LL|[A-ZÑ])(?![\wáéíóúÁÉÍÓÚ])|[-–]\d{{1,2}}(?=\s*[.\-–])|\s+[A-Za-zÑ](?=\s*[.\-–]|\s*$|\s+bis)|\s*[-–]?\s*{_l}(?![\wáéíóú])(?:\s*[-–]?\s*(?:\d{{1,2}}(?![\d.,]\d)|[A-Z](?![\wáéíóú])))?)"
RE_CAB = re.compile(rf"\s*[\"“]?(?:ART[IÍ]CULO|Art[ií]culo|Art\.)\s+(\d{{1,3}},\d{{3}}|\d{{1,4}})\s*(?:/?[oO](?![\wáéíóú])|º|°|(?-i:a)(?=\.))?(?:\.(?=\s?[-–]\s?[A-ZÑ]{{1,2}}(?:\s+bis)?\s*[.\-–]|\s+{_l}))?((?:{SUF}){{0,2}})\s*(\.\s*[-–—]?|[-–—]|:|(?=\s*$)|(?=\s+[A-ZÁÉÍÓÚ(]))", re.I)
RE_CAB1 = re.compile(r"\s*[\"“]?(?:ART|Art)")
_t = r"(?:(?:art[ií]culos?|disposiciones)\s+)?t\s?r\s?a\s?n\s?s\s?i\s?t\s?o\s?r\s?i\s?[oa]\s?s?"
# «TRANSITORIOS»; con complemento, solo en mayúsculas: «ARTÍCULOS TRANSITORIOS DE DECRETOS DE REFORMA»; o anunciados: «ARTÍCULO SEGUNDO. Se establecen las siguientes disposiciones transitorias de la Ley…»
RE_TRANS = re.compile(rf"^\s*(?:(?i:{_t})\s*[.:]?\s*-?$|(?:(?:ART[IÍ]CULOS?|DISPOSICIONES)\s+)?TRANSITORI[OA]S?\s+DEL?\s[^a-záéíóúñ]+$|ART[IÍ]CULO\s[A-ZÁÉÍÓÚ ]+\.\s*-?\s*Se establecen las siguientes disposiciones transitorias\b)")
ORD = r"(?:primer[oa]?|segund[oa]|tercer[oa]?|cuart[oa]|quint[oa]|sext[oa]|s[eé]ptim[oa]|octav[oa]|noven[oa]|d[eé]cim[oa]\s?\w*|und[eé]cim[oa]|duod[eé]cim[oa]|vig[eé]sim[oa]\s?\w*|trig[eé]sim[oa]\s?\w*|[uú]nic[oa]|preliminar|[IVXLC]+(?:\s*[-–]?\s*(?:bis|ter|qu[aá]ter|[A-Z]))?(?:\s\d)?|\d{1,2}|[A-Z])"
RE_DIV = re.compile(rf"^\s*(LIBRO|T[IÍ]TULO|CAP[IÍ]TULO|SECCI[OÓ]N|APARTADO)\s+({ORD})(?![\wáéíóú])\s*[.:\-–]*\s*(.*)$", re.I)
NIVEL = {"libro": 1, "titulo": 2, "capitulo": 3, "seccion": 4, "apartado": 5}
RE_NOTA = re.compile(r"^[(]?(?:Art[ií]culo|Fracci[oó]n|P[aá]rrafo|Inciso|Sub ?inciso|Apartado|Numeral|Base|Reforma|Fe de erratas|Denominaci[oó]n|Cap[ií]tulo|T[ií]tulo|Secci[oó]n|Libro|Encabezado|Tabla|Tarifa|Cuadro|Rubro|Ep[ií]grafe|Subsecci[oó]n|N[uú]mero|Punto|Anexo|Cantidad|Ver|Aclaraci[oó]n|Declarad|Definici[oó]n)"
                     r"[^\n]{0,400}?DOF[ -]*\d{2}-\d{2}-\d{4}", re.I)
RE_NOTA2 = re.compile(r"(?:Multas?|Cuotas?|Montos?|Sumas?|Derogaci[oó]n del|Adici[oó]n del|Reforma al)\b[^\n]{0,400}?DOF[ -]*\d{2}-\d{2}-\d{4}", re.I)  # otras formas menos comunes
RE_CORTE = re.compile(r"(?:[\wáéíóú]+ ){1,9}?(?:que |con |y )?(?:“?recupera su vigencia|declara(?:d[oa]s?|toria)).{0,300}?\bSCJN\b.{0,300}?\d{2}-\d{2}-\d{4}")  # invalidez o recuperación de vigencia por sentencia
RE_CORTE1 = re.compile(r"\s*(?:[\wáéíóú]+ ){1,9}?(?:que |con |y )?(?:“?recupera su vigencia|declara(?:d[oa]s?|toria)).*\b(?:SCJN|inv[aá]lid[oa]s?|[Ii]nvalidez|vigencia)\b")
RE_DEROG = re.compile(r"^(?:\W*(?:se\s+)?derog(?:a|an|ad[oa]s?)\b\W*)+$", re.I)
RE_DER1 = re.compile(r"^\W*(?:se\s+)?derog(?:a|an|ad[oa]s?)\s*(?:[.)]|Nota)", re.I)
ORDINALES = {x: i for i, x in enumerate("primero segundo tercero cuarto quinto sexto septimo octavo noveno decimo undecimo duodecimo".split(), 1)}
RE_PAL = re.compile(r"\s*(?:ART[IÍ]CULO|Art[ií]culo)\s+([A-Za-zÁÉÍÓÚáéíóú]+)\s*(\.\s*[-–]?|[-–])")


def llano(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower()


def etiqueta(num, suf):
    """('48', ' BIS 1') -> '48 Bis 1'; ('15', ' - A') -> '15-A'"""
    n = str(int(num.replace(",", "")))
    s = re.sub(r"[-–]", " ", suf or "").split()
    out = n
    for x in s:
        k = llano(x)
        if k in LAT:
            out += " " + k.capitalize()
        elif x.isdigit():
            out += " " + x
        else:
            out += "-" + x.upper()
    return out


def lineas(texto):
    """Quita los encabezados y pies que se repiten en cada página. -> [(página, línea)]"""
    pags = texto.split("\f")
    veces = collections.Counter(l.strip() for p in pags for l in {re.sub(r"\s+", " ", x.strip()) for x in p.split("\n")[:9]} if l.strip())
    rep = {l for l, n in veces.items() if n > max(1, len(pags) * .5)}
    out = []
    for i, p in enumerate(pags, 1):
        L = p.split("\n")
        for j, l in enumerate(L):
            s = re.sub(r"\s+", " ", l.strip())
            if (j < 9 and s in rep) or re.fullmatch(r"(?:P[aá]gina )?\d+ de \d+", s) or (j < 9 and re.match(r"(?:CÁMARA DE DIPUTADOS DEL H|Secretar[ií]a (?:General|de Servicios Parl)|[ÚU]ltima Reforma DOF|Nuev[oa] (?:Ley|C[oó]digo) DOF)", s)):
                continue
            out.append((i, l.rstrip()))
        out.append((i, ""))
    # nota de reforma en la misma línea que el artículo: se separa
    sep = []
    for i, l in out:
        m = re.search(r"\s{6,}(?=\(?(?:Art[ií]culo|Fracci[oó]n|P[aá]rrafo|Inciso|Reforma)\s[^.]{0,60}DOF)", l)
        sep += [(i, l[:m.start()]), (i, l[m.end():])] if m and l[:m.start()].strip() else [(i, l)]
    return sep


def cadena(cands):
    """Subcadena no decreciente más larga (por número); los que tienen separador claro valen más."""
    if not cands:
        return []
    mejor, previo = [], []
    # Fenwick de máximos sobre el número de artículo
    tam = max(c[1] for c in cands) + 2
    arb = [(0, -1)] * (tam + 1)
    for i, c in enumerate(cands):
        k, m = c[1] + 1, (0, -1)
        while k > 0:
            m = max(m, arb[k]); k -= k & -k
        v = m[0] + c[4]
        mejor.append(v); previo.append(m[1])
        k = c[1] + 1
        while k <= tam:
            arb[k] = max(arb[k], (v, i)); k += k & -k
    i = max(range(len(cands)), key=lambda j: mejor[j])
    sal = []
    while i >= 0:
        sal.append(i); i = previo[i]
    return sal[::-1]


def en_palabras(L):
    """Encabezados con el número en palabras, «ARTÍCULO PRIMERO.-»: [(línea, número, fin del encabezado)]"""
    return [(i, ORDINALES[llano(m.group(1))], m.end()) for i, (_, l) in enumerate(L) if (m := RE_PAL.match(l)) and llano(m.group(1)) in ORDINALES]


def corta_cuerpo(L):
    """Posición donde empiezan los transitorios: el primer rótulo tras el cual la numeración no continúa."""
    cab = []
    for i, (_, l) in enumerate(L):
        if RE_CAB1.match(l) and (m := RE_CAB.match(l)):
            cab.append((i, int(m.group(1).replace(",", ""))))
    if len(cab) < 2:
        cab = [(i, n) for i, n, _ in en_palabras(L)]
    pos = [c[0] for c in cab]
    for i, (_, l) in enumerate(L):
        if RE_TRANS.match(l):
            k = bisect.bisect(pos, i)
            if k < 1:
                continue
            antes = max(n for _, n in cab[max(0, k - 6):k])
            sig = [n for _, n in cab[k:k + 3]]
            if len(sig) == 3 and all(antes < n <= antes + 6 for n in sig):
                continue
            return i
    return len(L)


def encabezados(L):
    """-> ({línea: (etiqueta, fin del encabezado)}, etiquetas repetidas)"""
    cands = []
    for i, (pag, l) in enumerate(L):
        if RE_CAB1.match(l) and (m := RE_CAB.match(l)):
            resto = l[m.end():]
            if re.match(r"\s*(?:reformad|adicionad|derogad)[oa]s? DOF", resto, re.I):
                continue
            fuerte = bool(m.group(3).strip()) or not resto.strip()
            previa = L[i - 1][1].strip() if i else ""
            cands.append((i, int(m.group(1).replace(",", "")), etiqueta(m.group(1), m.group(2)), m.end(), 1.0 if fuerte and not previa else .55 if fuerte else .3))
    if len(cands) < 2:                                                # leyes breves con «ARTÍCULO PRIMERO»
        cands += [(i, n, str(n), fin, 1.0) for i, n, fin in en_palabras(L)]
    vistos, dup = {}, []
    for k in cadena(cands):
        i, n, et, fin, peso = cands[k]
        if et in vistos:
            dup.append(et)
            if not (vistos[et][2] < .5 < peso):                       # «…a que se refiere el / Artículo 11 de la presente Ley» pierde ante «Artículo 11.-»
                continue
        vistos[et] = (i, fin, peso)
    elegidos = {i: (et, fin) for et, (i, fin, _) in vistos.items()}
    return elegidos, dup


def sangria(l):
    return len(l) - len(l.lstrip())


def es_nota(s):
    return bool(RE_NOTA.match(s) or RE_NOTA2.match(s) or RE_CORTE.match(s))


def empieza_nota(L, i, previa):
    """¿En este renglón empieza una nota? Las largas traen la fecha del DOF uno o varios renglones después, todos pegados a la derecha."""
    l = L[i][1]
    if es_nota(l.strip()):
        return True
    return (sangria(l) - sangria(previa) >= 20 or bool(RE_CORTE1.match(l))) and es_nota(" ".join(x.strip() for _, x in L[i:i + 4]))


def centradas(L):
    """Líneas centradas en su página: la sangría de la izquierda es parecida al hueco de la derecha.

    El ancho se mide solo con renglones que empiezan en el margen; las notas de reforma van pegadas a la derecha y lo falsean.
    """
    sang = [len(l) - len(l.lstrip()) if l.strip() else 0 for _, l in L]
    izq, der = {}, {}
    for (pag, l), a in zip(L, sang):
        if l.strip():
            izq[pag] = min(izq.get(pag, 999), a)
    for (pag, l), a in zip(L, sang):
        if l.strip() and a - izq[pag] < 8:
            der[pag] = max(der.get(pag, 0), len(l.rstrip()))
    normal = sorted(der.values())[len(der) // 2] if der else 100
    out = set()
    for i, ((pag, l), s) in enumerate(zip(L, sang)):
        if l.strip():
            a, b = s - izq[pag], max(der.get(pag, 0), normal) - len(l.rstrip())
            if a >= 10 and b >= 8 and abs(a - b) <= max(10, .35 * (a + b)):
                out.add(i)
    return out


def articulos(L):
    """Como una, pero sin descartar texto: lo que parece un rótulo suelto se guarda aparte en «rotulos»."""
    elegidos, _ = encabezados(L)
    centro = centradas(L)
    divs, arts, pila, act, bloque, pend = [], [], [], None, [], None

    def cierra():
        nonlocal bloque, pend
        s = re.sub(r"\s+", " ", " ".join(l for _, l in bloque)).strip()
        medio = bool(bloque) and all(i in centro for i, _ in bloque)
        metido = min((sangria(l) for _, l in bloque if l.strip()), default=0)
        bloque = []
        if not s:
            return
        if act is not None and es_nota(s):
            (act if pend is None else divs[pend])["notas"].append(s)  # después de un «Capítulo…» la nota es del capítulo, no del artículo anterior
            return
        d = RE_DIV.match(s)
        if d and len(s) < 260 and not s.endswith((";", ",")) and (medio or d.group(1).isupper() or metido >= 10 and d.group(1)[0].isupper() and len(s) < 90):
            niv = NIVEL[llano(d.group(1))]
            while pila and divs[pila[-1]]["nivel"] >= niv:
                pila.pop()
            divs.append({"tipo": llano(d.group(1)), "como": d.group(1).capitalize(), "num": d.group(2), "nombre": d.group(3).strip(), "nivel": niv, "padre": pila[-1] if pila else -1, "notas": []})
            pila.append(len(divs) - 1)
            pend = pila[-1]
            aparta()
            return
        if pend is not None and (medio or s.isupper()) and len(s) < 260 and not divs[pend]["nombre"]:
            divs[pend]["nombre"] = s
            return
        if act is None:
            return
        rotulo = medio and act["p"] and len(s) < 200 and not re.search(r"[.;:,]$", s) and not re.match(r"\W*[Ss]e\s+deroga|\W*[Dd]eroga|[a-zñ\d]|[IVXLC]+\s?[.)\-–]|[A-Z]\s?[.)]", s)
        if act["p"] and s[:1].islower() and not re.match(r"[a-zñ]\s?[).]|[ivx]+[).]", s) and not re.search(r"[.;:]$", act["p"][-1]):
            act["p"][-1] += " " + s                                   # párrafo partido por el cambio de página
            act["cola"] = 0
        else:
            act["p"].append(s)
            act["cola"] = act["cola"] + 1 if rotulo else 0

    def aparta():
        """Los rótulos que quedaron justo antes de otro artículo o división no son texto del artículo anterior."""
        if act is not None and act["cola"]:
            n = len(act["p"]) - act["cola"]
            act["rotulos"] += act["p"][n:]
            act["p"], act["cola"] = act["p"][:n], 0

    for i, (pag, l) in enumerate(L):
        if i in elegidos:
            cierra()
            aparta()
            et, fin = elegidos[i]
            pend = None
            act = {"et": et, "pag": pag, "div": pila[-1] if pila else -1, "p": [], "notas": [], "rotulos": [], "cola": 0}
            arts.append(act)
            if l[fin:].strip(" .-–"):
                bloque = [(i, l[fin:])]
            continue
        if not l.strip():
            cierra()
            continue
        if (RE_DIV.match(l) and i in centro) or (bloque and empieza_nota(L, i, bloque[-1][1])):
            cierra()
        elif bloque and sangria(bloque[-1][1]) - sangria(l) >= 20 and es_nota(" ".join(x.strip() for _, x in bloque)):
            cierra()                                                  # la nota va pegada a la derecha; lo que sigue desde el margen ya es texto de la ley
        bloque.append((i, l))
    cierra()
    aparta()
    return divs, arts


def segunda(ley):
    """Lo que dice la otra lectura del PDF («-raw») de cada encabezado de artículo: {artículo: 1 si parece derogado, 0 si no}."""
    L = lineas((TXT / f"{ley}.b.txt").read_text("utf-8"))
    L, out = [l for _, l in L[:corta_cuerpo(L)]], {}
    for i, l in enumerate(L):
        if RE_CAB1.match(l) and (m := RE_CAB.match(l)):
            e = etiqueta(m.group(1), m.group(2))
            out[e] = out.get(e, 0) | bool(re.match(r"\W*(?:se\s+)?derog", " ".join([l[m.end():], *L[i + 1:i + 3]])[:160], re.I))
    return {e: int(v) for e, v in out.items()}


def una(ley):
    L = lineas((TXT / f"{ley}.a.txt").read_text("utf-8"))
    L = L[:corta_cuerpo(L)]
    _, dup = encabezados(L)
    divs, arts = articulos(L)
    divs = [{k: d[k] for k in ("tipo", "num", "nombre", "nivel", "padre")} for d in divs]
    arts = [{k: a[k] for k in ("et", "pag", "div", "p", "notas")} for a in arts]
    for a in arts:
        t = " ".join(a["p"])
        # todo el texto es «(Se deroga)»; lo que sigue, si es breve, es una nota o el rótulo del capítulo también derogado
        a["der"] = bool(RE_DEROG.match(t)) or bool(RE_DER1.match(t) and (len(t) < 130 or "Nota:" in t[:40]) and not re.search(r"(?:^|\s)(?:[IVX]+\s*[.\-)]|[a-z]\))", t)) or (
            not t and any(re.search(r"[Aa]rt[ií]culo[^.]*derogado|Derogado", n) for n in a["notas"][-1:]))
        a["vacio"] = not t
        if a["der"]:
            a["notas"] += re.findall(r"(?:Art[ií]culo|Cap[ií]tulo|T[ií]tulo|Fe de erratas|Derogado|Nota:)[^.]*DOF[^.]*", t)
            a["p"] = ["(Se deroga)."]
    (SAL / f"{ley}.json").write_text(json.dumps({"id": ley, "divisiones": divs, "articulos": arts, "segunda": segunda(ley)}, ensure_ascii=False, separators=(",", ":")), "utf-8")
    nums = sorted({int(re.match(r"\d+", a["et"]).group()) for a in arts})
    faltan = sorted(set(range(1, (nums[-1] if nums else 0) + 1)) - set(nums))
    return {"ley": ley, "articulos": len(arts), "derogados": sum(a["der"] for a in arts), "vacios": [a["et"] for a in arts if a["vacio"] and not a["der"]],
            "ultimo": nums[-1] if nums else 0, "faltan": faltan, "repetidos": dup, "divisiones": len(divs), "letras": sum(len(p) for a in arts for p in a["p"])}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    SAL.mkdir(parents=True, exist_ok=True)
    ids = sys.argv[1:] or [x["id"] for x in json.loads((RAIZ / "fuentes/leyes.json").read_text("utf-8"))["leyes"]]
    with cf.ProcessPoolExecutor(6) as ex:
        R = list(ex.map(una, ids, chunksize=4))
    rep = RAIZ / "datos/red/reporte_articulos.json"
    previo = {r["ley"]: r for r in json.loads(rep.read_text("utf-8"))} if sys.argv[1:] and rep.exists() else {}
    rep.write_text(json.dumps([*(previo | {r["ley"]: r for r in R}).values()], ensure_ascii=False, indent=0), "utf-8")
    print(len(R), "leyes,", sum(r["articulos"] for r in R), "artículos,", sum(r["derogados"] for r in R), "derogados,", sum(r["letras"] for r in R) // 10**6, "M de letras,", sum(r["divisiones"] for r in R), "divisiones")
    for r in R:
        if r["faltan"] or r["vacios"] or r["repetidos"] or r["articulos"] < 4:
            print(r["ley"], r["articulos"], "últ", r["ultimo"], "| faltan", len(r["faltan"]), r["faltan"][:12], "| vacíos", len(r["vacios"]), r["vacios"][:5], "| rep", r["repetidos"][:5])


if __name__ == "__main__":
    main()
