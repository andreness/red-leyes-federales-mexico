"""Etapa 6: comprueba los expedientes de revision/casos.json contra los datos y escribe datos/casos.json.

Busca además, con una regla, citas a párrafos por número cuyo artículo recibió párrafos nuevos después:
son las que pueden existir y aun así llegar hoy a otro texto.
"""
import collections
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FECHA = re.compile(r"(\d\d)-(\d\d)-(\d{4})")
CAUSAS = {"ley", "lectura", "programa"}


def fechas(notas):
    return [f"{a}-{m}-{d}" for t in notas for d, m, a in FECHA.findall(t)]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    lee = lambda x: json.loads((RAIZ / x).read_text("utf-8"))
    nodos, rems, clase = lee("datos/nodos.json")["nodos"], lee("datos/remisiones.json")["remisiones"], lee("datos/clasificacion.json")
    N, R = {n["id"]: n for n in nodos}, {r["id"]: r for r in rems}
    if set(clase) != set(R):
        raise SystemExit("clasificacion.json no corresponde a remisiones.json: ejecuta antes scripts/e4_lean.py")
    hijos = collections.defaultdict(list)
    for n in nodos:
        hijos[n["padre"]].append(n)
    expedientes = lee("revision/casos.json")
    casos, leidos, fallas = expedientes["casos"], expedientes["parrafos_leidos_sin_problema"], []

    def linaje(i):
        while i:
            yield N[i]
            i = N[i]["padre"]

    def ramas(i):
        yield N[i]
        for h in hijos[i]:
            yield from ramas(h["id"])

    def reformado_despues(r):
        d = re.search(r"\.dec(\d{4}-\d\d-\d\d)", r["origen"])
        return any(f > d[1] for c in r["candidatos"] if ".art" in c for n in (*linaje(c), *ramas(c)) if n["tipo"] != "ley" for f in fechas(n["notas"]))

    reglas = {"plural_sin_numero": lambda r: (r["limite"] or "").startswith("por regla"),
              "transitorio_con_reforma_posterior": lambda r: r["zona"] == "transitorio" and r["clase"] == "disposición"
              and clase[r["id"]] == "válida" and reformado_despues(r)}
    en_caso = collections.Counter()
    for c in casos:
        c["grupo"] = [r["id"] for r in rems if reglas[c["regla"]](r)] if "regla" in c else []
        c.setdefault("lugares", [])
        c.setdefault("sugeridos", [])
        en_caso.update(c["remisiones"])
        if c["causa"] not in CAUSAS or c["prioridad"] not in ("alta", "media", "baja"):
            fallas.append(f"{c['id']}: causa o prioridad desconocida")
        if c["inclinacion"] is not None and not 0 <= c["inclinacion"] < len(c["opciones"]):
            fallas.append(f"{c['id']}: inclinación fuera de las opciones")
        for i in ("hechos", "pregunta", "consecuencia", "correccion", "titulo"):
            if not c.get(i):
                fallas.append(f"{c['id']}: falta {i}")
        fallas += [f"{c['id']}: no existe la remisión {i}" for i in c["remisiones"] if i not in R]
        fallas += [f"{c['id']}: no existe {i}" for i in c["evidencia"] + c["sugeridos"] if i not in N]
        fallas += [f"{c['id']}: «{f}» no aparece una sola vez en {i}" for i, f in c["lugares"] if i not in N or N[i].get("texto", "").count(f) != 1]
        if not (c["remisiones"] or c["lugares"] or c["grupo"]):
            fallas.append(f"{c['id']}: no señala ningún lugar")
        # cada frase entre comillas de los hechos está en el origen, la evidencia o los lugares
        donde = " ".join(n.get("texto", "") for i in {*c["evidencia"], *(R[x]["origen"] for x in c["remisiones"] if x in R), *(i for i, _ in c["lugares"])} if i in N for n in ramas(i))
        if "regla" not in c:
            fallas += [f"{c['id']}: la cita «{q}» no es literal" for q in re.findall("«([^»]+)»", c["hechos"]) if q not in donde]
        # cada fecha mencionada consta en las notas o en el decreto
        MES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
        base = {*c["evidencia"], *(R[x]["origen"] for x in c["remisiones"] if x in R), *(i for i, _ in c["lugares"])}
        consta = {f for i in base if i in N for n in (*linaje(i), *ramas(i)) if n["tipo"] != "ley" for f in fechas(n["notas"]) + ([n["fecha"]] if n.get("fecha") else [])}
        for d, m, a in re.findall(r"(\d{1,2}|primero) de (\w+) de (\d{4})", c["hechos"]):
            f = f"{a}-{MES.index(m) + 1:02d}-{1 if d == 'primero' else int(d):02d}"
            if f not in consta and f"{d} de {m} de {a}" not in donde:
                fallas.append(f"{c['id']}: la fecha {f} no consta en la fuente señalada")
    malas = {i for i, e in clase.items() if e in ("derogada", "inexistente", "ambigua")}
    fallas += [f"{i} ({clase[i]}) no está en ningún caso" for i in sorted(malas - set(en_caso))]
    fallas += [f"{i} está en {k} casos" for i, k in en_caso.items() if k > 1]
    if len({c["id"] for c in casos}) != len(casos):
        fallas.append("hay casos con el mismo identificador")

    # párrafos citados por número que pudieron recorrerse
    recorridos = []
    for r in rems:
        if r["zona"] != "cuerpo" or len(r["candidatos"]) != 1 or N[r["candidatos"][0]]["tipo"] != "párrafo" or "párrafo" not in r["ruta"]:
            continue
        if re.search(r"anterior|siguiente|este mismo|antecede|precedente|[úu]ltim", r["ruta"] + r["fragmento"], re.I):
            continue
        d = N[r["candidatos"][0]]
        ultima = max([f for n in linaje(r["origen"]) for f in fechas(n["notas"])], default="0")
        nuevos = [h["id"] for h in hijos[d["padre"]] if h["tipo"] == "párrafo" and int(h["etiqueta"]) <= int(d["etiqueta"])
                  and any(re.search("dicionad", t) and min(fechas([t]), default="0") > ultima for t in h["notas"])]
        if nuevos:
            recorridos.append({"remision": r["id"], "origen": r["origen"], "destino": d["id"], "agregados_despues": nuevos, "en_caso": r["id"] in en_caso})
    fallas += [f"{x['remision']}: {x['origen']} cita {x['destino']}, que pudo recorrerse, y no está en ningún caso" for x in recorridos if not x["en_caso"] and x["remision"] not in leidos]

    if fallas:
        print("FALLAS:", *fallas, sep="\n  ")
        sys.exit(1)
    (RAIZ / "datos/casos.json").write_text(json.dumps({"casos": casos, "parrafos_que_pudieron_recorrerse": recorridos}, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"{len(casos)} casos:", dict(collections.Counter(c["causa"] for c in casos)), "| prioridad:", dict(collections.Counter(c["prioridad"] for c in casos)))
    print(f"{len(malas)} remisiones con problema, cada una en un solo caso; {len(recorridos)} citas a párrafos que pudieron recorrerse, todas en un caso o ya leídas")
    print("grupos:", {c["id"]: len(c["grupo"]) for c in casos if c["grupo"]})


if __name__ == "__main__":
    main()
