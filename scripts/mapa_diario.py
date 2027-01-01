"""Pone al día la red de leyes con los textos que la base ya aceptó, sin que nadie tenga que estar presente.

  python -X utf8 scripts/mapa_diario.py              solo trabaja si algo cambió
  python -X utf8 scripts/mapa_diario.py --ver        solo dice si hace falta rehacerlo
  python -X utf8 scripts/mapa_diario.py --rehacer    repite los pasos aunque nada haya cambiado (para probar)
  python -X utf8 scripts/mapa_diario.py --aceptar    publica aunque el mapa cambie mucho de golpe, después de revisarlo

1. Compara los PDF, nombres y fechas de abrogación con los que se usaron para hacer el mapa.
2. Descarga solo los PDF que cambiaron; deben ser exactamente los que aceptó base/actualizar.py.
3. Vuelve a unir todas las citas, las verifica con Lean y crea mapa/red.html.
4. Si aparecen demasiados problemas nuevos o se pierden citas, se detiene y no toca el mapa publicado.

El mapa a detalle de la Constitución y la Ley de Amparo (mapa/mapa.html) no se rehace: sus casos se revisaron a mano.
Necesita pdftotext y Lean 4.
"""
import collections
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "scripts"))
import ejecutar  # noqa: E402
import r1_catalogo as r1  # noqa: E402
import r2_texto as r2  # noqa: E402
import r4_citas as r4  # noqa: E402

RED = RAIZ / "datos/red"
MAX_ROJAS, MAX_PIERDE = 30, .02                                       # más problemas nuevos o más citas perdidas que esto: lo mira una persona


def lee(p):
    return json.loads(p.read_text("utf-8"))


def escribe(p, x):
    p.write_text(json.dumps(x, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")


def fuentes(hoy):
    """Lista de leyes según el índice de hoy, con los PDF que la base aceptó. -> (registro nuevo, {clave: PDF nuevo}, avisos)"""
    antes = {x["id"]: x for x in lee(r1.SALIDA)["leyes"]}
    base = lee(RAIZ / "base/estado.json")["leyes"]
    indice, abrogadas = (r1.baja(r1.BASE + u)[0] for u in ("index.htm", "abroga.htm"))
    cat = r1.catalogo(indice.decode("cp1252", "replace"))
    if len(cat) < .95 * len(antes):
        raise SystemExit(f"El índice de la Cámara trae solo {len(cat)} leyes: no se cambia nada.")
    if len(r1.filas(abrogadas.decode("cp1252", "replace"))) < .95 * len(r1.filas(r1.ABROGADAS.read_bytes().decode("cp1252", "replace"))):
        raise SystemExit("La lista de leyes abrogadas está incompleta: no se cambia nada.")

    def una(c):
        a, b = antes.get(c["id"]), base.get(c["id"], {})
        if a and a["sha256"] == b.get("sha256"):
            return {**a, **c}, None, None
        if not b.get("sha256"):
            return a and {**a, **c}, None, f"{c['id']}: la base todavía no la acepta"
        cuerpo, mod = r1.baja(r1.BASE + c["pdf"])
        h = hashlib.sha256(cuerpo).hexdigest()
        if h != b["sha256"]:
            return a and {**a, **c}, None, f"{c['id']}: el PDF del sitio no es el que aceptó la base; se usa el anterior"
        p = r1.CARPETA / f"{c['id']}.pdf"
        return {**c, "url": r1.BASE + c["pdf"], "archivo": p.relative_to(RAIZ).as_posix(), "bytes": len(cuerpo), "sha256": h,
                "http_last_modified": mod, "descargado": hoy}, cuerpo, None

    with cf.ThreadPoolExecutor(5) as ex:
        R = list(ex.map(una, cat))
    r1.INDICE.write_bytes(indice)
    r1.ABROGADAS.write_bytes(abrogadas)
    reg = {"indice": r1.BASE + "index.htm", "consultado": hoy, "leyes": [x for x, _, _ in R if x]}
    return reg, {x["id"]: c for x, c, _ in R if c}, [a for _, _, a in R if a]


def problemas():
    """Cuántas conexiones hay y cuáles son los problemas comprobados, sin depender del lugar exacto del párrafo."""
    rem = lee(RED / "remisiones.json")
    return len(rem), collections.Counter((r["art"], r["fragmento"], (r["candidatos"] or [r["id_buscado"]])[0]) for r in rem if r["prueba"] == "comprobado")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    op = set(sys.argv[1:])
    if op - {"--ver", "--rehacer", "--aceptar"}:
        raise SystemExit(__doc__)
    hoy = str(dt.datetime.now(ZoneInfo("America/Mexico_City")).date())
    guardados = {p: p.read_bytes() for p in (r1.SALIDA, r1.INDICE, r1.ABROGADAS)}
    cat0, previo = lee(RED / "catalogo.json"), lee(r1.SALIDA)
    reg, nuevos, avisos = fuentes(hoy)
    escribe(r1.SALIDA, reg)
    for a in avisos:
        print("AVISO", a)
    cat1 = r4.catalogo()[0]
    igual = not nuevos and cat1 == cat0
    if igual and "--rehacer" not in op or "--ver" in op:
        for p, b in guardados.items():
            p.write_bytes(b)
        print("El mapa ya está al día." if igual else "Hay que rehacer el mapa.")
        return

    viejas, ahora = {x["id"]: x for x in cat0}, {x["id"]: x for x in cat1}
    if nuevos:
        print("texto nuevo:", ", ".join(sorted(nuevos)))
    for k in sorted(set(viejas) - set(ahora)):
        print("sale de la lista de leyes vigentes:", viejas[k]["nombre"])
    for k, x in ahora.items():
        if x["fin"] and x["tipo"] == "ley" and not viejas.get(k, {}).get("fin"):
            print(f"ya no rige ({x['motivo_fin']}, {x['fin']}):", x["nombre"])
    sin = [x["id"] for x in reg["leyes"] if x["abrogada"] and not ahora[x["id"]]["fin"]]
    if sin:
        print("AVISO el índice dice que se abrogó, sin una fecha que se pueda leer o con una fecha futura:", ", ".join(sin))

    r1.CARPETA.mkdir(parents=True, exist_ok=True)
    r2.SAL.mkdir(parents=True, exist_ok=True)
    porid = {x["id"]: x for x in reg["leyes"]}
    for k, cuerpo in nuevos.items():
        (RAIZ / porid[k]["archivo"]).write_bytes(cuerpo)
        for m in "ab":
            (r2.SAL / f"{k}.{m}.txt").unlink(missing_ok=True)
    with cf.ThreadPoolExecutor(4) as ex:
        list(ex.map(r2.una, [porid[k] for k in nuevos]))
    for x in previo["leyes"]:
        if x["id"] not in porid:                                      # la ley ya no está entre las vigentes
            for c in ("leyes", "citas"):
                (RED / c / f"{x['id']}.json").unlink(missing_ok=True)
    n0, rojas0 = problemas()
    if nuevos:
        ejecutar.corre("Separar en artículos las leyes que cambiaron", "r3_articulos.py", *sorted(nuevos))
        base = lee(RAIZ / "base/estado.json")["leyes"]
        if mal := [k for k in nuevos if len(lee(RED / f"leyes/{k}.json")["articulos"]) != base[k]["articulos"]]:
            raise SystemExit("El mapa y la base leen distinto: " + ", ".join(mal))
    ejecutar.corre("Extraer las citas", "r4_citas.py")
    ejecutar.corre("Unir cada cita con su destino", "r5_red.py")

    n1, rojas1 = problemas()
    entran, salen = rojas1 - rojas0, rojas0 - rojas1
    print(f"{n0:,} -> {n1:,} conexiones; {sum(rojas0.values())} -> {sum(rojas1.values())} problemas comprobados ({sum(entran.values())} nuevos, {sum(salen.values())} salen)")
    for s, L in (("+", entran), ("-", salen)):
        for (art, frag, dest), _ in list(L.items())[:40]:
            d = ahora.get(dest) or viejas.get(dest)
            print(f"  {s} {art.replace('.art', ' ')}: «{frag[:120]}» -> {d['nombre'] if d else dest.replace('.art', ' ')}")
    if (sum(entran.values()) > MAX_ROJAS or n1 < (1 - MAX_PIERDE) * n0) and "--aceptar" not in op:
        print("POR REVISAR MAPA | cambia demasiado de una vez: no se publicó")
        raise SystemExit(1)

    if not (RAIZ / "lean/build/Carga.olean").exists():
        ejecutar.corre("Preparar Lean", "e4_lean.py")
    ejecutar.corre("Verificar la red con Lean", "r6_lean.py")
    ejecutar.corre("Comprobar que Lean rechaza copias alteradas", "r6_lean.py", "--alterar")
    ejecutar.corre("Crear el mapa", "r7_mapa.py")
    print("mapa listo")


if __name__ == "__main__":
    main()
