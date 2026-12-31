"""Escribe mapa/mapa.html: un solo archivo local con el mapa por niveles, los expedientes y la revisión de abogados.

Usa Cytoscape.js 3.35.1 (licencia MIT, lib/cytoscape-LICENSE.txt), incluido dentro del archivo: no necesita Internet.
"""
import hashlib
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
EST = ["válida", "derogada", "inexistente", "ambigua", "fuera del alcance"]


def dmy(f):
    return "-".join(reversed(f.split("-")))


def motivo(c, d, estado):
    """Lo que la fuente dice de la historia del destino; sin conclusiones."""
    h = d["historia"]
    if not h:
        return None
    if h["estado"] == "derogado":
        s = f"«{h['nodo']}» está derogado" + (f" desde el {dmy(h['derogado_el'])}" if h["derogado_el"] else "")
        s += f"; {h['relacion']}" if h["relacion"] else ""
        return s + ("; la cita anuncia la lista completa, que incluye esta parte" if c["anuncia_lista"] else "") + "."
    s = f"Lo último que sí existe es «{h['existe_hasta']}»" if h["existe_hasta"] else "El artículo no está en el texto vigente"
    post = h["reformas_posteriores"]
    return s + (f"; hay reformas posteriores a la cita, la última del {dmy(post[-1]['fecha'])}" if post else "; la fuente no trae nota que lo explique") + "."


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    lee = lambda x: json.loads((RAIZ / "datos" / x).read_text("utf-8"))
    dn, rems, clase, der = lee("nodos.json"), lee("remisiones.json")["remisiones"], lee("clasificacion.json"), lee("derogaciones.json")
    nodos = dn["nodos"]
    if set(clase) != {r["id"] for r in rems}:
        raise SystemExit("clasificacion.json no corresponde a remisiones.json: ejecuta antes scripts/e4_lean.py")
    pos = {n["id"]: i for i, n in enumerate(nodos)}
    porque = {d["remision"]: motivo(c, d, clase[d["remision"]]) for c in der["citas"] for d in c["destinos"]}
    N = [[n["id"], n["tipo"], pos[n["padre"]] if n["padre"] else -1, n["etiqueta"], n.get("texto"), n.get("marcador"),
          1 if n["derogado"] else 0, n["notas"], n["pag"], n.get("nombre") or n.get("titulo"), n.get("fecha"),
          pos[n["division"]] if n.get("division") else -1] for n in nodos]
    R = [[r["id"], r["cita"], pos[r["origen"]], r["ini"], r["fin"], EST.index(clase[r["id"]]), 1 if r["clase"] == "ley completa" else 0, r["ruta"],
          [pos[c] for c in r["candidatos"]], r["ley_citada"] if clase[r["id"]] == EST[4] else None,
          r["limite"] if r["limite"] and not r["limite"].startswith("uno") else None, porque.get(r["id"])] for r in rems]
    casos = lee("casos.json")["casos"]
    CAMPOS = ("id", "causa", "prioridad", "titulo", "remisiones", "grupo", "lugares", "evidencia", "sugeridos", "hechos", "pregunta",
              "consecuencia", "correccion", "opciones", "inclinacion")
    K = []
    for c in casos:
        k = {x: c[x] for x in CAMPOS}
        # si cambia lo que se pregunta o lo que se puede contestar, las respuestas viejas no se cuentan
        k["v"] = hashlib.sha256(json.dumps([c["hechos"], c["pregunta"], c["opciones"]], ensure_ascii=False).encode()).hexdigest()[:8]
        K.append(k)
    datos = {"casos": K, "corte": dn["corte"], "nodos": N, "remisiones": R, "buscados": {r["id"]: r["id_buscado"] for r in rems if r["id_buscado"]}}
    texto = json.dumps(datos, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    pagina = (RAIZ / "scripts/plantilla_mapa.html").read_text("utf-8")
    lib = (RAIZ / "lib/cytoscape-3.35.1.min.js").read_text("utf-8")
    assert pagina.count("%DATOS%") == pagina.count("%CYTOSCAPE%") == 1 and "</script" not in lib.lower()
    (RAIZ / "mapa").mkdir(exist_ok=True)
    (RAIZ / "mapa/mapa.html").write_text(pagina.replace("%CYTOSCAPE%", lib).replace("%DATOS%", texto), "utf-8")
    print(f"mapa/mapa.html: {len(N)} nodos, {len(R)} remisiones, {len(K)} casos")


if __name__ == "__main__":
    main()
