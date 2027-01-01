"""Crea la base por primera vez.  python base/sembrar.py CARPETA_PDF_HOY  CARPETA_PDF_ANTERIOR  FECHA_ANTERIOR

Compara la copia oficial de una fecha pasada (la compilación LEYFED que ofrece la Cámara) con la de hoy,
para que el historial empiece en esa fecha. Cada carpeta contiene CLAVE.pdf. Solo se usó una vez, el 31 de diciembre de 2026,
con la compilación del 3 de marzo de 2026. Las leyes que no están en la carpeta anterior se registran como nuevas.
"""
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import actualizar as ac
import leer


def una(t):
    k, hoy, antes = t
    a = leer.lee(antes, k) if antes.exists() else None
    return k, leer.lee(hoy, k), a, hashlib.sha256(hoy.read_bytes()).hexdigest()


def main():
    hoy, antes, fecha = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    if ac.ESTADO.exists():
        raise SystemExit("La base ya existe: usa actualizar.py")
    cat = {c["id"]: c for c in ac.r1.catalogo(ac.pide(ac.r1.BASE + "index.htm")[0].decode("cp1252", "replace"))}
    est, dia = {"revisado": None, "historial_desde": fecha, "dof_hasta": fecha, "decretos": [], "por_revisar": {}, "errores": [], "leyes": {}}, str(dt.datetime.now(ac.ZoneInfo("America/Mexico_City")).date())
    with cf.ProcessPoolExecutor() as ex:
        for k, b, a, h in ex.map(una, [(k, hoy / f"{k}.pdf", antes / f"{k}.pdf") for k in cat]):
            b["nombre"] = cat[k]["nombre"]
            dif = ac.compara(a, b) if a else []
            if por := ac.motivos(a, b, dif):
                print("revisar:", k, "; ".join(por))
            if a is None or dif or a["reforma"] != b["reforma"]:
                ac.registra(a, b, dif, dia, desde=fecha)
            ac.escribe_ley(b)
            est["leyes"][k] = {"nombre": b["nombre"], "ficha": cat[k]["ficha"], "url": ac.r1.BASE + cat[k]["pdf"], "vigente": True, "abrogada": cat[k]["abrogada"], "sha256": h, **ac.resumen(b)}
    ac.escribe(ac.ESTADO, est)
    print(len(est["leyes"]), "leyes")


if __name__ == "__main__":
    main()
