"""Etapa 2: convierte los PDF oficiales en nodos.

ley > artículo > apartado > fracción > inciso > numeral > párrafo

Todo el texto vive en los párrafos; los demás nodos solo los agrupan.
Salidas: datos/nodos.json y datos/reporte_nodos.json
Las reglas se apoyan en el texto, la sangría y las líneas en blanco del PDF.
Lo dudoso no se resuelve en silencio: queda anotado en el reporte.
"""
import collections
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
LEYES = {
    "CPEUM": {"nombre": "Constitución Política de los Estados Unidos Mexicanos", "original": "1917-02-05"},
    "LAmp": {"nombre": "Ley de Amparo, Reglamentaria de los Artículos 103 y 107 de la "
                       "Constitución Política de los Estados Unidos Mexicanos", "original": "2013-04-02"},
}
MESES = {m: i for i, m in enumerate("enero febrero marzo abril mayo junio julio agosto septiembre "
                                    "octubre noviembre diciembre".split(), 1)}


def sin_acentos(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c))


# ---------------------------------------------------------------- numeración

def romano(s):
    v = dict(I=1, V=5, X=10, L=50, C=100, D=500, M=1000)
    n = sum(-v[a] if v[a] < v.get(b, 0) else v[a] for a, b in zip(s, s[1:] + " "))
    return n if a_romano(n) == s else None


def a_romano(n):
    r = ""
    for v, t in ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"),
                 (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= v:
            r, n = r + t, n - v
    return r


UNID = {"primer": 1, "primero": 1, "segundo": 2, "tercer": 3, "tercero": 3, "cuarto": 4, "quinto": 5,
        "sexto": 6, "septimo": 7, "octavo": 8, "noveno": 9}
DECE = {"decimo": 10, "vigesimo": 20, "trigesimo": 30, "cuadragesimo": 40, "quincuagesimo": 50}


def ordinal(s):
    """'Décimo Primero' o 'Decimoprimero' -> 11; 'Único' -> 0; si no es ordinal, None."""
    s = re.sub(r"\s+", "", sin_acentos(s).lower())
    if s == "unico":
        return 0
    for d, n in DECE.items():
        if s.startswith(d):
            resto = s[len(d):]
            if not resto:
                return n
            if resto in UNID:
                return n + UNID[resto]
            return n + 8 if resto == "ctavo" else None   # decimoctavo
    return UNID.get(s)


LAT = {"bis": 1, "ter": 2, "quater": 3, "quinquies": 4, "sexies": 5}
SUF = r"(?:\s*-\s*[A-ZÑ]|\s+(?:[Bb]is|BIS|[Tt]er|TER|[Qq]u[aá]ter|[Qq]uinquies|[Ss]exies))"
RE_ART = re.compile(rf"Artículo\s+(\d+)\s*(?:o|º|°)?({SUF})?\s*(?:\.\s*-|\.|-)\s*")
SEP = r"\s*(?:\(sic[^)]*\)\s*)?(?:\.\s*-|\.\s*\)|\.|\))(?:\s+|$)"
RE_MARCAS = [
    ("ap", re.compile(rf"(?:Apartado\s+)?([A-Z])()\s*(?:\(sic[^)]*\)\s*)?(?:\.\s*-|\.|\))(?:\s+|$)")),
    ("fr", re.compile(rf"([IVXLCDM]+)({SUF})?{SEP}")),
    ("inc", re.compile(rf"([a-zñ])(){SEP}")),
    ("romi", re.compile(rf"([ivx]+)(){SEP}")),
    ("num", re.compile(rf"(\d{{1,2}})()\s*(?:[oa]\s*\.\s*-?|\.\s*-|\.|\))(?:\s+|$)")),
]
TIPO = {"ap": "apartado", "fr": "fracción", "inc": "inciso", "romi": "subinciso", "num": "numeral",
        "p": "párrafo", "art": "artículo", "tr": "transitorio"}
ABC = "abcdefghijklmnñopqrstuvwxyz"


def sufijo(s):
    s = re.sub(r"[\s-]", "", s or "")
    if not s:
        return 0, ""
    if sin_acentos(s).lower() in LAT:
        return LAT[sin_acentos(s).lower()], sin_acentos(s).capitalize()
    return ABC.index(s.lower()) + 1, "-" + s


def marcas(texto):
    """Interpretaciones posibles del marcador inicial: (clase, orden, etiqueta, largo)."""
    out = []
    for clase, rx in RE_MARCAS:
        m = rx.match(texto)
        if not m:
            continue
        v = m.group(1)
        if clase == "fr":
            n = romano(v)
            etiqueta = v
        elif clase == "romi":
            n, etiqueta = romano(v.upper()), v
        elif clase == "num":
            n, etiqueta = int(v), v
        elif clase == "inc":
            n, etiqueta = ABC.index(v) + 1, v.upper()
        else:
            n, etiqueta = ord(v) - 64, v
        if not n:
            continue
        k, suf = sufijo(m.group(2))
        out.append((clase, (n, k), etiqueta + suf, m.end()))
    return out


def lista_directa(resto):
    """El texto del artículo empieza directamente con el primer elemento de una lista."""
    return any(orden == (1, 0) and clase in ("ap", "fr", "inc") for clase, orden, _, _ in marcas(resto))


def sigue(clase, a, b):
    """¿b es el elemento que sigue inmediatamente a a?"""
    if a[0] == b[0]:
        return b[1] == a[1] + 1 or (a[1], b[1]) == (14, 16)   # N -> O en listas sin Ñ
    if b[1]:
        return False
    if clase == "inc" and ABC[a[0] - 1] == "n" and ABC[b[0] - 1] == "o":
        return True  # listas sin ñ
    return b[0] == a[0] + 1


# ---------------------------------------------------------------- lectura del PDF

RE_NOTA = re.compile(
    r"\(?(?:Art[ií]culo|Fracci[oó]n|P[aá]rrafo|Inciso|Apartado|Numeral|Base|Reforma(?= DOF)|Fe de erratas|Denominaci[oó]n|"
    r"Cap[ií]tulo|T[ií]tulo|Secci[oó]n|Subinciso|Transitorio|Adicionad|Reformad|Derogad|Reubicad|Encabezado|Nota)\S*"
    r"(?=.*\bDOF\b)(?=.*(?:reform|adicion|derog|original|errata|recorri|reestruct|elimin|public|declarad|DOF \d))", re.I)
RE_NOTA_LARGA = re.compile(r"Reforma DOF \d\d-|(?:Art[ií]culo|Fracci[oó]n|P[aá]rrafo|Inciso|Apartado|Reforma DOF|Fe de erratas)\b.{0,40}?"
                           r"(?:reformad|adicionad|derogad|recorrid|DOF).*DOF \d\d-\d\d-\d{4}", re.I)
RE_PIE = re.compile(r"^\s*(\d+) de (\d+)\s*$")


def pdftotext(ley, *opciones):
    pdf = RAIZ / "fuentes" / "originales" / f"{ley}.pdf"
    t = subprocess.run(["pdftotext", "-enc", "UTF-8", *opciones, str(pdf), "-"],
                       capture_output=True, check=True).stdout.decode("utf-8")
    paginas = t.replace("\r", "").split("\f")
    if not paginas[-1].strip():
        paginas.pop()
    return paginas


def posiciones(pagina):
    """Texto sin espacios de cada línea -> [(x inicial, x final), ...] en puntos."""
    d = collections.defaultdict(list)
    for x in pagina.split("\n"):
        if x.strip():
            d[re.sub(r"\s+", "", x)].append((len(x) - len(x.lstrip()), len(x.rstrip())))
    return d


def leer(ley):
    """Devuelve bloques de cada página: líneas (columna, texto, x final, x inicial) y notas de reforma.

    -simple conserva el orden y las líneas en blanco; -lineprinter -fixed 1 da la
    posición horizontal exacta, que sirve para saber a qué nivel pertenece un párrafo.
    """
    paginas = pdftotext(ley, "-simple")
    finas = pdftotext(ley, "-lineprinter", "-fixed", "1")
    bloques, quitado = [], collections.Counter()
    sin_pos = []
    for np, pag in enumerate(paginas, 1):
        lineas = pag.split("\n")
        ini = next(i for i, x in enumerate(lineas[:9]) if x.strip() == "Secretaría de Servicios Parlamentarios")
        fin = max(i for i, x in enumerate(lineas) if x.strip())
        m = RE_PIE.match(lineas[fin])
        if not m or int(m[1]) != np or int(m[2]) != len(paginas):
            sys.exit(f"{ley} p. {np}: pie de página inesperado: {lineas[fin]!r}")
        quitado["líneas de encabezado"] += sum(bool(x.strip()) for x in lineas[:ini + 1])
        quitado["líneas de pie"] += 1
        pos = posiciones(finas[np - 1])
        actual = None
        primero = True
        for x in lineas[ini + 1:fin] + [""]:
            if not x.strip():
                if actual:
                    bloques.append(actual)
                    primero = False
                actual = None
                continue
            col = len(x) - len(x.lstrip())
            if actual is None:
                actual = {"pag": np, "primero": primero, "lin": [], "notas": []}
            s = " ".join(x.split())
            if actual["notas"] or (RE_NOTA.match(s) and (col > 18 or RE_NOTA_LARGA.match(s))):
                actual["notas"].append(s)
            else:
                xs = pos.get(re.sub(r"\s+", "", s))
                if xs:
                    x0, x1 = xs.pop(0) if len(xs) > 1 else xs[0]
                else:
                    x0 = x1 = None
                    sin_pos.append({"pag": np, "texto": s[:80]})
                actual["lin"].append((col, s, x1, x0))
    return bloques, dict(quitado), len(paginas), sin_pos


def unir(lineas):
    t = ""
    for s in lineas:
        t += s if (not t or re.search(r"\w-$", t)) else " " + s
    return t


# ---------------------------------------------------------------- construcción del árbol

class Arbol:
    def __init__(self, ley):
        self.ley, self.nodos, self.idx = ley, [], {}
        self.rep = collections.defaultdict(list)

    def nuevo(self, id_, tipo, padre, **kw):
        if id_ in self.idx:
            k = 2
            while f"{id_}~{k}" in self.idx:
                k += 1
            self.rep["duplicados"].append({"id": id_, "nuevo": f"{id_}~{k}", "pag": kw.get("pag")})
            id_ = f"{id_}~{k}"
        n = {"id": id_, "ley": self.ley, "tipo": tipo, "padre": padre and padre["id"], **kw,
             "notas": [], "derogado": False}
        n["_hijos"], n["_np"] = [], 0
        self.nodos.append(n)
        self.idx[id_] = n
        if padre:
            padre["_hijos"].append(n)
        return n

    def parrafo(self, padre, texto, pag, marcador=""):
        padre["_np"] += 1
        return self.nuevo(f"{padre['id']}.p{padre['_np']}", "párrafo", padre, etiqueta=str(padre["_np"]),
                          texto=texto, marcador=marcador, pag=pag)


RE_TRANS = re.compile(r"(?:art[ií]culos?\s+)?transitorios?\s*:?\.?$", re.I)
RE_ITEM = re.compile(r"(?:Art[ií]culo\s+)?((?:D[eé]cimo|Vig[eé]simo|Trig[eé]simo|Cuadrag[eé]simo)?\s?[a-záéíóú]+|\d+\s*[oº°])"
                     r"(?:\s+Transitorio)?\s*(?:\.\s*-|\.|:|-)\s*", re.I)
RE_PUB = re.compile(r"Publicad[ao] en el Diario Oficial de la Federación el (\d+)[oº°.]* de (\w+)(?: de)? (\d{4})", re.I)
RE_FIRMA = re.compile(r"(?:(?:Ciudad de )?México,\s*(?:D\.?\s*F|Distrito|a\b)|Ciudad de México,|Sal[oó]n de (?:Sesiones|S)|SALA DE COMISIONES|"
                      r"En cumplimiento de lo dispuesto por|En cumplimiento a lo dispuesto|Dad[oa] en )", re.I)
RE_TITDEC = re.compile(r"(?:DECRETO|FE de erratas?|LEY|SENTENCIA|ACLARACI[OÓ]N|ACUERDO|C[OÓ]DIGO)\b")
RE_ENC = re.compile(r"(?:T[ií]tulo|Cap[ií]tulo|Secci[oó]n|Libro)\s+\S+|(?:Primera|Segunda|Tercera|Cuarta)\s+Parte\b", re.I)


RANGO = {"tit": 0, "lib": 0, "cap": 1, "sec": 2}
CENTRO = 306                 # centro de la página, para reconocer encabezados
MARGEN = 540                 # x final de un renglón justificado completo


def procesar(ley):
    bloques, quitado, npag, sin_pos = leer(ley)
    A = Arbol(ley)
    A.rep["lineas_sin_posicion"] = sin_pos
    raiz = A.nuevo(ley, "ley", None, etiqueta=ley, nombre=LEYES[ley]["nombre"], pag=1)
    traza = []               # todo el texto en orden, para demostrar que no se pierde nada

    # títulos de decretos: bloque(s) anteriores a "Publicado en el Diario Oficial..."
    sec = next(i for i, b in enumerate(bloques) if b["lin"] and "TRANSITORIOS DE DECRETOS DE REFORMA" in b["lin"][0][1])
    titulo_de, pubs = {}, []
    for i in range(sec + 1, len(bloques)):
        m = bloques[i]["lin"] and RE_PUB.match(unir(s for _, s, *_ in bloques[i]["lin"]))
        if m:
            j = i - 1
            while not RE_TITDEC.match(bloques[j]["lin"][0][1]) and i - j < 6:
                j -= 1
            if not RE_TITDEC.match(bloques[j]["lin"][0][1]):
                j = i - 1
                A.rep["avisos"].append(f"p. {bloques[i]['pag']}: título de decreto con inicio no reconocido")
            for k in range(j, i):
                titulo_de[k] = i
            pubs.append(i)
            titulo_de[i] = i

    modo, cont, pila = "preambulo", None, []
    ubic, grupo, ultimo_art = [], 0, None
    ultimo_p, prev, tras_encabezado = None, None, False
    decreto, dec_n = None, collections.Counter()
    pre = A.nuevo(f"{ley}.preambulo", "preámbulo", raiz, etiqueta="Preámbulo", pag=1)
    cont = pre

    def abrir_decreto(fecha, titulo, pag):
        nonlocal decreto, grupo
        dec_n[fecha] += 1
        suf = f"-{dec_n[fecha]}" if dec_n[fecha] > 1 else ""
        decreto = A.nuevo(f"{ley}.dec{fecha}{suf}", "decreto", raiz, etiqueta=fecha, titulo=titulo, fecha=fecha, pag=pag)
        grupo = 0

    def res(pag):
        r = A.idx.get(f"{decreto['id']}.res")
        return r or A.nuevo(f"{decreto['id']}.res", "resolutivo", decreto, etiqueta="Texto del decreto", pag=pag)

    def notas_a(b):
        """Cuelga cada nota del nivel que ella misma nombra."""
        if not b["notas"]:
            return
        txt = " ".join(b["notas"])
        traza.append("".join(b["notas"]))
        for parte in re.split(r"(?<=\d)\s+(?=(?:Art[ií]culo|Fracci[oó]n|P[aá]rrafo|Inciso|Apartado|Numeral|Base|"
                              r"Reforma DOF|Fe de erratas al|Fe de erratas a la|Cap[ií]tulo|Denominaci[oó]n)\b)", txt):
            destino = ultimo_p
            m = re.match(r"\(?(Art[ií]culo|Fracci[oó]n|Apartado|Inciso|Numeral|Base|Cap[ií]tulo|T[ií]tulo|Denominaci[oó]n|"
                         r"Secci[oó]n|Reforma DOF|Fe de erratas (?:al|a la) (\S+))", parte)
            clave = sin_acentos((m.group(2) or m.group(1)) if m else "").lower()
            clases = {"articulo": ("artículo", "transitorio"), "fraccion": ("fracción",), "base": ("fracción",),
                      "apartado": ("apartado",), "inciso": ("inciso",), "numeral": ("numeral",)}.get(clave)
            if clave == "reforma dof":
                mm = re.search(r"(?:Derogó|Eliminó) (?:del|de la) (artículo|fracción|Apartado|inciso)", parte)
                clases = {"artículo": ("artículo",), "fracción": ("fracción",), "Apartado": ("apartado",),
                          "inciso": ("inciso",)}.get(mm.group(1)) if mm else None
            if clave[:8] in ("capitulo", "titulo", "denomina", "seccion"):
                A.rep["notas_de_encabezado"].append({"pag": b["pag"], "nota": parte, "encabezado": " / ".join(ubic)})
                continue
            if clases and destino:
                d = destino
                while d and d["tipo"] not in clases:
                    d = A.idx.get(d["padre"])
                if d:
                    destino = d
                else:
                    A.rep["notas_sin_nivel"].append({"pag": b["pag"], "nota": parte, "asignada_a": destino["id"]})
            if destino:
                destino["notas"].append(parte)
            else:
                A.rep["notas_sueltas"].append({"pag": b["pag"], "nota": parte})

    for i, b in enumerate(bloques):
        if not b["lin"]:
            notas_a(b)
            prev = b
            continue
        cols = [c for c, *_ in b["lin"]]
        xs = [x for *_, x in b["lin"]]
        x0 = xs[0]
        xcuerpo = min((x for x in xs[1:] if x is not None), default=None)
        texto = unir(s for _, s, *_ in b["lin"])
        traza.append("".join(s for _, s, *_ in b["lin"]))
        pag, c0 = b["pag"], cols[0]
        cuerpo = min(cols[1:]) if len(cols) > 1 else None

        # --- encabezado y títulos de decretos
        if i == sec or (i > sec and texto.startswith("A partir del 3 de septiembre de 1993")):
            modo, cont, pila = "entre", None, []
            continue
        if i in titulo_de:
            if i in pubs:
                ini = min(k for k, v in titulo_de.items() if v == i)
                tit = unir(s for k in range(ini, i) for _, s, *_ in bloques[k]["lin"])
                m = RE_PUB.match(texto)
                abrir_decreto(f"{m[3]}-{MESES[m[2].lower()]:02d}-{int(m[1]):02d}", tit, pag)
                modo, cont, pila = "res", None, []
                ultimo_p = None
            notas_a(b)
            prev = b
            continue

        # --- "Transitorios"
        if RE_TRANS.match(texto) and c0 > 12:
            if decreto is None:
                abrir_decreto(LEYES[ley]["original"], f"Texto original: {LEYES[ley]['nombre']}", pag)
            grupo += 1
            modo, cont, pila = "trans", None, []
            ultimo_p = None
            notas_a(b)
            prev = b
            continue

        # --- ¿es continuación de un párrafo cortado por el salto de página?
        if b["primero"] and prev and ultimo_p and "texto" in ultimo_p and not prev["notas"] and prev["lin"]:
            fin_prev = ultimo_p["texto"]
            abierto = not re.search(r"[.;:…”\"]\)?$", fin_prev)
            conector = bool(re.search(r"[,;]\s+(?:y|o|e|u|y/o)$", fin_prev))
            marcado = bool(RE_ART.match(texto)) or bool(marcas(texto)) or (modo == "trans" and bool(RE_ITEM.match(texto)) and
                                                                           ordinal(RE_ITEM.match(texto)[1]) is not None)
            nuevo_sangrado = None not in (x0, xcuerpo) and x0 - xcuerpo >= 8
            lleno = (prev["lin"][-1][2] or MARGEN) >= MARGEN - 12
            if abierto and conector and marcado:
                pass
            elif abierto and not (marcado and not lleno):
                ultimo_p["texto"] = unir([fin_prev, texto])
                if marcado:
                    A.rep["saltos_dudosos"].append({"pag": pag, "decision": "unido", "antes": fin_prev[-60:], "despues": texto[:60]})
                notas_a(b)
                prev = b
                continue
            elif not marcado and not nuevo_sangrado:
                junta = lleno
                A.rep["saltos_dudosos"].append({"pag": pag, "decision": "unido" if junta else "separado", "x_final": prev["lin"][-1][2],
                                                "antes": fin_prev[-60:], "despues": texto[:60]})
                if junta:
                    ultimo_p["texto"] = unir([fin_prev, texto])
                    notas_a(b)
                    prev = b
                    continue
        prev = b

        # --- artículo
        m = RE_ART.match(texto) if modo in ("preambulo", "cuerpo") else None
        if m:
            k, suf = sufijo(m[2])
            clave = (int(m[1]), k)
            if ultimo_art and not (clave == (ultimo_art[0] + 1, 0) or clave == (ultimo_art[0], ultimo_art[1] + 1)):
                A.rep["huecos_articulos"].append({"despues_de": ultimo_art, "aparece": clave, "pag": pag})
            if ultimo_art is None and clave != (1, 0):
                A.rep["huecos_articulos"].append({"despues_de": None, "aparece": clave, "pag": pag})
            ultimo_art = clave
            modo, tras_encabezado = "cuerpo", False
            cont = A.nuevo(f"{ley}.art{m[1]}{suf}", "artículo", raiz, etiqueta=f"{m[1]}{suf and ' ' + suf}".strip(),
                           ubicacion=list(ubic), pag=pag)
            pila = [(cont, None, None)]
            resto = texto[m.end():]
            cont["marcador"] = "" if resto and not lista_directa(resto) else m[0]
            if not lista_directa(resto):
                ultimo_p = A.parrafo(cont, resto, pag, m[0]) if resto else cont
                notas_a(b)
                continue
            texto, xcuerpo = resto, None          # "Artículo 102. A. ...": el apartado empieza en la misma línea

        # --- transitorio
        if modo == "trans":
            m = RE_ITEM.match(texto)
            n = None
            if m:
                n = int(re.match(r"\d+", m[1])[0]) if m[1][0].isdigit() else ordinal(m[1])
            if n is not None and re.fullmatch(r"[.…\s]*", texto[m.end():]):
                modo = "res"     # "ARTÍCULO SEGUNDO. ………": texto omitido de otra ley
            elif n is not None:
                g = f".g{grupo}" if grupo > 1 else ""
                cont = A.nuevo(f"{decreto['id']}{g}.tr{n or 'U'}", "transitorio", decreto, etiqueta=" ".join(m[1].split()),
                               orden=n, grupo=grupo, pag=pag)
                pila = [(cont, None, None)]
                if not lista_directa(texto[m.end():]):
                    ultimo_p = A.parrafo(cont, texto[m.end():], pag, m[0])
                    notas_a(b)
                    continue
                cont["marcador"], texto, xcuerpo = m[0], texto[m.end():], None
            elif RE_FIRMA.match(texto) and cont is not None:
                modo = "firma"
        if modo == "res":
            ultimo_p = A.parrafo(res(pag), texto, pag)
            notas_a(b)
            continue
        if modo == "firma":
            f = A.idx.get(f"{decreto['id']}.firma") or A.nuevo(f"{decreto['id']}.firma", "formalidades", decreto,
                                                               etiqueta="Fecha y firmas", pag=pag)
            ultimo_p = A.parrafo(f, texto, pag)
            notas_a(b)
            continue
        centrado = all(abs((q[2] + q[3]) / 2 - CENTRO) < 8 and q[3] > 90 for q in b["lin"])
        largo = modo == "cuerpo" and re.match(r"T[ií]tulo\s+\w+\s+Del?\s+(?:l[ao]s?\s+)?[A-Z]", texto)   # título que ocupa todo el renglón
        if modo in ("preambulo", "cuerpo") and (centrado or largo) and (RE_ENC.match(texto) or (tras_encabezado and not marcas(texto))):
            # encabezado centrado: título, capítulo, sección
            if RE_ENC.match(texto):
                rango = RANGO.get(sin_acentos(texto[:3]).lower(), 3)
                ubic = [u for u in ubic if RANGO.get(sin_acentos(u[:3]).lower(), 3) < rango]
                ubic.append(texto)
            elif ubic:
                ubic[-1] += ". " + texto
            A.rep["encabezados"].append({"pag": pag, "texto": texto})
            ultimo_p, tras_encabezado = None, True
            notas_a(b)
            continue
        tras_encabezado = False
        if modo == "preambulo":
            ultimo_p = A.parrafo(pre, texto, pag)
            notas_a(b)
            continue
        if cont is None:         # texto suelto bajo "Transitorios", antes del primer ordinal
            cont = A.nuevo(f"{decreto['id']}{f'.g{grupo}' if grupo > 1 else ''}.tr0", "transitorio", decreto,
                           etiqueta="sin número", orden=None, grupo=grupo, pag=pag)
            pila = [(cont, None, None)]
            A.rep["avisos"].append(f"p. {pag}: transitorio sin ordinal: {texto[:70]}")
        if modo == "cuerpo" and RE_FIRMA.match(texto):
            A.rep["avisos"].append(f"p. {pag}: posible formalidad dentro de artículo: {texto[:70]}")

        # --- apartado, fracción, inciso, numeral
        cand = marcas(texto)
        eleccion = None
        sic = "(sic" in texto[:cand[0][3]] if cand else False
        abiertos = {id(p[0]): p for p in pila}
        rama = [pila[0]]
        while True:                                               # última rama, abierta o recién cerrada
            hs = [x for x in rama[-1][0]["_hijos"] if x.get("clase")]
            if not hs:
                break
            rama.append(abiertos.get(id(hs[-1]), (hs[-1], None, None)))
        if sic:
            # la propia fuente advierte que el número está mal: el identificador usa el que
            # corresponde al orden de la lista y el marcador conserva lo que dice el texto
            for prof in range(len(rama) - 1, -1, -1):
                for clase, orden, etq, fin in cand:
                    hs = [x for x in rama[prof][0]["_hijos"] if x.get("clase") == clase]
                    if hs and clase in ("ap", "fr") and not eleccion:
                        n = hs[-1]["orden"][0] + 1
                        etq = a_romano(n) if clase == "fr" else chr(64 + n)
                        eleccion = (prof, clase, (n, 0), etq, fin, None)
                        A.rep["marcas_con_sic"].append({"en": rama[prof][0]["id"], "literal": texto[:fin].strip(),
                                                        "id_usa": etq, "pag": pag})
        for clase, orden, etq, fin in (() if eleccion else cand):  # 1) sigue a un hermano, del más profundo al menos
            for prof in range(len(rama) - 1, -1, -1):
                nodo = rama[prof][0]
                hs = [x for x in nodo["_hijos"] if x.get("clase") == clase]
                if hs and sigue(clase, hs[-1]["orden"], orden):
                    if eleccion is None or prof > eleccion[0]:
                        eleccion = (prof, clase, orden, etq, fin, None)
                    break
        if not eleccion:                                          # 2) abre lista nueva
            for clase, orden, etq, fin in cand:
                if orden == (1, 0):
                    eleccion = (len(pila) - 1, clase, orden, etq, fin, "nueva")
                    break
        if not eleccion:                                          # 3) salta números dentro de una lista
            for clase, orden, etq, fin in cand:
                for prof in range(len(rama) - 1, -1, -1):
                    hs = [x for x in rama[prof][0]["_hijos"] if x.get("clase") == clase]
                    if hs and orden > hs[-1]["orden"]:
                        A.rep["huecos_listas"].append({"en": rama[prof][0]["id"], "despues_de": hs[-1]["etiqueta"],
                                                       "aparece": etq, "clase": TIPO[clase], "pag": pag, "texto": texto[:80]})
                        eleccion = (prof, clase, orden, etq, fin, None)
                        break
                if eleccion:
                    break
        if cand and not eleccion:
            A.rep["marcas_no_usadas"].append({"pag": pag, "en": pila[-1][0]["id"], "texto": texto[:90]})
        if eleccion:
            prof, clase, orden, etq, fin, nueva = eleccion
            pila = (pila if nueva else rama)[:prof + 1]
            padre = pila[-1][0]
            base = padre["id"]
            if nueva:
                if any(x.get("clase") == clase for x in padre["_hijos"]):
                    padre["_lista"] = f".p{padre['_np']}"
                    A.rep["segundas_listas"].append({"en": padre["id"], "clase": TIPO[clase], "cuelga_de": f"{padre['id']}.p{padre['_np']}", "pag": pag})
            elif padre.get("_lista") and not any(x.get("clase") == clase and x["id"].startswith(base + padre["_lista"]) for x in padre["_hijos"]):
                padre["_lista"] = ""
            base += padre.get("_lista", "") if any(x.get("clase") == clase for x in padre["_hijos"]) else ""
            nodo = A.nuevo(f"{base}.{clase}{etq}", TIPO[clase], padre, clase=clase, orden=orden, etiqueta=etq, pag=pag)
            pila.append((nodo, x0, xcuerpo))
            resto = texto[fin:]
            if marcas(resto) and marcas(resto)[0][1] == (1, 0):
                A.rep["avisos"].append(f"p. {pag}: marcador doble en {nodo['id']}: {texto[:60]}")
            if resto:
                ultimo_p = A.parrafo(nodo, resto, pag, texto[:fin])
            else:
                nodo["marcador"] = texto[:fin]
                ultimo_p = nodo
            notas_a(b)
            continue

        # --- párrafo simple: la sangría dice a qué nivel pertenece
        # (el renglón colgante de un elemento marca dónde empiezan sus párrafos,
        # y su marcador está donde empiezan los párrafos del elemento que lo contiene)
        sangrado = None not in (x0, xcuerpo) and x0 - xcuerpo >= 8
        nivel = 0
        if not sangrado and len(pila) > 1 and x0 is not None:
            puntos = []
            for k in range(1, len(pila)):
                _, xm, xc = pila[k]
                if xc is not None:
                    puntos.append((abs(x0 - xc), -k))
                elif xm is not None:       # elemento de un renglón: la sangría habitual es de 22 a 28 puntos
                    puntos.append((max(0, abs(x0 - xm - 25) - 4), -k))
                if xm is not None and (k > 1 or xcuerpo is not None):
                    puntos.append((abs(x0 - xm), -(k - 1)))
            if xcuerpo is None:                                    # un solo renglón: puede ser del artículo
                puntos.append((abs(x0 - 85), 0))
            if puntos:
                d, k = min(puntos)
                nivel = -k
                otros = [q for q, kk in puntos if kk != k]
                if d > 6 or (otros and min(otros) - d < 6):
                    A.rep["nivel_dudoso"].append({"pag": pag, "asignado_a": pila[nivel][0]["id"], "texto": texto[:70], "x": x0,
                                                  "pila": [(q["id"], m, c) for q, m, c in pila]})
            else:
                nivel = len(pila) - 1
                A.rep["nivel_dudoso"].append({"pag": pag, "asignado_a": pila[nivel][0]["id"], "texto": texto[:70], "x": x0, "pila": []})
        del pila[nivel + 1:]
        ultimo_p = A.parrafo(pila[-1][0], texto, pag)
        notas_a(b)

    # ------------------------------------------------------------ anotaciones del editor
    for n in list(A.nodos):
        if n["tipo"] != "párrafo":
            continue
        padre = A.idx[n["padre"]]
        if re.match(r"Nota: .*\bDOF \d\d-", n["texto"]):       # nota de la Cámara, no es texto de la ley
            padre["notas"].append(n["texto"])
            A.rep["notas_del_editor"].append({"en": padre["id"], "texto": n["texto"]})
            A.nodos.remove(n)
            padre["_hijos"].remove(n)
            continue
        m = re.search(r"\(?[^.()\]]*declarad[oa] inv[aá]lid[oa][^()]*\)?$|\][^\]]*inv[aá]lid[^\]]*$", n["texto"], re.I)
        if m and "SCJN" in n["texto"]:
            padre["invalidado"] = n["invalidado"] = True
            A.rep["invalidados_por_SCJN"].append({"id": padre["id"], "anotacion": n["texto"][-300:]})

    # ------------------------------------------------------------ vigencia
    RE_DER = re.compile(r"(?:P[aá]rrafo \w+\.\s*)?\(?(?:Se\s+derogan?|Derogad[oa]s?)\.?\)?[.;,]?(?:\s*[yo])?$", re.I)
    for n in reversed(A.nodos):
        n["_der_nota"] = n["tipo"] != "decreto" and bool(n["notas"]) and bool(re.search(r"[Dd]erogad[oa] DOF[\d\s,\-]*$", n["notas"][-1]))
        if n["tipo"] == "párrafo":
            n["derogado"] = bool(RE_DER.match(n["texto"]))
        elif n["_hijos"]:
            n["derogado"] = all(h["derogado"] for h in n["_hijos"])
        if n["_der_nota"] and not n["derogado"]:
            A.rep["derogado_solo_en_nota"].append({"id": n["id"], "nota": n["notas"][-1],
                                                   "texto": (n.get("texto") or " / ".join(h.get("texto", h["id"]) for h in n["_hijos"]))[:100]})
        if n["derogado"] and not n["_der_nota"] and n["tipo"] != "párrafo" and n["tipo"] != "ley":
            A.rep["derogado_solo_en_texto"].append({"id": n["id"], "notas": n["notas"]})
    # texto derogado en bloque: los hijos heredan
    for n in A.nodos:
        p = A.idx.get(n["padre"])
        if p and p["derogado"]:
            n["derogado"] = True
        if n["tipo"] == "párrafo" and re.search(r"deroga(?:n|da|do|das|dos)?\W*$", n["texto"][-14:], re.I) and not n["derogado"]:
            A.rep["avisos"].append(f"{n['id']}: menciona derogación al final: {n['texto'][-70:]}")

    # ------------------------------------------------------------ conservación del texto
    quitar = lambda s: re.sub(r"\s+", "", s)
    leido = quitar("".join(traza))
    cuerpo_crudo = []
    for pg in pdftotext(ley, "-simple2"):
        ls = [x for x in pg.split("\n") if x.strip()]
        if ls:
            k = next(j for j, x in enumerate(ls) if x.strip() == "Secretaría de Servicios Parlamentarios")
            cuerpo_crudo += ls[k + 1:-1]
    independiente = quitar("".join(cuerpo_crudo))
    en_nodos = collections.Counter(quitar("".join(n.get("marcador", "") + n.get("texto", "") for n in A.nodos)))
    todo = collections.Counter(leido)
    notas = collections.Counter(quitar("".join(x for b in bloques for x in b["notas"]) + "".join(x["texto"] for x in A.rep["notas_del_editor"])))
    enc = collections.Counter(quitar("".join(e["texto"] for e in A.rep["encabezados"])))
    dec = collections.Counter()
    for i in list(titulo_de) + [sec] + [k for k, b in enumerate(bloques) if b["lin"] and (
            (k > sec and b["lin"][0][1].startswith("A partir del 3 de septiembre de 1993")) or
            (RE_TRANS.match(unir(s for _, s, *_ in b["lin"])) and b["lin"][0][0] > 12 and k not in titulo_de))]:
        dec.update(quitar("".join(s for _, s, *_ in bloques[i]["lin"])))
    falta = todo - (en_nodos + notas + enc + dec)
    sobra = (en_nodos + notas + enc + dec) - todo
    A.rep["conservacion"] = {
        "caracteres_leidos": len(leido), "caracteres_segunda_lectura": len(independiente),
        "misma_cuenta_de_caracteres_en_ambas_lecturas": collections.Counter(leido) == collections.Counter(independiente),
        "diferencia_entre_lecturas": {**{f"-{k}": v for k, v in (collections.Counter(independiente) - todo).items()},
                                      **{f"+{k}": v for k, v in (todo - collections.Counter(independiente)).items()}},
        "en_nodos": sum(en_nodos.values()), "en_notas": sum(notas.values()),
        "en_encabezados_y_titulos": sum(enc.values()) + sum(dec.values()),
        "perdidos": dict(falta), "sobrantes": dict(sobra)}
    A.rep["quitado"] = quitado
    A.rep["paginas"] = npag
    A.rep["cuenta"] = dict(collections.Counter(n["tipo"] for n in A.nodos))
    A.rep["derogados"] = [n["id"] for n in A.nodos if n["derogado"] and n["tipo"] != "párrafo"]
    return A


def divisiones(nodos):
    """Agrega títulos, capítulos, secciones y partes como nodos, y en cada artículo la división que lo contiene."""
    rom = {"I": 1, "V": 5, "X": 10}
    sig = {"tit": ("tit", "título"), "cap": ("cap", "capítulo"), "sec": ("sec", "sección")}
    out, vistos = [], set()
    for n in nodos:
        if n["tipo"] == "artículo":
            padre = n["ley"]
            for u in n["ubicacion"]:
                m = re.match(r"(\S+)\s+([^\s.]+)\.?\s*(.*)", u)
                if m[2].lower() == "parte":
                    pre, tipo, num, nombre = "parte", "parte", ordinal(re.sub("a$", "o", m[1])), m[3]
                else:
                    pre, tipo = sig[sin_acentos(m[1][:3]).lower()]
                    num, nombre = ordinal(re.sub("a$", "o", m[2])), m[3]
                    if num is None and re.fullmatch("[IVX]+", m[2]):
                        v = [rom[c] for c in m[2]]
                        num = sum(-a if a < b else a for a, b in zip(v, v[1:] + [0]))
                if not num:
                    raise SystemExit(f"no entiendo el número del encabezado: {u}")
                i = f"{padre}.{pre}{num}"
                if i not in vistos:
                    vistos.add(i)
                    out.append({"id": i, "ley": n["ley"], "tipo": tipo, "padre": padre, "etiqueta": str(num), "titulo": nombre,
                                "pag": n["pag"], "notas": [], "derogado": False})
                padre = i
            n["division"] = padre if padre != n["ley"] else None
        out.append(n)
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    man = json.loads((RAIZ / "fuentes" / "manifiesto.json").read_text("utf-8"))
    nodos, rep = [], {}
    for ley in LEYES:
        A = procesar(ley)
        ids = [n["id"] for n in A.nodos]
        assert len(ids) == len(set(ids)), "identificadores repetidos"
        for n in A.nodos:
            nodos.append({k: v for k, v in n.items() if not k.startswith("_") and k not in ("clase",)})
        rep[ley] = {k: v for k, v in A.rep.items()}
    nodos = divisiones(nodos)
    (RAIZ / "datos").mkdir(exist_ok=True)
    fuentes = {k: {"sha256": v["sha256"], "ultima_reforma": v["ultima_reforma"]} for k, v in man["fuentes"].items()}
    (RAIZ / "datos" / "nodos.json").write_text(
        json.dumps({"corte": man["corte"], "fuentes": fuentes, "nodos": nodos}, ensure_ascii=False, indent=1) + "\n", "utf-8")
    (RAIZ / "datos" / "reporte_nodos.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1) + "\n", "utf-8")
    por_id = {n["id"]: n for n in nodos}
    with open(RAIZ / "datos" / "nodos_legible.txt", "w", encoding="utf-8") as f:
        for n in nodos:
            prof, q = 0, n
            while q["padre"]:
                prof, q = prof + 1, por_id[q["padre"]]
            estado = " [DEROGADO]" if n["derogado"] else " [INVALIDADO]" if n.get("invalidado") else ""
            f.write(f"{'  ' * prof}{n['id']}{estado}  {(n.get('marcador', '') + n.get('texto', n.get('titulo', '')))[:110]}  (p. {n['pag']})\n")
    for ley, r in rep.items():
        print(f"== {ley}: {r['cuenta']}")
        for k, v in r.items():
            if isinstance(v, list):
                print(f"   {k}: {len(v)}")
        c = r["conservacion"]
        print("   conservación:", {k: v for k, v in c.items()})


if __name__ == "__main__":
    main()
