import Datos

/-! El núcleo de Lean calcula aquí las comprobaciones sobre los nodos. -/

namespace Auditoria
theorem nodos_ordenados : nodos.ordenado Nodo.id 0 tope = true := by decide +kernel
theorem nodos_revisados : nodos.todos (nodoBien nodos) = true := by decide +kernel
end Auditoria
