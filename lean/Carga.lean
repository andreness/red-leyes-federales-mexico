import Lean.Data.Json
import Lean.Elab.Command
import General

namespace Auditoria

/-! Carga de los JSON

Lean lee aquí los mismos archivos que escribió Python. Este paso no forma parte
de la prueba: se confía en él. Usa la misma función `cod` de arriba. -/

section Carga
open Lean Meta Elab Command

def deTexto (s : String) : Nat := cod (s.toList.map Char.toNat)

def armar (a : Array Expr) (tipo : Expr) (i j : Nat) : Nat → Expr
  | 0 => mkApp (mkConst ``Arbol.vacio) tipo
  | pasos + 1 =>
    if i ≥ j then mkApp (mkConst ``Arbol.vacio) tipo else
      let m := (i + j) / 2
      mkApp4 (mkConst ``Arbol.nodo) tipo (armar a tipo i m pasos) a[m]! (armar a tipo (m + 1) j pasos)

def armarV {α} [Inhabited α] (a : Array α) (i j : Nat) : Nat → Arbol α
  | 0 => .vacio
  | pasos + 1 => if i ≥ j then .vacio else
      let m := (i + j) / 2
      .nodo (armarV a i m pasos) a[m]! (armarV a (m + 1) j pasos)

deriving instance Inhabited for Nodo, Remision

def exprBool (b : Bool) : Expr := mkConst (if b then ``Bool.true else ``Bool.false)
def exprNodo (n : Nodo) : Expr :=
  mkAppN (mkConst ``Nodo.mk) #[mkRawNatLit n.id, mkRawNatLit n.padre, exprBool n.derogado, mkRawNatLit n.largo, mkRawNatLit n.texto]
def exprRem (r : Remision) : Expr :=
  let nat := mkConst ``Nat
  let ds := r.destinos.foldr (fun d e => mkApp3 (mkConst ``List.cons [Level.zero]) nat (mkRawNatLit d) e) (mkApp (mkConst ``List.nil [Level.zero]) nat)
  mkAppN (mkConst ``Remision.mk) #[mkRawNatLit r.id, mkRawNatLit r.origen, mkRawNatLit r.ini, mkRawNatLit r.largo,
    mkRawNatLit r.fragmento, exprBool r.fuera, ds, mkRawNatLit r.buscado]

def leeNodo (j : Json) : Except String Nodo := do
  let t := (j.getObjValAs? String "texto").toOption.getD ""
  return { id := deTexto (← j.getObjValAs? String "id"), padre := deTexto ((← j.getObjValAs? (Option String) "padre").getD ""),
           derogado := ← j.getObjValAs? Bool "derogado", largo := t.length, texto := deTexto t }

def leeRem (j : Json) : Except String Remision := do
  let f ← j.getObjValAs? String "fragmento"
  return { id := deTexto (← j.getObjValAs? String "id"), origen := deTexto (← j.getObjValAs? String "origen"),
           ini := ← j.getObjValAs? Nat "ini", largo := f.length, fragmento := deTexto f,
           fuera := (← j.getObjValAs? String "situacion") == "fuera_del_alcance",
           destinos := (← j.getObjValAs? (List String) "candidatos").map deTexto,
           buscado := deTexto ((← j.getObjValAs? (Option String) "id_buscado").getD "") }

def nombreClase : Clase → String
  | .valida => "válida" | .derogada => "derogada" | .inexistente => "inexistente" | .ambigua => "ambigua" | .fuera => "fuera del alcance"

/-- Lee `datos/`, define `nodos` y `remisiones`, y escribe `datos/clasificacion.json`. -/
elab "cargar_datos" : command => do
  let lee (ruta clave : String) : CommandElabM (Array Json) := do
    let .ok j := Json.parse (← IO.FS.readFile ruta) | throwError "JSON inválido: {ruta}"
    let .ok a := j.getObjValAs? (Array Json) clave | throwError "falta {clave} en {ruta}"
    return a
  let define_ (nombre : Name) (tipo : Expr) (a : Array Expr) : CommandElabM Unit :=
    liftCoreM <| addDecl <| .defnDecl {
      name := nombre, levelParams := [], type := mkApp (mkConst ``Arbol) tipo, value := armar a tipo 0 a.size 40, hints := .abbrev, safety := .safe }
  let jn ← lee "datos/nodos.json" "nodos"
  let jr ← lee "datos/remisiones.json" "remisiones"
  let .ok ns := jn.mapM leeNodo | throwError "nodo con campos inesperados"
  let .ok rs := jr.mapM leeRem | throwError "remisión con campos inesperados"
  let ns := ns.qsort (fun a b => a.id < b.id)
  let orden := (jr.zip rs).qsort (fun a b => a.2.id < b.2.id)
  define_ `Auditoria.nodos (mkConst ``Nodo) (ns.map exprNodo)
  define_ `Auditoria.remisiones (mkConst ``Remision) (orden.map (exprRem ·.2))
  let arbol := armarV ns 0 ns.size 40
  let sal := (jr.zip rs).map fun (j, r) =>
    ((j.getObjValAs? String "id").toOption.getD "", Json.str (nombreClase (clasifica arbol r)))
  IO.FS.writeFile "datos/clasificacion.json" ((Json.mkObj sal.toList).pretty ++ "\n")
  logInfo m!"Leídos: {ns.size} nodos y {rs.size} remisiones"

end Carga

end Auditoria
