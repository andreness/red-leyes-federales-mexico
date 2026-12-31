"""Red de leyes, paso 6: audita la red con Lean 4 y guarda el resultado en datos/red/reporte_lean.json.

  python -I scripts/r6_lean.py            compila el índice y los lotes (varios a la vez)
  python -I scripts/r6_lean.py --alterar  altera copias de los datos y exige que Lean rechace cada una
"""
import collections
import concurrent.futures as cf
import hashlib
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e4_lean import FALSO, LEAN, RAIZ, compila, ejecutable  # noqa: E402

RED, BUILD = RAIZ / "datos/red", LEAN / "build"
POR_LOTE, POR_PIEZA, PROF, TRABAJADORES = 2400, 300, 5, 2           # Lean libera memoria al cerrar cada teorema: piezas chicas
CLASES = ("valida", "derogada", "inexistente", "ambigua", "fuera")
AXIOMAS = {"propext", "Classical.choice", "Quot.sound"}


def clase(der, r):
    if r["situacion"] == "fuera_del_alcance":
        return "fuera"
    if not r["candidatos"]:
        return "inexistente"
    d = r["candidatos"][0]
    return "derogada" if der[d] or der[d.partition(".art")[0]] else "valida"


def fuente_lote(k, piezas):
    """piezas: [(nombre, a, b, cuentas, rojas)]; cada una es un teorema aparte."""
    out = ["import RedIndice", f"\n/-! Archivo generado por scripts/r6_lean.py. El núcleo de Lean comprueba y vuelve a contar el lote {k}. -/\n", "set_option Elab.async false\n"]
    out += [f'cargar_lote "datos/red/lean/p{q}.json" parrafos{q} citas{q}' for q, *_ in piezas]
    out.append("\nnamespace Auditoria")
    for q, a, b, n, rojas in piezas:
        filas = " ∧ ".join(f"totalCitas citas{q} .{c} = {n[c]}" for c in CLASES)
        out.append(f"""theorem lote{q} : LoteBien indice parrafos{q} citas{q} {a} {b} := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta{q} : {filas} ∧
    totalRojas citas{q} = {rojas} ∧ citas{q}.cuenta (fun _ => true) = {b - a - 1} := by decide +kernel""")
    return "\n".join(out) + "\nend Auditoria\n"


def fuente_indice():
    def une(prof, k):
        return f"rama{k}_bien" if prof == 0 else f"(Arbol.une {une(prof - 1, 2 * k)} eje{prof}_{k}_bien {une(prof - 1, 2 * k + 1)})"
    ejes = [(p, k) for p in range(1, PROF + 1) for k in range(2 ** (PROF - p))]
    return ("""import RedCarga

/-! Archivo generado por scripts/r6_lean.py: todas las leyes y sus artículos. -/

set_option Elab.async false
""" + f'cargar_indice "datos/red/lean/indice.json" {PROF}\n' + """
namespace Auditoria
theorem indice_ordenado : indice.ordenado Nodo.id 0 tope = true := by decide +kernel
""" + "\n".join([f"theorem rama{k}_bien : rama{k}.todos (nodoBien indice) = true := by decide +kernel" for k in range(2 ** PROF)]
                + [f"theorem eje{p}_{k}_bien : nodoBien indice eje{p}_{k} = true := by decide +kernel" for p, k in ejes])
            + f"\ntheorem indice_revisado : indice.todos (nodoBien indice) = true := {une(PROF, 0)}\nend Auditoria\n")


def final(K, P, tot, rojas, total):
    ks = range(1, P + 1)
    pares = ",\n  ".join(f"(parrafos{k}, citas{k})" for k in ks)
    # una sola demostración une las piezas; los teoremas se siguen de ella
    une = "fun _ h => nomatch h"
    for k in reversed(ks):
        une = f"List.forall_mem_cons.mpr ⟨⟨_, _, lote{k}⟩,\n  {une}"
    suma = lambda f: f"(lotes.map (fun l => {f})).sum"
    filas = " ∧\n    ".join([f"{suma(f'totalCitas l.2 .{c}')} = {tot[c]}" for c in CLASES]
                            + [f"{suma('totalRojas l.2')} = {rojas}", f"{suma('l.2.cuenta (fun _ => true)')} = {total}"])
    return "\n".join(f"import RedLote{k}" for k in range(1, K + 1)) + f"""

/-!
Archivo generado por scripts/r6_lean.py. Resultado final para toda la red de leyes.
`#print axioms` muestra al compilar de qué depende cada teorema.
-/

set_option maxRecDepth 20000

namespace Auditoria

/-- Todas las piezas: párrafos que citan y citas. -/
noncomputable def lotes : List (Nodos × Citas) := [
  {pares}]

theorem lotes_bien : ∀ l ∈ lotes, ∃ a b, LoteBien indice l.1 l.2 a b :=
  {une}{"⟩" * P}

/-- No hay dos leyes ni dos artículos con el mismo identificador. -/
theorem red_ids_unicos : (indice.lista.map Nodo.id).Nodup := Arbol.sin_repetir indice_ordenado

/-- Todo artículo pertenece a una ley de la lista. -/
theorem red_padres : ∀ n ∈ indice.lista, n.padre = 0 ∨ ∃ p ∈ indice.lista, p.id = n.padre := padres_existen' indice_revisado

/-- Cada cita aparece letra por letra en el párrafo anotado, y ese párrafo es de un artículo de la lista. -/
theorem red_literales : ∀ l ∈ lotes, ∀ c ∈ l.2.lista, ∃ n ∈ l.1.lista, n.id = c.rem.origen ∧ (∃ p ∈ indice.lista, p.id = n.padre) ∧
    ∀ t f : List Nat, (∀ x ∈ t, x < B) → (∀ x ∈ f, x < B) → cod t = n.texto → t.length = n.largo →
      cod f = c.rem.fragmento → f.length = c.rem.largo → Literal t f c.rem.ini :=
  fun l h => let ⟨_, _, L⟩ := lotes_bien l h; L.literales

/-- Todo destino anotado existe. -/
theorem red_destinos : ∀ l ∈ lotes, ∀ c ∈ l.2.lista, ∀ d ∈ c.rem.destinos, ∃ n ∈ indice.lista, n.id = d :=
  fun l h => let ⟨_, _, L⟩ := lotes_bien l h; L.destinos

/-- El resultado de cada cita es el que se calcula con las definiciones. -/
theorem red_clases : ∀ l ∈ lotes, ∀ c ∈ l.2.lista, clasifica indice c.rem = c.clase :=
  fun l h => let ⟨_, _, L⟩ := lotes_bien l h; L.clases

/-- Todo problema «comprobado» apunta a algo derogado o a algo que no está en la lista. -/
theorem red_rojas : ∀ l ∈ lotes, ∀ c ∈ l.2.lista, c.roja = true →
    (∃ d, c.rem.destinos = [d] ∧ derogadoEn indice 12 d = true) ∨
    (c.rem.destinos = [] ∧ ∀ n ∈ indice.lista, n.id ≠ c.rem.buscado) :=
  fun l h => let ⟨_, _, L⟩ := lotes_bien l h; L.rojas indice_ordenado

/-- Los totales que muestra el mapa. -/
theorem red_cuentas :
    {filas} := by decide +kernel

{chr(10).join("#print axioms red_" + t for t in ("ids_unicos", "padres", "literales", "destinos", "clases", "rojas", "cuentas"))}

end Auditoria
"""


def datos():
    d = json.loads((RED / "nodos.json").read_text("utf-8"))
    rem = json.loads((RED / "remisiones.json").read_text("utf-8"))
    return d["nodos"], {p["id"]: p for p in d["parrafos"]}, rem


def lote_json(parr, der, rs, n0):
    ids = dict.fromkeys(r["origen"] for r in rs)
    return {"parrafos": [parr[i] for i in ids],
            "citas": [{"n": n0 + i, "o": r["origen"], "i": r["ini"], "f": r["fragmento"], "x": r["situacion"] == "fuera_del_alcance", "d": r["candidatos"],
                       "b": r["id_buscado"] or "", "r": r["prueba"] == "comprobado", "k": clase(der, r)} for i, r in enumerate(rs)]}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    exe, t0 = ejecutable(), time.time()
    antes = {n: hashlib.sha256((RED / n).read_bytes()).hexdigest() for n in ("nodos.json", "remisiones.json")}
    nodos, parr, rem = datos()
    if "--alterar" in sys.argv:
        return alterar(exe, nodos, parr, rem)
    der = {n["id"]: n["derogado"] for n in nodos}
    sal = RED / "lean"
    sal.mkdir(exist_ok=True)
    for v in [*sal.glob("lote*.json"), *sal.glob("p*.json"), *LEAN.glob("RedLote*.lean"), *BUILD.glob("RedLote*.olean")]:
        v.unlink()                                                    # solo archivos que este programa genera
    (sal / "indice.json").write_text(json.dumps({"nodos": nodos}, ensure_ascii=False), "utf-8")
    (LEAN / "RedIndice.lean").write_text(fuente_indice(), "utf-8")
    lotes = [rem[i:i + POR_LOTE] for i in range(0, len(rem), POR_LOTE)]
    tot, rojas, n0 = collections.Counter(), 0, 1
    q = 0
    for k, grupo in enumerate(lotes, 1):
        piezas = []
        for i in range(0, len(grupo), POR_PIEZA):
            rs, q = grupo[i:i + POR_PIEZA], q + 1
            c = collections.Counter(clase(der, r) for r in rs)
            rj = sum(r["prueba"] == "comprobado" for r in rs)
            (sal / f"p{q}.json").write_text(json.dumps(lote_json(parr, der, rs, n0), ensure_ascii=False), "utf-8")
            piezas.append((q, n0 - 1, n0 + len(rs), c, rj))
            tot += c; rojas += rj; n0 += len(rs)
        (LEAN / f"RedLote{k}.lean").write_text(fuente_lote(k, piezas), "utf-8")
    (LEAN / "RedAuditoria.lean").write_text(final(len(lotes), q, tot, rojas, len(rem)), "utf-8")
    pasos = {}

    def anota(m, r):
        pasos[m] = {"bien": r[0], "segundos": r[2], "mensajes": r[1]}
        print(f"  {m}: {'bien' if r[0] else 'FALLA'} ({r[2]} s) {r[1][-110:] if m.startswith('RedLote') or not r[0] else ''}", flush=True)
        if not r[0]:
            print(r[1][:2500])
            raise SystemExit(1)

    if not (BUILD / "Carga.olean").exists():
        raise SystemExit("primero ejecuta scripts/e4_lean.py")
    for m in ("RedGeneral", "RedCarga", "RedIndice"):
        anota(m, compila(exe, m, RAIZ, BUILD))
    mods = [f"RedLote{k}" for k in range(1, len(lotes) + 1)]
    with cf.ThreadPoolExecutor(TRABAJADORES) as ex:
        for m, r in zip(mods, ex.map(lambda m: compila(exe, m, RAIZ, BUILD), mods)):
            anota(m, r)
    r = compila(exe, "RedAuditoria", RAIZ, BUILD)
    anota("RedAuditoria", r)
    print(r[1])
    usados = {a.strip() for l in r[1].splitlines() if "axioms: [" in l for a in l.split("[")[1].rstrip("]").split(",")}
    if usados - AXIOMAS:
        raise SystemExit(f"alguna prueba depende de algo no demostrado: {usados - AXIOMAS}")
    inf = {"huellas": antes, "nodos": len(nodos), "parrafos": len(parr), "remisiones": len(rem), "clases": tot, "comprobados": rojas, "lotes": len(lotes), "axiomas": sorted(usados), "pasos": pasos}
    (RED / "reporte_lean.json").write_text(json.dumps(inf, ensure_ascii=False, indent=1), "utf-8")
    print(dict(tot), "comprobados:", rojas, f"total {time.time() - t0:.0f} s")


def alterar(exe, nodos, parr, rem):
    """Un lote pequeño, una falla cada vez; la copia sin alterar debe pasar."""
    der = {n["id"]: n["derogado"] for n in nodos}
    base = [r for r in rem if r["prueba"] == "comprobado"][:60] + [r for r in rem if r["situacion"] == "destino_unico" and r["prueba"] is None][:200] + [r for r in rem if r["id_buscado"]][:40]
    cta = collections.Counter(clase(der, r) for r in base)
    rj = sum(r["prueba"] == "comprobado" for r in base)
    prueba = fuente_lote(1, [(1, 0, len(base) + 1, cta, rj)])

    buena = lambda L: next(c for c in L["citas"] if c["d"] and not c["r"])
    def letra(L): c = buena(L); c["f"] = c["f"][:-1] + "#"
    def corrida(L): buena(L)["i"] += 1
    def destino(L): buena(L)["d"] = ["LFT.art99999"]
    def existe(L): next(c for c in L["citas"] if c["b"])["b"] = "LFT.art1"
    def falsa(L): buena(L)["r"] = True
    def texto(L): c = buena(L); p = next(p for p in L["parrafos"] if p["id"] == c["o"]); p["texto"] = "x" + p["texto"]
    def huerfano(L): L["parrafos"][0]["padre"] = "LEY.INVENTADA"
    def borrada(L): L["citas"].pop(100)
    def callada(L): next(c for c in L["citas"] if c["r"])["r"] = False
    casos = [("copia sin alterar (control)", None), ("una letra cambiada en una cita", letra), ("una cita corrida una letra", corrida), ("un destino que no existe", destino),
             ("un «inexistente» que sí existe", existe), ("un artículo vigente marcado como problema comprobado", falsa), ("una letra de más en el párrafo", texto),
             ("un párrafo de una ley inventada", huerfano), ("una cita borrada", borrada), ("un problema comprobado que se oculta", callada)]

    def caso(c):
        nombre, f = c
        L = json.loads(json.dumps(lote_json(parr, der, base, 1)))
        if f:
            f(L)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
            t = Path(t)
            (t / "datos/red/lean").mkdir(parents=True); (t / "build").mkdir()
            (t / "datos/red/lean/p1.json").write_text(json.dumps(L, ensure_ascii=False), "utf-8")
            (t / "RedLote1.lean").write_text(prueba, "utf-8")
            r = compila(exe, "RedLote1", t, t / "build", t)
            return nombre, f is None, r[0], r[1][:400]

    out, mal = [], 0
    with cf.ThreadPoolExecutor(TRABAJADORES) as ex:
        for nombre, control, paso, msj in ex.map(caso, casos):
            bien = paso == control and (control or any(x in msj for x in FALSO) or "is false" in msj)
            mal += not bien
            print(f"  {nombre}: {'Lean la acepta' if paso else 'Lean la rechaza'}{'' if bien else '  <- NO ERA LO ESPERADO: ' + msj}", flush=True)
            out.append({"caso": nombre, "aceptada": paso, "esperado": bien})
    if mal:
        raise SystemExit("la prueba con copias alteradas no salió como se esperaba")
    (RED / "reporte_alteraciones.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")


if __name__ == "__main__":
    main()
