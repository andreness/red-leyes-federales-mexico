"""Red de leyes, paso 5: une cada cita con su destino y separa lo comprobado de lo que falta confirmar.

  python -I scripts/r5_red.py

Un problema queda «comprobado en el texto» solo si se cumplen las tres:
  1. el texto dice de qué ley es el artículo (no hubo que deducirlo);
  2. el destino está derogado, no aparece en la ley vigente o la ley está abrogada o invalidada;
  3. una segunda lectura del PDF, hecha de otra forma, da el mismo resultado.
Si falla la 1 o la 3, queda «por confirmar». Esto comprueba el texto; qué consecuencia jurídica tiene lo dice un abogado.
Salidas: datos/red/nodos.json, datos/red/remisiones.json, datos/red/reporte_red.json
"""
import collections
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from r3_articulos import RE_CAB, RE_CAB1, corta_cuerpo, etiqueta, lineas  # noqa: E402
from r4_citas import IGUALES  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
RED = RAIZ / "datos/red"
# descripciones más sencillas para la persona
COMO = {"propia": "El texto dice «esta Ley» u otra fórmula igual.", "actual": "El texto nombra la ley.", "abreviada": "El texto dice «la Constitución».", "vecino": "El texto dice «artículo anterior» o «siguiente».",
        "«constitucional»": "El texto dice «constitucional».", "anterior": "El texto usa un nombre que la ley ya no tiene.", "nombre corto": "El texto usa el nombre corto que esa misma ley define.", "variante": "El nombre escrito no es idéntico al oficial.",
        "sin nombre de ley": "El texto no nombra otra ley; se entiende que es la propia.", "sin nombre de ley, después de nombrar otra": "El texto no dice de qué ley es, y antes nombra otra.",
        "«la Ley», sin decir cuál": "El texto dice «la Ley» sin decir cuál.", "se refiere a la ley nombrada antes": "El texto dice «dicha Ley» o algo parecido; se tomó la última ley nombrada.",
        "«la misma» después de nombrar otra ley": "El texto dice «la misma» después de nombrar otra ley.", "la ley se nombra antes del artículo": "La ley se nombra antes del artículo."}


def base(e):
    return int(re.match(r"\d+", e).group())


def variantes(e):
    yield e
    for g in IGUALES:
        for x in g:
            if re.search(rf"\b{x}\b", e):
                for y in g - {x}:
                    yield re.sub(rf"\b{x}\b", y, e)


class Segunda:
    """Encabezados de artículo según la lectura «-raw» del PDF."""
    def __init__(self):
        self.c = {}

    def de(self, ley):
        if ley not in self.c:
            L = lineas((RED / f"texto/{ley}.b.txt").read_text("utf-8"))
            L = [l for _, l in L[:corta_cuerpo(L)]]
            d = collections.defaultdict(list)
            for i, l in enumerate(L):
                if RE_CAB1.match(l) and (m := RE_CAB.match(l)):
                    d[etiqueta(m.group(1), m.group(2))].append(" ".join([l[m.end():], *L[i + 1:i + 3]])[:160])
            self.c[ley] = d
        return self.c[ley]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    cat = json.loads((RED / "catalogo.json").read_text("utf-8"))
    porid = {x["id"]: x for x in cat}
    leyes = {x["id"]: json.loads((RED / f"leyes/{x['id']}.json").read_text("utf-8")) for x in cat if x["tipo"] == "ley"}
    indice = {l: {a["et"]: a["der"] for a in d["articulos"]} for l, d in leyes.items()}
    rangos = {l: [a["et"] for a in d["articulos"]] for l, d in leyes.items()}
    seg = Segunda()
    rem, textos = [], {}

    for l, d in leyes.items():
        expresa = {"propia", "actual", "abreviada", "vecino", "«constitucional»"}
        for ci, c in enumerate(json.loads((RED / f"citas/{l}.json").read_text("utf-8"))):
            a = d["articulos"][c["a"]]
            orig, par = f"{l}.art{a['et']}", f"{l}.art{a['et']}.p{c['p'] + 1}"
            frag = a["p"][c["p"]][c["ini"]:c["fin"]]
            comun = {"cita": f"{l}.{ci + 1:04d}", "origen": par, "art": orig, "ini": c["ini"], "fragmento": frag}
            textos[par] = (orig, a["p"][c["p"]])

            def pon(destinos, buscado, sit, prueba, nota, pedido, rango=False):
                if porid[l].get("fin") and prueba:                    # quien cita ya no rige: no es un problema vigente
                    prueba, nota = None, "La ley que hace la cita ya no rige. " + (nota or "")
                rem.append({"id": f"{l}.{ci + 1:04d}.{len(rem):06d}", **comun, "candidatos": destinos, "id_buscado": buscado, "situacion": sit,
                            "prueba": prueba, "nota": nota, "pedido": pedido, "rango": rango, "nombre": c["nombre"]})

            nota0 = COMO.get(c["como"], "")
            D = c["ley"]
            if D is None:
                amb = c["como"] == "no localizada"
                pon([], None, "fuera_del_alcance", "por confirmar" if amb else None,
                    "Parece una ley federal, pero ese nombre no está ni en la lista de leyes vigentes ni en la de abrogadas." if amb else "Cita un documento que no está en la red (un reglamento, una ley local) o un nombre sin decir de qué ley es.", None)
                continue
            fin = porid[D].get("fin")
            pasado = bool(re.search(r"abrog|anterior ley|entonces|hasta el \d+ de|vigente hasta|vigentes? (?:en|durante|al)|derogad", a["p"][c["p"]][max(0, c["ini"] - 90):c["fin"] + 70], re.I))
            if fin:
                ok = c["segura"] and not pasado and not c["ctx"]
                pon([D], None, "destino_unico", "comprobado" if ok else "por confirmar",
                    f"La ley fue {porid[D]['motivo_fin']}; la fuente da la fecha {'-'.join(reversed(fin.split('-')))}." + ("" if ok else " El texto podría citarla a propósito, como ley anterior." if pasado or c["ctx"] else " " + nota0),
                    ", ".join(e for e, _ in c["arts"]) or None)
                continue
            if not c["arts"]:
                aviso = c["como"] in ("anterior", "variante")
                pon([D], None, "destino_unico", "por confirmar" if c["como"] == "anterior" else None, nota0 if aviso else None, None)
                continue
            ant = None
            for e, r in c["arts"]:
                hall = next((v for v in variantes(e) if v in indice[D]), None)
                if r and ant and hall and ant in indice[D]:                # rango: lo que hay en medio y sigue vigente
                    i, j = rangos[D].index(ant), rangos[D].index(hall)
                    for x in rangos[D][i + 1:j] if 0 < j - i < 80 else []:
                        if not indice[D][x]:
                            pon([f"{D}.art{x}"], None, "destino_unico", None if c["segura"] else "deducido", None if c["segura"] else nota0, x, True)
                ant = hall
                if hall and not indice[D][hall]:
                    pon([f"{D}.art{hall}"], None, "destino_unico", None if c["segura"] else "deducido", None if c["segura"] else nota0, e)
                elif hall:
                    raw = [x for v in variantes(e) for x in seg.de(D).get(v, [])]
                    conf = any(re.match(r"\W*(?:se\s+)?derog", x, re.I) for x in raw)
                    ajena = not (D == l and c["como"] == "actual")       # una ley que se nombra a sí misma suele hablar de la anterior
                    ok = ajena and c["segura"] and c["como"] in expresa and conf and not c["ctx"] and not pasado
                    pon([f"{D}.art{hall}"], None, "destino_unico", "comprobado" if ok else "por confirmar", "El artículo citado está derogado. " + ("" if ok else "" if not (c["segura"] and c["como"] in expresa) else "La ley se nombra a sí misma: podría referirse a la anterior del mismo nombre. " if not ajena else "El texto podría citarlo a propósito. " if conf else "La segunda lectura no lo confirma. ") + nota0, e)
                else:
                    raw = any(v in seg.de(D) for v in variantes(e))
                    ultimo = max(map(base, rangos[D]), default=0)
                    ok = c["segura"] and c["como"] in expresa and not (D == l and c["como"] == "actual") and not raw and not c["ctx"] and not pasado and len(rangos[D]) > 1
                    # el número base existe pero no con ese añadido: puede ser una letra de fracción mal leída
                    dudoso = not re.fullmatch(r"\d+", e) and not re.search(r"Bis|Ter|Quater|Quin|Sex", e) and str(base(e)) in indice[D]
                    pon([], f"{D}.art{e}", "sin_destino", "comprobado" if ok and not dudoso else "por confirmar",
                        f"El artículo citado no está en el texto vigente (el último es el {ultimo}). " + ("" if ok else nota0), e)

    # nodos: leyes, artículos y los párrafos que citan
    nodos = [{"id": x["id"], "padre": None, "derogado": bool(x.get("fin"))} for x in cat]
    for l, d in leyes.items():
        nodos += [{"id": f"{l}.art{a['et']}", "padre": l, "derogado": a["der"]} for a in d["articulos"]]
    parr = [{"id": k, "padre": o, "derogado": False, "texto": t} for k, (o, t) in textos.items()]
    (RED / "nodos.json").write_text(json.dumps({"nodos": nodos, "parrafos": parr}, ensure_ascii=False, separators=(",", ":")), "utf-8")
    (RED / "remisiones.json").write_text(json.dumps(rem, ensure_ascii=False, separators=(",", ":")), "utf-8")

    def clase(r):
        if r["situacion"] == "fuera_del_alcance":
            return "fuera"
        if r["situacion"] == "sin_destino":
            return "inexistente"
        x = r["candidatos"][0]
        l, _, e = x.partition(".art")
        return "derogada" if porid[l].get("fin") or e and indice[l][e] else "valida"
    for r in rem:
        r["clase"] = clase(r)
    cta = collections.Counter((r["clase"], r["prueba"]) for r in rem)
    print(len(nodos), "nodos,", len(parr), "párrafos que citan,", len(rem), "remisiones,", sum(len(p["texto"]) for p in parr) // 10**6, "M de letras")
    for k, v in cta.most_common():
        print(f"  {v:6d} {k}")
    entre = sum(1 for r in rem if r["candidatos"] and r["candidatos"][0].split(".art")[0] != r["art"].split(".art")[0])
    print("entre leyes distintas:", entre)
    (RED / "reporte_red.json").write_text(json.dumps({"nodos": len(nodos), "remisiones": len(rem), "entre_leyes": entre, "clases": [[*k, v] for k, v in cta.items()]}, ensure_ascii=False, indent=1), "utf-8")


if __name__ == "__main__":
    main()
