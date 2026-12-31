"""Repite todo el proceso con un solo comando:  python ejecutar.py

  --sin-dof       no vuelve a consultar el Diario Oficial (el resto no necesita Internet si los PDF ya están)
  --sin-alterar   omite la prueba en la que Lean debe rechazar copias alteradas (unos 2 minutos)
  --red           rehace solo la red de todas las leyes federales, con los PDF ya descargados (unos 3 minutos)
                  (para bajar otra vez las leyes: python -X utf8 scripts/r1_catalogo.py)

Se detiene en el primer paso que falle y dice cuál fue.
"""
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
PASOS = [
    ("Comprobar las fuentes oficiales y su huella", "e1_fuentes.py"),
    ("Separar las leyes en nodos", "e2_nodos.py"),
    ("Comparar los nodos con una segunda lectura del PDF", "e2_verificar.py"),
    ("Extraer las remisiones", "e3_remisiones.py"),
    ("Buscar destinos omitidos", "e3_completitud.py"),
    ("Leer la historia de lo derogado", "e3_derogaciones.py"),
    ("Verificar con Lean", "e4_lean.py"),
    ("Comprobar los expedientes para abogados", "e6_casos.py"),
    ("Crear el mapa", "e5_mapa.py"),
]

RED = [
    ("Leer dos veces los PDF de las leyes", "r2_texto.py"),
    ("Separar las leyes en artículos", "r3_articulos.py"),
    ("Extraer las citas", "r4_citas.py"),
    ("Unir cada cita con su destino", "r5_red.py"),
    ("Comparar con la auditoría a detalle", "r5_contraste.py"),
    ("Verificar la red con Lean", "r6_lean.py"),
    ("Comprobar que Lean rechaza copias alteradas", "r6_lean.py", "--alterar"),
    ("Crear el mapa de la red", "r7_mapa.py"),
]


def orden(script, *op):
    return [sys.executable, "-X", "utf8", "-I", str(RAIZ / "scripts" / script), *op]


def corre(nombre, script, *op):
    t = time.time()
    r = subprocess.run(orden(script, *op), cwd=RAIZ, capture_output=True, text=True, encoding="utf-8")
    print(f"{'bien ' if r.returncode == 0 else 'FALLA'} {nombre} ({time.time() - t:.0f} s)", flush=True)
    if r.returncode:
        print((r.stdout + r.stderr)[-3000:])
        raise SystemExit(f"Se detuvo en: {nombre} (scripts/{script})")


def huellas():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((RAIZ / "datos").glob("*.json")) if p.name != "reporte_lean.json"}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    malas = set(sys.argv[1:]) - {"--sin-dof", "--sin-alterar", "--red"}
    if malas:
        raise SystemExit(__doc__)
    if "--red" in sys.argv:
        for p in RED:
            if p[1] == "r6_lean.py" and not (RAIZ / "lean/build/Carga.olean").exists():  # copia nueva: falta la base de Lean
                corre(*next(x for x in PASOS if x[1] == "e4_lean.py"))
            if not ("--sin-alterar" in sys.argv and "--alterar" in p):
                corre(*p)
        print("Listo. Abre «Red de leyes» o mapa/red.html.")
        return
    antes, dof = huellas(), None
    corre(*PASOS[0])
    if "--sin-dof" not in sys.argv:                                  # usa la red, no el procesador: va al mismo tiempo que lo demás
        dof = subprocess.Popen(orden("e1_cotejo_dof.py"), cwd=RAIZ, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    try:
        for p in PASOS[1:]:
            corre(*p)
        if not (RAIZ / "revision/muestra.html").exists():             # no se vuelve a sortear: hay una revisión a medias
            corre("Sortear la muestra para revisar a mano", "e3_muestras.py")
        if "--sin-alterar" not in sys.argv:
            corre("Comprobar que Lean rechaza copias alteradas", "e4_lean.py", "--alterar")
    finally:
        if dof:
            salida = dof.communicate()[0]
    if dof:
        print(f"{'bien ' if dof.returncode == 0 else 'FALLA'} Buscar reformas en el Diario Oficial\n{salida[-900:]}")
        if dof.returncode:
            raise SystemExit("Falló la consulta al Diario Oficial; lo demás sí terminó.")
    if antes:
        distintos = [k for k, v in huellas().items() if antes.get(k) != v]
        print("Los datos quedaron iguales a los de la vez anterior." if not distintos else "Cambiaron: " + ", ".join(distintos))
    n = json.loads((RAIZ / "datos/casos.json").read_text("utf-8"))["casos"]
    print(f"Listo. Abre mapa/mapa.html ({len(n)} casos por revisar).")


if __name__ == "__main__":
    main()
