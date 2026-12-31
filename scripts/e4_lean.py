"""Etapa 4: compila las pruebas de Lean 4 (sin Mathlib) y guarda el resultado.

  python -I scripts/e4_lean.py            compila todo y escribe datos/reporte_lean.json
  python -I scripts/e4_lean.py --alterar  con todo ya compilado, altera copias de los datos, una falla
                                          cada vez, y exige que Lean rechace cada copia
"""
import collections
import concurrent.futures as cf
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
LEAN = RAIZ / "lean"
TRABAJADORES = 3  # cada proceso de Lean ocupa mucha memoria; con 5 tardaba más
CLASES = {"válida": "valida", "derogada": "derogada", "inexistente": "inexistente", "ambigua": "ambigua", "fuera del alcance": "fuera"}
# las dos formas en que Lean dice que una comprobación dio falso
FALSO = ("(kernel) application type mismatch\n  id (Eq.refl true)", "Tactic `decide` proved that the proposition")
PRUEBAS = ("PruebaNodos", "PruebaRemisiones", "Cuentas")


def ejecutable():
    p = shutil.which("lean")
    if p and Path(p).stat().st_size:
        return p
    base = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/WinGet/Packages"
    hallados = sorted(base.glob("Lean.Lean_*/lean-*/bin/lean.exe"))
    if not hallados:
        raise SystemExit("No encuentro Lean 4. Instálalo con: winget install Lean.Lean")
    return str(hallados[-1])


def compila(exe, modulo, carpeta, salida, fuente=None):
    """Compila un módulo leyendo carpeta/datos. -> (bien, mensajes, segundos)"""
    t = time.time()
    env = {**os.environ, "LEAN_PATH": os.pathsep.join(dict.fromkeys([str(salida), str(LEAN / "build")]))}
    r = subprocess.run([exe, "-o", str(salida / f"{modulo}.olean"), str((fuente or LEAN) / f"{modulo}.lean")],
                       cwd=carpeta, env=env, capture_output=True, text=True, encoding="utf-8", timeout=600)
    return r.returncode == 0, (r.stdout + r.stderr).strip(), round(time.time() - t, 1)


def cuentas(carpeta):
    """Python propone los totales; el núcleo de Lean los vuelve a contar."""
    cl = json.loads((carpeta / "datos/clasificacion.json").read_text("utf-8"))
    n = collections.Counter(cl.values())
    nodos = len(json.loads((carpeta / "datos/nodos.json").read_text("utf-8"))["nodos"])
    filas = " ∧\n    ".join(f"total nodos remisiones .{b} = {n[a]}" for a, b in CLASES.items())
    return n, nodos, f"""import Datos

/-! Archivo generado por scripts/e4_lean.py. El núcleo de Lean vuelve a contar cada clase. -/

namespace Auditoria
theorem cuenta_nodos : nodos.cuenta (fun _ => true) = {nodos} := by decide +kernel
theorem cuentas :
    {filas} ∧
    remisiones.cuenta (fun _ => true) = {len(cl)} := by decide +kernel
end Auditoria
"""


def alteraciones():
    """(nombre, módulo que debe fallar, función que altera los datos)"""
    def rem(R, cond):
        return next(r for r in R if cond(r))

    unico = lambda r: r["situacion"] == "destino_unico"

    def repetido(N, R): N[500]["id"] = N[400]["id"]
    def huerfano(N, R): N[500]["padre"] = "CPEUM.noexiste"
    def letra(N, R):
        r = rem(R, unico)
        r["fragmento"] = r["fragmento"][:-1] + "#"
    def posicion(N, R): rem(R, unico)["ini"] += 1
    def destino(N, R): rem(R, unico)["candidatos"] = ["CPEUM.art999"]
    def falso_inexistente(N, R): rem(R, lambda r: r["situacion"] == "sin_destino")["id_buscado"] = "CPEUM.art1"
    def texto(N, R):
        o = rem(R, unico)["origen"]
        n = next(n for n in N if n["id"] == o)
        n["texto"] = "x" + n["texto"]
    def derogar(N, R):
        d = rem(R, unico)["candidatos"][0]
        next(n for n in N if n["id"] == d)["derogado"] = True
    def quitar(N, R): R.pop(700)
    return [("dos nodos con el mismo identificador", "PruebaNodos", repetido), ("nodo dentro de otro que no existe", "PruebaNodos", huerfano),
            ("una letra cambiada en un fragmento", "PruebaRemisiones", letra), ("posición corrida una letra", "PruebaRemisiones", posicion),
            ("destino que no existe", "PruebaRemisiones", destino), ("«inexistente» que sí existe", "PruebaRemisiones", falso_inexistente),
            ("una letra de más en el texto de origen", "PruebaRemisiones", texto), ("un destino marcado como derogado", "Cuentas", derogar),
            ("una remisión borrada", "Cuentas", quitar)]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    exe, build = ejecutable(), LEAN / "build"
    build.mkdir(exist_ok=True)
    reporte = RAIZ / "datos/reporte_lean.json"
    if "--alterar" in sys.argv:
        if not (build / "Auditoria.olean").exists() or not reporte.exists():
            raise SystemExit("primero ejecuta scripts/e4_lean.py sin opciones")
        resto = sys.argv[sys.argv.index("--alterar") + 1:]
        if resto:                                                   # --alterar 0/2: una parte, sin escribir el reporte
            alterar(exe, tuple(map(int, resto[0].split("/"))))
            return
        informe = json.loads(reporte.read_text("utf-8"))
        informe["alteraciones"] = alterar(exe)
        reporte.write_text(json.dumps(informe, ensure_ascii=False, indent=1) + "\n", "utf-8")
        return
    for v in build.glob("*.olean"):
        v.unlink()
    version = subprocess.run([exe, "--version"], capture_output=True, text=True, encoding="utf-8").stdout.strip()
    print(version)
    pasos = {}

    def anota(m, r):
        pasos[m] = {"bien": r[0], "segundos": r[2], "mensajes": r[1]}
        print(f"  {m}: {'bien' if r[0] else 'FALLA'} ({r[2]} s)", flush=True)
        if not r[0]:
            print(r[1][:1500])
            raise SystemExit(1)

    for m in ("General", "Carga", "Datos"):
        anota(m, compila(exe, m, RAIZ, build))
    n, nodos, lean = cuentas(RAIZ)
    (LEAN / "Cuentas.lean").write_text(lean, "utf-8")
    with cf.ThreadPoolExecutor(2) as ex:
        for m, r in zip(PRUEBAS, ex.map(lambda m: compila(exe, m, RAIZ, build), PRUEBAS)):
            anota(m, r)
    r = compila(exe, "Auditoria", RAIZ, build)
    anota("Auditoria", r)
    print(r[1])
    if "sorry" in r[1].lower() or "ofReduceBool" in r[1] or "trustCompiler" in r[1]:
        raise SystemExit("alguna prueba depende de algo no demostrado")
    print(f"nodos: {nodos};", ", ".join(f"{k}: {n[k]}" for k in CLASES), f"; total: {sum(n.values())}")
    informe = {"lean": version, "nodos": nodos, "clases": {k: n[k] for k in CLASES}, "pasos": pasos}
    reporte.write_text(json.dumps(informe, ensure_ascii=False, indent=1) + "\n", "utf-8")


def alterar(exe, parte=None):
    """parte = (k, n): solo los casos k, k+n, k+2n..., para repartir la prueba en procesos simultáneos."""
    N0, R0 = ((RAIZ / f"datos/{x}.json").read_text("utf-8") for x in ("nodos", "remisiones"))
    casos = [("copia sin alterar (control)", None, lambda N, R: None)] + alteraciones()
    if parte:
        casos = casos[parte[0]::parte[1]]

    def caso(c):
        nombre, debe, f = c
        N, R = json.loads(N0), json.loads(R0)
        f(N["nodos"], R["remisiones"])
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
            t = Path(t)
            (t / "datos").mkdir()
            (t / "build").mkdir()
            for m in ("Datos", *PRUEBAS):
                shutil.copy(LEAN / f"{m}.lean", t)
            (t / "datos/nodos.json").write_text(json.dumps(N, ensure_ascii=False), "utf-8")
            (t / "datos/remisiones.json").write_text(json.dumps(R, ensure_ascii=False), "utf-8")
            r = compila(exe, "Datos", t, t / "build", t)
            if not r[0]:
                return nombre, debe, ["Datos"], r[1][:300]
            fallan, msj = [], ""
            for m in PRUEBAS if debe is None else (debe,):
                r = compila(exe, m, t, t / "build", t)                 # contra los totales verdaderos
                if not r[0]:
                    fallan.append(m)
                    msj = r[1][:300]
            return nombre, debe, fallan, msj

    out, mal = [], 0
    with cf.ThreadPoolExecutor(TRABAJADORES) as ex:
        for nombre, debe, fallan, msj in ex.map(caso, casos):
            bien = fallan == ([debe] if debe else []) and (not debe or any(x in msj for x in FALSO))
            mal += not bien
            print(f"  {nombre}: {'Lean la rechaza' if fallan else 'Lean la acepta'}{'' if bien else '  <- NO ERA LO ESPERADO: ' + msj}", flush=True)
            out.append({"caso": nombre, "falla": fallan, "esperado": bien, "mensaje": msj})
    if mal:
        raise SystemExit("la prueba con copias alteradas no salió como se esperaba")
    return out


if __name__ == "__main__":
    main()
