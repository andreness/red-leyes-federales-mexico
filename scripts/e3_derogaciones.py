"""Etapa 3: ¿la cita habla de algo derogado?

Busca en la oración de cada cita las raíces de parametros/derogacion.json y dice
sobre qué recae la palabra:
  expresa   "se deroga el artículo X", "la fracción X, que se deroga"
  general   "las adiciones, reformas y derogaciones que se hacen a los artículos..."
            (no dice cuál se derogó: se consulta qué dispuso ese mismo decreto)
  otra_cosa la palabra está en la oración, pero no recae en la cita
Aparte, para cada destino derogado o inexistente, reúne lo que la fuente dice de
su historia, contenga o no la palabra. No cambia citas ni destinos.
"""
import collections
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FECHA = r"\d\d-\d\d-\d{4}"


def iso(f):
    return "-".join(reversed(f.split("-")))


def oracion(t, a, b):
    """Límites de la oración que contiene [a, b)."""
    cortes = [m.start() + 1 for m in re.finditer(r"(?<!\d[oa])\.\s+(?=[A-ZÁÉÍÓÚ])", t)]
    return max([c for c in cortes if c <= a], default=0), min([c for c in cortes if c >= b], default=len(t))


def uso(t, a, b, raices):
    """expresa, general, otra_cosa o None."""
    R = "(?:" + "|".join(map(re.escape, raices)) + ")"
    i, j = oracion(t, a, b)
    if not re.search(rf"\b{R}", t[i:j], re.I):
        return None
    antes, despues = t[i:a], t[b:j]
    if re.search(rf"\bse\s+{R}an?\s+(?:el|la|los|las)?\s*$", antes, re.I) or re.match(rf"\s*,?\s*que\s+(?:se\s+{R}an?|quedan?\s+{R}ad[oa]s?)\b", despues, re.I):
        return "expresa"
    if re.search(rf"\b{R}aci(?:ón|ones)\s+que\s+[^.;]*?\b(?:hacen?|realizan?|refieren?)\s+(?:a\s+)?(?:el|la|los|las|al)?\s*$", antes, re.I) and re.search(r"\ba\s+(?:los|las|la|el)?\s*$|\bal\s*$", antes):
        return "general"
    return "otra_cosa"


def partes_del_decreto(texto):
    """Texto dispositivo separado por verbo: {"reforma": "...", "adiciona": "...", "deroga": "..."}"""
    out, verbos, ini = collections.defaultdict(str), [], 0
    for m in re.finditer(r"\b(reforma|adiciona|deroga)n?\b", texto, re.I):
        tramo = texto[ini:m.start()]
        for v in verbos:
            out[v] += tramo + " "
        verbos = (verbos if verbos and re.fullmatch(r"\s*(?:,|y|e)?\s*(?:se\s+)?", tramo, re.I) else []) + [m[1].lower()]
        ini = m.end()
    for v in verbos:
        out[v] += texto[ini:] + " "
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    raices = json.loads((RAIZ / "parametros/derogacion.json").read_text("utf-8"))["raices"]
    nodos = json.loads((RAIZ / "datos/nodos.json").read_text("utf-8"))["nodos"]
    citas = json.loads((RAIZ / "datos/citas.json").read_text("utf-8"))["citas"]
    N = {n["id"]: n for n in nodos}

    def cadena(i):
        while i and i in N:
            yield N[i]
            i = N[i]["padre"]

    def decreto(i):
        return next((n for n in cadena(i) if n["tipo"] == "decreto"), None)

    dispositivo = collections.defaultdict(str)
    for n in nodos:
        m = re.match(r"(.+)\.res(?:\.|$)", n["id"])
        if m:
            dispositivo[m[1]] += n.get("texto", "") + " "

    def accion(dec, ruta):
        """Qué hizo ese decreto con el artículo citado, según su propio texto."""
        num = re.match(r"artículo (\d+)( Bis(?: \d)?)?", ruta)
        if not num or not dispositivo.get(dec["id"], "").strip():
            return None
        rx = rf"(?<![\d-]){num[1]}(?:o\.?)?{num[2] or ''}(?!\d|\s+de\s+[a-z]+\s+de|\s+Bis)"
        return {v: s.strip()[:600] if v == "deroga" else True for v, s in partes_del_decreto(dispositivo[dec["id"]]).items() if re.search(rx, s)}

    def historia(c, d):
        """Para un destino derogado o que no existe: qué consta en la fuente."""
        dec = decreto(c["origen"])
        for i in d["candidatos"]:
            n = next((n for n in cadena(i) if n["derogado"]), None)
            if n:
                f = re.findall(rf"[Dd]erogad[oa][^.]*?({FECHA})", " ".join(n["notas"] or []))
                f = iso(f[-1]) if f else None
                cuando = None if not (dec and f) else "lo derogó este mismo decreto" if f == dec["fecha"] else \
                    "se derogó después de escrita la cita" if f > dec["fecha"] else "ya estaba derogado al escribirse la cita"
                return {"estado": "derogado", "nodo": n["id"], "derogado_el": f, "relacion": cuando, "notas": n["notas"]}
        if d["situacion"] != "sin_destino":
            return None
        previas = list(cadena(d["existe_hasta"]))
        f = {(iso(x), n["id"]) for n in previas for t in n["notas"] or [] for x in re.findall(FECHA, t)}
        # párrafos vecinos: su adición recorre la numeración
        if d["existe_hasta"] and N[d["existe_hasta"]]["tipo"] == "párrafo":
            art = N[d["existe_hasta"]]["padre"]
            f |= {(iso(x), n["id"]) for n in nodos if n["padre"] == art and n["tipo"] == "párrafo" for t in n["notas"] or [] for x in re.findall(FECHA, t)}
        post = sorted(x for x in f if dec and x[0] > dec["fecha"])
        return {"estado": "no existe", "existe_hasta": d["existe_hasta"], "reformas_posteriores": [{"fecha": a, "nodo": b} for a, b in post],
                "relacion": "el texto cambió después de escrita la cita" if post else "la fuente no trae nota que lo explique"}

    out = []
    for c in citas:
        if c["clase"] != "disposición":
            continue
        u = uso(N[c["origen"]]["texto"], c["ini"], c["fin"], raices)
        ds = []
        for d in c["destinos"]:
            h, dec = historia(c, d), decreto(c["origen"])
            a = accion(dec, d["ruta"]) if u == "general" and dec else None
            if u or h:
                ds.append({"remision": d["remision"], "ruta": d["ruta"], "candidatos": d["candidatos"], "historia": h, "este_decreto": a})
        if u or any(d["historia"] for d in ds):
            out.append({"cita": c["id"], "origen": c["origen"], "fragmento": c["fragmento"], "palabra": u,
                        "anuncia_lista": any(x.startswith("la lista que abre") for x in c["limites"]), "destinos": ds})
    (RAIZ / "datos/derogaciones.json").write_text(json.dumps({"raices": raices, "citas": out}, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print("citas con la palabra en su oración:", dict(collections.Counter(c["palabra"] for c in out if c["palabra"])))
    con = [(c, d) for c in out for d in c["destinos"] if d["historia"]]
    print(f"destinos derogados o inexistentes: {len(con)}; con la palabra en la oración: {sum(bool(c['palabra']) for c, _ in con)}")
    for c in out:
        for d in c["destinos"]:
            h = d["historia"] or {}
            print(" ", c["cita"], c["origen"], "|", c["palabra"], "|", d["ruta"], "|", h.get("estado"), h.get("derogado_el") or "", h.get("relacion") or "",
                  [x["fecha"] + " " + x["nodo"] for x in h.get("reformas_posteriores", [])][-3:], "|", {k: v if v is True else v[:160] for k, v in (d["este_decreto"] or {}).items()} or "", "| lista" if c["anuncia_lista"] else "")


if __name__ == "__main__":
    main()
