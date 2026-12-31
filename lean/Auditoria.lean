import PruebaNodos
import PruebaRemisiones
import Cuentas

/-!
Resultado final: los teoremas generales aplicados a los datos leídos.
`#print axioms` muestra al compilar de qué depende cada uno.
-/

namespace Auditoria

/-- No hay dos nodos con el mismo identificador. -/
theorem ids_unicos : (nodos.lista.map Nodo.id).Nodup := Arbol.sin_repetir nodos_ordenados

/-- No hay dos remisiones con el mismo identificador. -/
theorem ids_remision_unicos : (remisiones.lista.map Remision.id).Nodup := Arbol.sin_repetir remisiones_ordenadas

/-- Todo nodo que no es raíz está dentro de otro que existe. -/
theorem padres_existen : ∀ n ∈ nodos.lista, n.padre = 0 ∨ ∃ p ∈ nodos.lista, p.id = n.padre :=
  padres_existen' nodos_revisados

/-- Cada fragmento aparece letra por letra en su origen, en la posición anotada. -/
theorem fragmentos_literales : ∀ r ∈ remisiones.lista, ∃ n ∈ nodos.lista, n.id = r.origen ∧
    ∀ t f : List Nat, (∀ c ∈ t, c < B) → (∀ c ∈ f, c < B) → cod t = n.texto → t.length = n.largo →
      cod f = r.fragmento → f.length = r.largo → Literal t f r.ini :=
  fragmentos_literales' remisiones_revisadas

/-- Todos los destinos anotados existen. -/
theorem destinos_existen : ∀ r ∈ remisiones.lista, ∀ d ∈ r.destinos, ∃ n ∈ nodos.lista, n.id = d :=
  destinos_existen' remisiones_revisadas

/-- En las «inexistentes», el identificador buscado no es el de ningún nodo. -/
theorem inexistentes_no_estan : ∀ r ∈ remisiones.lista, clasifica nodos r = .inexistente →
    r.buscado ≠ 0 ∧ ∀ n ∈ nodos.lista, n.id ≠ r.buscado :=
  inexistentes_no_estan' nodos_ordenados remisiones_revisadas

/-- Las «válidas» tienen un solo destino, que existe y no está derogado, ni lo está lo que lo contiene. -/
theorem validas : ∀ r ∈ remisiones.lista, clasifica nodos r = .valida →
    r.fuera = false ∧ ∃ d, r.destinos = [d] ∧ (∃ n ∈ nodos.lista, n.id = d) ∧ derogadoEn nodos 12 d = false :=
  validas' remisiones_revisadas

#print axioms ids_unicos
#print axioms ids_remision_unicos
#print axioms padres_existen
#print axioms fragmentos_literales
#print axioms destinos_existen
#print axioms inexistentes_no_estan
#print axioms validas
#print axioms cuenta_nodos
#print axioms cuentas

end Auditoria
