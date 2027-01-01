"""Pone al día la base de leyes federales.  python base/actualizar.py [--aceptar CLAVE ... | --si-falta]

1. Pregunta a la Cámara de Diputados qué archivos cambiaron (no vuelve a descargar los que siguen igual).
2. Separa en artículos las leyes que cambiaron, las compara con la copia anterior y guarda el antes y el después.
3. Si algo no cuadra, conserva la copia anterior y deja la ley «por revisar». Con --aceptar se admite después de revisarla.
4. Busca en el Diario Oficial los decretos que la Cámara todavía no integra a su texto.

Con --si-falta no repite una revisión que ya salió bien hoy: lo usan los horarios de respaldo.
Termina con código 1 si hubo errores o leyes nuevas por revisar: así GitHub avisa por correo.
Necesita Python 3.12 y pdftotext.
"""
import collections
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

BASE = Path(__file__).resolve().parent
sys.path[:0] = [str(BASE), str(BASE.parent / "scripts")]
import dof  # noqa: E402
import leer  # noqa: E402
import r1_catalogo as r1  # noqa: E402

ESTADO, LEYES, CAMBIOS = BASE / "estado.json", BASE / "leyes", BASE / "cambios"
MINIMO = 300                                                          # si el índice trae menos leyes, algo falló en la página
DIAS_ATRAS = 3                                                        # el DOF a veces agrega ediciones: se repasan los últimos días


def escribe(p, x):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")


def escribe_ley(d):
    """Un artículo por renglón, para que cada reforma se lea bien en el historial de Git."""
    j = lambda x: json.dumps(x, ensure_ascii=False)
    lista = lambda n: f'"{n}":[\n' + ",\n".join(map(j, d[n])) + "\n]"
    escribe(LEYES / f"{d['id']}.json", f'{{"id":{j(d["id"])},"nombre":{j(d["nombre"])},"reforma":{j(d["reforma"])},\n{lista("articulos")},\n{lista("transitorios")}}}\n')


def pide(url, etag=None, intentos=4):
    """-> (contenido o None si no cambió, etag, fecha del archivo)"""
    h = {"User-Agent": "Mozilla/5.0", **({"If-None-Match": etag} if etag else {})}
    for i in range(intentos):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=90) as r:
                return r.read(), r.headers.get("ETag"), r.headers.get("Last-Modified")
        except urllib.error.HTTPError as e:
            if e.code == 304:
                return None, etag, None
            error = e
        except OSError as e:
            error = e
        time.sleep(3 * (i + 1))
    raise error


def compara(a, b):
    """Cambios entre dos lecturas de la misma ley: [{et, tipo, dof, con_nota, antes, despues}]"""
    A, B = ({x["et"]: x for x in d["articulos"]} for d in (a, b))
    out = []
    for et in [*B, *(e for e in A if e not in B)]:
        x, y = A.get(et), B.get(et)
        nota = bool(y and y["dof"] and y["dof"] > ((x or {}).get("dof") or (a["reforma"] or "")))
        if x and y:
            if re.sub(r"\s+", "", x["texto"]) == re.sub(r"\s+", "", y["texto"]):
                continue
            if not nota and sorted(x["texto"].split()) == sorted(y["texto"].split()):
                continue                                              # mismas palabras en otro acomodo de la tabla
        tipo = "nuevo" if not x else "desaparece" if not y else "derogado" if y["derogado"] and not x["derogado"] else "modificado"
        out.append({"et": et, "tipo": tipo, "dof": y and y["dof"], "con_nota": nota, "antes": x and x["texto"], "despues": y and y["texto"]})
    return out


def motivos(a, b, dif):
    """Razones para no publicar un cambio sin que alguien lo mire."""
    out = []
    if b["sin_lugar"] > 20:
        out.append(f"{b['sin_lugar']} palabras del PDF no quedaron en ningún artículo")
    if a:
        if (b["reforma"] or "") < (a["reforma"] or ""):
            out.append(f"el PDF nuevo dice una reforma más vieja ({b['reforma']}) que la guardada ({a['reforma']})")
        if q := [x["et"] for x in dif if x["tipo"] == "desaparece"]:
            out.append("desaparecen artículos sin que conste su derogación: " + ", ".join(q[:15]))
        sin = [x["et"] for x in dif if x["tipo"] != "desaparece" and not x["con_nota"]]
        if len(sin) > max(5, .2 * len(dif)):
            out.append(f"{len(sin)} artículos cambian sin nota de reforma: " + ", ".join(sin[:15]))
    return out


def registra(a, b, dif, hoy, **extra):
    """Guarda el detalle del cambio y lo agrega al índice que lee la página."""
    antes = (a or {}).get("reforma")
    clave = lambda t: (t["publicado"], re.sub(r"\W+", "", t["titulo"] or "").lower()[:120])
    ya = {clave(t) for t in a["transitorios"]} if a else set()
    trans = [t for t in b["transitorios"] if clave(t) not in ya] if a else []
    ev = {"ley": b["id"], "nombre": b["nombre"], "detectado": hoy, "reforma_anterior": antes, "reforma": b["reforma"], "nueva": a is None, **extra}
    nombre = next(n for i in range(1, 99) if not (CAMBIOS / (n := f"{hoy}_{b['id']}{f'_{i}' if i > 1 else ''}.json")).exists())
    escribe(CAMBIOS / nombre, {**ev, "articulos": dif, "transitorios": trans})
    p = CAMBIOS / "indice.json"
    ind = json.loads(p.read_text("utf-8")) if p.exists() else []
    ind.append({**ev, "archivo": nombre, "articulos": [[x["et"], x["tipo"], x["con_nota"]] for x in dif], "decretos": [t["publicado"] for t in trans if t["publicado"]]})
    escribe(p, sorted(ind, key=lambda x: (x["reforma"] or "", x["ley"]), reverse=True))


def procesa(c, cuerpo, reg, hoy, aceptar=False):
    """Lee el PDF nuevo y decide. -> (registro para estado.json, motivos para revisar)"""
    if not cuerpo.startswith(b"%PDF"):
        raise ValueError("la respuesta no es un PDF")
    with tempfile.TemporaryDirectory() as t:
        pdf = Path(t) / "ley.pdf"
        pdf.write_bytes(cuerpo)
        b = leer.lee(pdf, c["id"])
    b["nombre"] = c["nombre"]
    p = LEYES / f"{c['id']}.json"
    a = json.loads(p.read_text("utf-8")) if p.exists() else None
    dif = compara(a, b) if a else []
    por = [] if aceptar else motivos(a, b, dif)
    if por:
        return None, por
    if a is None or dif or a["reforma"] != b["reforma"]:
        registra(a, b, dif, hoy)
    escribe_ley(b)
    return {**reg, "sha256": hashlib.sha256(cuerpo).hexdigest(), **resumen(b)}, []


def resumen(b):
    """Lo que estado.json guarda de cada ley. «decretos» son las fechas de los decretos que su texto ya integra."""
    return {"reforma": b["reforma"], "articulos": len(b["articulos"]), "decretos": sorted({t["publicado"] for t in b["transitorios"] if t["publicado"]}),
            "corte": [a["et"] for a in b["articulos"] if a.get("corte")], "datos": hashlib.sha256((LEYES / f"{b['id']}.json").read_bytes()).hexdigest()}


def refleja(v, x):
    """¿El texto de la Cámara ya integra este decreto? Basta su fecha entre los transitorios, o una reforma posterior."""
    return x["fecha"] in v.get("decretos", []) or (v["reforma"] or "") >= x["fecha"] or bool(v.get("abrogada"))


def pendientes(est, hoy):
    """Decretos del DOF que el texto de la Cámara todavía no refleja."""
    cat = [{"id": k, "nombre": x["nombre"]} for k, x in est["leyes"].items() if x["vigente"]]
    dia = min(dt.date.fromisoformat(est["dof_hasta"]) + dt.timedelta(1), hoy - dt.timedelta(DIAS_ATRAS))
    vistos = {x["codigo"]: x for x in est["decretos"]}
    dias = [dia + dt.timedelta(i) for i in range((hoy - dia).days + 1)]
    with cf.ThreadPoolExecutor(4) as ex:
        for L in ex.map(lambda d: dof.del_dia(d, cat), dias):
            vistos.update({x["codigo"]: x for x in L})
    est["dof_hasta"] = str(hoy)
    nombres = [dof.llano(x["nombre"]) for x in cat]
    out = []
    for x in vistos.values():
        ya = [k for k in x["leyes"] if k in est["leyes"] and refleja(est["leyes"][k], x)]
        x["faltan"] = [k for k in x["leyes"] if k not in ya and est["leyes"].get(k, {}).get("vigente")]
        if ya and "erratas" in x["titulo"].lower():                   # una fe de erratas nombra el decreto entero, pero corrige solo una ley
            x["faltan"] = []
        x["nuevas"] = [n for n in x["nuevas"] if not any(dof.llano(n) in m for m in nombres)]
        if x["faltan"] or x["nuevas"]:
            out.append(x)
    est["decretos"] = sorted(out, key=lambda x: (x["fecha"], x["codigo"]), reverse=True)


def al_corriente(est, ahora):
    """¿Ya hubo hoy una revisión completa? Antes de las 9:00 no cuenta: la Cámara puede publicar durante la mañana."""
    return est["revisado"] >= f"{ahora.date()}T09:00" and not est["errores"]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    aceptar = set(sys.argv[2:]) if sys.argv[1:2] == ["--aceptar"] else set()
    si_falta = sys.argv[1:] == ["--si-falta"]
    if sys.argv[1:] and not aceptar and not si_falta:
        raise SystemExit(__doc__)
    ahora = dt.datetime.now(ZoneInfo("America/Mexico_City"))
    hoy = str(ahora.date())
    est = json.loads(ESTADO.read_text("utf-8"))
    if si_falta and al_corriente(est, ahora):
        print("Hoy ya se revisó:", est["revisado"])
        return
    if malas := aceptar - set(est["por_revisar"]):
        raise SystemExit("No están por revisar: " + ", ".join(sorted(malas)))
    cat = r1.catalogo(pide(r1.BASE + "index.htm")[0].decode("cp1252", "replace"))
    if len(cat) < MINIMO:
        raise SystemExit(f"El índice de la Cámara trae solo {len(cat)} leyes: no se cambia nada.")
    leyes, errores, nuevas_rev, cuenta = est["leyes"], [], [], collections.Counter()

    def trae(c):
        try:
            v = leyes.get(c["id"], {})
            return c, pide(r1.BASE + c["pdf"], None if c["id"] in aceptar else v.get("etag"))
        except OSError as e:
            return c, e

    with cf.ThreadPoolExecutor(5) as ex:
        for c, r in ex.map(trae, cat):
            k, reg = c["id"], {**leyes.get(c["id"], {}), "nombre": c["nombre"], "ficha": c["ficha"], "url": r1.BASE + c["pdf"], "vigente": True, "abrogada": c["abrogada"]}
            reg.pop("retirada", None)
            try:
                if isinstance(r, Exception):
                    raise r
                cuerpo, etag, mod = r
                if cuerpo is None or hashlib.sha256(cuerpo).hexdigest() == reg.get("sha256"):
                    cuenta["iguales"] += 1
                    est["por_revisar"].pop(k, None)                   # el sitio volvió a servir el archivo que ya teníamos
                else:
                    nuevo, por = procesa(c, cuerpo, reg, hoy, k in aceptar)
                    if por:                                           # sin guardar el etag: se vuelve a intentar cada día
                        h = hashlib.sha256(cuerpo).hexdigest()
                        if est["por_revisar"].get(k, {}).get("sha256") != h:
                            nuevas_rev.append(k)
                            est["por_revisar"][k] = {"detectado": hoy, "sha256": h, "motivos": por}
                        if k in leyes:
                            leyes[k] = reg
                        continue
                    est["por_revisar"].pop(k, None)
                    reg = nuevo
                    cuenta["actualizadas"] += 1
                    print("actualizada:", k, reg["reforma"])
                if cuerpo is not None:
                    reg |= {"etag": etag, "archivo_del": mod}
                leyes[k] = reg
            except (OSError, ValueError, subprocess.SubprocessError) as e:
                errores.append(f"{k}: {e}")
    for k in set(leyes) - {c["id"] for c in cat}:
        if leyes[k]["vigente"]:
            leyes[k] |= {"vigente": False, "retirada": hoy}
            print("ya no está en el índice de leyes vigentes:", k)
    try:
        pendientes(est, ahora.date())
    except (OSError, ValueError) as e:
        errores.append(f"DOF: {e}")
    est |= {"revisado": ahora.isoformat(timespec="minutes"), "leyes": dict(sorted(leyes.items())), "errores": errores}
    escribe(ESTADO, est)
    print(f"{cuenta['iguales']} sin cambios, {cuenta['actualizadas']} actualizadas, {len(est['por_revisar'])} por revisar, "
          f"{len(est['decretos'])} decretos del DOF que la Cámara aún no refleja, {len(errores)} errores")
    for k in nuevas_rev:
        print("POR REVISAR", k, "|", "; ".join(est["por_revisar"][k]["motivos"]))
    for e in errores:
        print("ERROR", e)
    raise SystemExit(1 if errores or nuevas_rev else 0)


if __name__ == "__main__":
    main()
