"""Arma una bóveda de Obsidian con las leyes enlazadas por sus citas.

  python base/boveda.py CARPETA              una nota por ley (rápida: empieza por aquí)
  python base/boveda.py CARPETA --articulos  además, una nota por cada artículo que cita o es citado

Solo lee datos/red y base; todo queda en CARPETA, que debe ser nueva o una bóveda hecha antes con este programa.
"""
import collections
import json
import re
import shutil
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
RED = BASE.parent / "datos/red"
sys.path[:0] = [str(BASE), str(BASE.parent / "scripts")]
import r7_mapa as r7  # noqa: E402

SELLO = "Hecha con base/boveda.py"
COLORES = ["#e6194b", "#3cb44b", "#ffe119", "#4363d8", "#f58231", "#911eb4", "#46f0f0", "#f032e6", "#bcf60c", "#fabebe", "#008080", "#e6beff", "#9a6324", "#aaffc3", "#808000", "#ffd8b1", "#a9a9a9"]


def lee(p):
    return json.loads(Path(p).read_text("utf-8"))


def limpio(s, n=100):
    """Nombre válido de archivo en Windows, macOS y Linux, y de enlace en Obsidian."""
    s = re.sub(r"\s+", " ", re.sub(r'[\\/:*?"<>|#^\[\]]', " ", s)).strip(" .")
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0].rstrip(" ,;") + "…"


def escapa(s):
    """El texto de una ley no lleva formato: que Obsidian no lo confunda con enlaces, etiquetas ni listas."""
    return re.sub(r"^(\s*)([-+>]|\d+\.)(?=\s)", r"\1\\\2", re.sub(r"([\[\]*_`#<$~=|%])", r"\\\1", s))


def props(**k):
    return "---\n" + "".join(f"{c}: {json.dumps(v, ensure_ascii=False)}\n" for c, v in k.items() if v not in (None, "", [])) + "---\n"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        raise SystemExit(__doc__)
    out, con_arts = Path(args[0]), "--articulos" in sys.argv
    if out.exists() and any(out.iterdir()):
        if not (out / "Léeme.md").exists() or SELLO not in (out / "Léeme.md").read_text("utf-8"):
            raise SystemExit(f"{out} no está vacía y no la hizo este programa: elige otra carpeta")
        for c in ("Leyes", "Artículos"):                              # lo demás (ajustes, complementos y notas propias) se conserva
            shutil.rmtree(out / c, ignore_errors=True)
    cat, rem, est = {x["id"]: x for x in lee(RED / "catalogo.json")}, lee(RED / "remisiones.json"), lee(BASE / "estado.json")
    materia = {i: m for m, v in r7.materias([i for i, x in cat.items() if x["tipo"] == "ley"]).items() for i in v}
    ley = lambda a: a.partition(".art")[0]
    citan = {ley(r["art"]) for r in rem} | {ley(c) for r in rem for c in r["candidatos"]}
    ids = [i for i in cat if i in materia or i in citan]
    nota, usados = {}, set()
    for i in ids:
        n = limpio(cat[i]["corto"] or cat[i]["nombre"])
        nota[i] = n if n.lower() not in usados else limpio(f"{n} ({i})", 120)
        usados.add(nota[i].lower())
    carpeta = {i: limpio(materia.get(i, r7.VIEJAS)) for i in ids}
    sale, entra, dudas = collections.defaultdict(collections.Counter), collections.Counter(), collections.defaultdict(list)
    asale, arts = collections.defaultdict(collections.Counter), set()
    for r in rem:
        a = r["art"]
        for c in r["candidatos"]:
            if ley(c) != ley(a):
                sale[ley(a)][ley(c)] += 1; entra[ley(c)] += 1
            if c != a:
                asale[a][c] += 1; arts |= {a} | ({c} if ".art" in c else set())
        if r["prueba"] in ("comprobado", "por confirmar"):
            dudas[ley(a)].append(r)
    et = lambda a: f"{ley(a)} {a.partition('.art')[2]}"
    liga = lambda c: f"[[{et(c)}]]" if ".art" in c and con_arts and c in arts else f"[[{nota[ley(c)]}]]" + (f", artículo {c.partition('.art')[2]}" if ".art" in c else "")
    (out / "Leyes").mkdir(parents=True, exist_ok=True)
    for i in ids:
        x, e, d = cat[i], est["leyes"].get(i, {}), dudas[i]
        rojas = [r for r in d if r["prueba"] == "comprobado"]
        viva = i in materia
        t = props(aliases=[i, x["nombre"]], clave=i, tipo="ley" if viva else "ley abrogada o invalidada", materia=materia.get(i), publicada=x["publicada"], reforma=e.get("reforma"), fin=x["fin"],
                  articulos=e.get("articulos"), cita_a=sum(sale[i].values()), la_citan=entra[i], citas_rotas=len(rojas) if viva else None, citas_por_confirmar=len(d) - len(rojas) if viva else None,
                  tags=["ley" if viva else "abrogada"] + (["con-citas-rotas"] if rojas else []))
        t += f"# {x['nombre']}\n\n" + (f"[Texto oficial]({x['url']}) · " if x.get("url") else "") + f"[Mapa](https://andreness.github.io/red-leyes-federales-mexico/mapa/red.html)\n"
        if not viva:
            t += f"\n**Ya no está en vigor** ({x['motivo_fin'] or 'abrogada'}{', ' + x['fin'] if x['fin'] else ''}).\n"
        for titulo, L in (("Citas rotas, comprobadas en el texto", rojas), ("Citas por confirmar", [r for r in d if r["prueba"] != "comprobado"])):
            if L:
                t += f"\n## {titulo}\n\n" + "".join(f"- Artículo {r['art'].partition('.art')[2]}: «{escapa(r['fragmento'])}»" + (f" → {liga(r['candidatos'][0])}" if r["candidatos"] else "") + (f". {escapa(r['nota'])}" if r["nota"] else "") + "\n" for r in L)
        if sale[i]:
            t += "\n## Leyes que cita\n\n" + "".join(f"- [[{nota[c]}]] ({n})\n" for c, n in sale[i].most_common())
        p = out / "Leyes" / carpeta[i]; p.mkdir(exist_ok=True)
        (p / f"{nota[i]}.md").write_text(t, "utf-8")
    hechos = 0
    if con_arts:
        for i in materia:
            p = out / "Artículos" / carpeta[i] / i
            for a in lee(BASE / "leyes" / f"{i}.json")["articulos"]:
                k = f"{i}.art{a['et']}"
                if k not in arts:
                    continue
                p.mkdir(parents=True, exist_ok=True); hechos += 1
                (p / f"{i} {a['et']}.md").write_text(
                    props(aliases=[f"Artículo {a['et']} de la {cat[i]['corto'] or cat[i]['nombre']}"], ley=f"[[{nota[i]}]]", reforma=a["dof"], derogado=a["derogado"] or None, corte=a.get("corte"), tags=["artículo"])
                    + f"# Artículo {a['et']}\n\n[[{nota[i]}]]" + (f" · {escapa(a['lugar'])}" if a["lugar"] else "") + "\n\n" + "\n\n".join(escapa(q) for q in a["texto"][:r7.RECORTE].split("\n"))
                    + ("\n\n(Texto recortado: consulta el PDF oficial.)" if len(a["texto"]) > r7.RECORTE else "") + "\n"
                    + ("\n## Cita a\n\n" + "".join(f"- {liga(c)}\n" for c in asale[k]) if asale[k] else ""), "utf-8")
    (out / "Léeme.md").write_text(f"""# Leyes federales de México en Obsidian

{SELLO} · leyes revisadas el {est['revisado'][:10]} · **borrador, no validado jurídicamente**.

Cada punto de la gráfica es una ley{' o un artículo' if con_arts else ''}; cada línea, que una cita a la otra. Las carpetas son las materias del mapa.

- Las notas de `Leyes` y `Artículos` se vuelven a escribir al actualizar: **pon tus notas en otra carpeta**.
- En cada ley, «Citas rotas» son las rojas del mapa y «Citas por confirmar», las ámbar.
- «Vínculos entrantes» (panel derecho) muestra quién cita la nota que tienes abierta.
- Las citas que solo apuntan a otra parte de la misma ley no se dibujan entre leyes.
""", "utf-8")
    cfg = out / ".obsidian"; cfg.mkdir(exist_ok=True)
    if not (cfg / "graph.json").exists():
        grupos = [{"query": f'path:"{m}"', "color": {"a": 1, "rgb": int(COLORES[n % len(COLORES)][1:], 16)}} for n, m in enumerate(sorted(set(carpeta.values())))]
        (cfg / "graph.json").write_text(json.dumps({"colorGroups": grupos, "showOrphans": True}, ensure_ascii=False, indent=1), "utf-8")
    c3d = cfg / "plugins/new-3d-graph"                                # complemento «New 3D Graph»: al instalarlo encuentra los colores puestos
    if not (c3d / "data.json").exists():
        c3d.mkdir(parents=True, exist_ok=True)
        (c3d / "data.json").write_text(json.dumps({"groups": [{"query": f"path:{b}/{m}", "color": COLORES[n % len(COLORES)]} for n, m in enumerate(sorted(set(carpeta.values()))) for b in (["Leyes", "Artículos"] if con_arts else ["Leyes"])]}, ensure_ascii=False, indent=1), "utf-8")
    print(f"{len(ids)} leyes, {hechos} artículos, {sum(len(v) for v in sale.values())} vínculos entre leyes -> {out}")


if __name__ == "__main__":
    main()
