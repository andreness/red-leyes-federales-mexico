"""Busca en el Diario Oficial los decretos que tocan leyes federales, antes de que la Cámara actualice su texto."""
import html
import json
import re
import time
import unicodedata
import urllib.request

SERVICIO = "https://sidof.segob.gob.mx/dof/sidof/notas/"
RE_ACTO = re.compile(r"^\W*(?:decreto|ley|codigo|presupuesto de egresos|fe de erratas|aclaracion)\b")
RE_MONTOS = re.compile(r"^\W*acuerdo\b.*\bactualiza\w*\b.*\b(?:montos?|cantidades|multas?|cuantias?)\b")  # montos que se actualizan sin decreto
RE_MODIFICA = re.compile(r"\b(?:reforma|adiciona|deroga|expide|abroga|erratas|aclaracion|modifica|actualiza|presupuesto)")
RE_OTRO = re.compile(r"\b(?:del|al|el) (?:decreto|diverso)\b|declaratoria de vigencia")  # el decreto cambia otro decreto, no una ley
RE_REGLAMENTO = re.compile(r"\breglamentos?(?: (?:interior|interno|general))? (?:de|a) (?:la|el|los|las)\s*#|\breglamentos? del #")
RE_REGLAMENTARIA = re.compile(r"\breglamentari[ao]s? del? [^;#]{0,160}?(?=constitucion politica de los estados unidos mexicanos)constitucion politica de los estados unidos mexicanos")
RE_NUEVA = re.compile(r"[Ss]e\s+expiden?\s+(?:la|el)\s+((?:Ley|C[oó]digo)\b.+?)(?=,?\s+y\s+se\s+|;|\.?\s*$|,\s+(?:en materia|para quedar|y la Ley|y el))")
# en el texto del decreto solo cuenta la ley a la que se dirige la orden: «Se reforman los artículos… de la Ley…»
RE_ORDEN = re.compile(r"\bse\s+(?:reforma|adiciona|deroga|expide|abroga)n?\b")
APODOS = {"LAmp": ["ley de amparo"], "CPEUM": ["constitucion politica de los estados unidos mexicanos"]}


def llano(s):
    s = "".join(c for c in unicodedata.normalize("NFD", html.unescape(s)) if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9.;:]+", " ", s).strip()


def baja(url, intentos=4):
    for i in range(intentos):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as r:
                return json.loads(r.read())
        except (OSError, ValueError):
            if i == intentos - 1:
                raise
            time.sleep(3 * (i + 1))


def nombres(leyes):
    """[(nombre llano, clave)] de la más larga a la más corta, para que «Ley General de Salud» no tape a otra más específica."""
    out = []
    for x in leyes:
        n = llano(re.sub(r"\(.*?\)", " ", x["nombre"]))
        out += [(a, x["id"]) for a in {n, *APODOS.get(x["id"], [])}]
    return sorted(out, key=lambda t: -len(t[0]))


def menciona(texto, noms):
    """Claves de las leyes nombradas. «Reglamento de la Ley X» no cuenta: cambia el reglamento, no la ley."""
    t = re.sub(r"\s+", " ", f" {re.sub(r'[.;:]', ' ', texto)} ")
    hay = []
    for n, k in noms:
        if k == "CPEUM":                                              # «Ley de Amparo, Reglamentaria de los artículos 103 y 107 de la Constitución…»
            t = RE_REGLAMENTARIA.sub(" ", t)
        if f" {n} " in t:
            sin = t.replace(f" {n} ", " # ")
            if "#" in RE_REGLAMENTO.sub(" ", sin) and k not in hay:
                hay.append(k)
            t = sin.replace("#", " ")
    return hay


def leyes_del_decreto(titulo, contenido, noms):
    """Leyes del título; si no nombra ninguna («diversas disposiciones en materia de…»), las que el texto ordena reformar."""
    if en := menciona(llano(titulo), noms):
        return en
    t = llano(re.sub(r"<(style|script).*?</\1>|<[^>]+>", " ", contenido or "", flags=re.S))
    for m in RE_ORDEN.finditer(t):
        trozo = re.split(r"para quedar|: ", t[m.start():m.start() + 1500])[0]
        en += [k for k in menciona(trozo, noms) if k not in en]
    return en


def del_dia(dia, leyes, pide=baja):
    """[{fecha, codigo, titulo, url, leyes, abroga, nuevas}] de ese día: decretos que tocan leyes del catálogo o crean otras."""
    d, noms, out = pide(f"{SERVICIO}{dia:%d-%m-%Y}"), nombres(leyes), []
    if d.get("messageCode") != 200:
        raise OSError(f"el DOF contestó {d.get('messageCode')} para {dia}")
    for n in (x for e in ("NotasMatutinas", "NotasVespertinas", "NotasExtraordinarias") for x in d.get(e) or []):
        t = re.sub(r"\s+", " ", n.get("titulo") or "").strip()
        ll = llano(t)
        if RE_MONTOS.search(ll):
            en = menciona(ll, noms)
        elif RE_ACTO.search(ll) and RE_MODIFICA.search(ll) and ("erratas" in ll or not RE_OTRO.search(re.split(r" (?:ley|codigo) ", ll)[0])):
            en = menciona(ll, noms)
            if not en and not RE_NUEVA.search(t) and re.search(r"se (?:reforma|adiciona|deroga|abroga)", ll):
                en = leyes_del_decreto(t, (pide(f"{SERVICIO}nota/{n['codNota']}").get("Nota") or {}).get("cadenaContenido"), noms)
        else:
            continue
        nuevas = [x.strip(" .,") for x in RE_NUEVA.findall(t) if not menciona(llano(x), noms)]
        if en or nuevas:
            out.append({"fecha": str(dia), "codigo": n["codNota"], "titulo": t, "url": f"https://sidof.segob.gob.mx/notas/{n['codNota']}", "leyes": en,
                        "abroga": [k for x, k in noms if k in en and re.search(rf"abrogan? (?:la|el) {re.escape(x)}\b", ll)], "nuevas": nuevas})
    return out
