import Datos

/-! El núcleo de Lean calcula aquí las comprobaciones sobre las remisiones. -/

namespace Auditoria
theorem remisiones_ordenadas : remisiones.ordenado Remision.id 0 tope = true := by decide +kernel
theorem remisiones_revisadas : remisiones.todos (remisionBien nodos) = true := by decide +kernel
end Auditoria
