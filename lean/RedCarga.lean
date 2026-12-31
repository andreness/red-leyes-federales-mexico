import Carga
import RedGeneral

namespace Auditoria
section
open Lean Meta Elab Command

def leeLista (ruta clave : String) : CommandElabM (Array Json) := do
  let .ok j := Json.parse (← IO.FS.readFile ruta) | throwError "JSON inválido: {ruta}"
  let .ok a := j.getObjValAs? (Array Json) clave | throwError "falta {clave} en {ruta}"
  return a

def defineArbol (nombre : Name) (tipo : Expr) (a : Array Expr) : CommandElabM Unit :=
  liftCoreM <| addDecl <| .defnDecl {
    name := nombre, levelParams := [], type := mkApp (mkConst ``Arbol) tipo, value := armar a tipo 0 a.size 40, hints := .abbrev, safety := .safe }

def leeCita (j : Json) : Except String Cita := do
  let f ← j.getObjValAs? String "f"
  return { rem := { id := ← j.getObjValAs? Nat "n", origen := deTexto (← j.getObjValAs? String "o"), ini := ← j.getObjValAs? Nat "i",
                    largo := f.length, fragmento := deTexto f, fuera := ← j.getObjValAs? Bool "x",
                    destinos := (← j.getObjValAs? (List String) "d").map deTexto, buscado := deTexto (← j.getObjValAs? String "b") },
           roja := ← j.getObjValAs? Bool "r",
           clase := ← match ← j.getObjValAs? String "k" with
             | "valida" => .ok .valida | "derogada" => .ok .derogada | "inexistente" => .ok .inexistente
             | "ambigua" => .ok .ambigua | "fuera" => .ok .fuera | c => .error s!"clase desconocida: {c}" }

def exprClase : Clase → Expr
  | .valida => mkConst ``Clase.valida | .derogada => mkConst ``Clase.derogada | .inexistente => mkConst ``Clase.inexistente
  | .ambigua => mkConst ``Clase.ambigua | .fuera => mkConst ``Clase.fuera

/-- Como `armar`, pero cada rama a la profundidad `prof` se guarda con nombre propio, para revisarla aparte. -/
partial def armarRamas (a : Array Expr) (tipo : Expr) (i j prof k : Nat) : CommandElabM Expr := do
  if prof == 0 then
    let nombre := `Auditoria ++ Name.mkSimple s!"rama{k}"
    liftCoreM <| addDecl <| .defnDecl { name := nombre, levelParams := [], type := mkApp (mkConst ``Arbol) tipo, value := armar a tipo i j 40, hints := .abbrev, safety := .safe }
    return mkConst nombre
  let m := (i + j) / 2
  let x := `Auditoria ++ Name.mkSimple s!"eje{prof}_{k}"
  liftCoreM <| addDecl <| .defnDecl { name := x, levelParams := [], type := tipo, value := a[m]!, hints := .abbrev, safety := .safe }
  return mkApp4 (mkConst ``Arbol.nodo) tipo (← armarRamas a tipo i m (prof - 1) (2 * k)) (mkConst x) (← armarRamas a tipo (m + 1) j (prof - 1) (2 * k + 1))

/-- Define el índice de leyes y artículos. -/
elab "cargar_indice" ruta:str prof:num : command => do
  let .ok ns := (← leeLista ruta.getString "nodos").mapM leeNodo | throwError "nodo con campos inesperados"
  let ns := ns.qsort (fun a b => a.id < b.id)
  let tipo := mkConst ``Nodo
  let v ← armarRamas (ns.map exprNodo) tipo 0 ns.size prof.getNat 0
  liftCoreM <| addDecl <| .defnDecl { name := `Auditoria.indice, levelParams := [], type := mkApp (mkConst ``Arbol) tipo, value := v, hints := .abbrev, safety := .safe }
  logInfo m!"Índice: {ns.size} nodos"

/-- Define los párrafos y las citas de un lote. -/
elab "cargar_lote" ruta:str t:ident c:ident : command => do
  let .ok ns := (← leeLista ruta.getString "parrafos").mapM leeNodo | throwError "párrafo con campos inesperados"
  let .ok cs := (← leeLista ruta.getString "citas").mapM leeCita | throwError "cita con campos inesperados"
  let ns := ns.qsort (fun a b => a.id < b.id)
  defineArbol (`Auditoria ++ t.getId) (mkConst ``Nodo) (ns.map exprNodo)
  defineArbol (`Auditoria ++ c.getId) (mkConst ``Cita) (cs.map fun c => mkApp3 (mkConst ``Cita.mk) (exprRem c.rem) (exprBool c.roja) (exprClase c.clase))
  logInfo m!"Lote: {ns.size} párrafos y {cs.size} citas"

end
end Auditoria
