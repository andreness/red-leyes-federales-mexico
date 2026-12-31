import Datos

/-! Archivo generado por scripts/e4_lean.py. El núcleo de Lean vuelve a contar cada clase. -/

namespace Auditoria
theorem cuenta_nodos : nodos.cuenta (fun _ => true) = 8103 := by decide +kernel
theorem cuentas :
    total nodos remisiones .valida = 1841 ∧
    total nodos remisiones .derogada = 15 ∧
    total nodos remisiones .inexistente = 8 ∧
    total nodos remisiones .ambigua = 20 ∧
    total nodos remisiones .fuera = 265 ∧
    remisiones.cuenta (fun _ => true) = 2149 := by decide +kernel
end Auditoria
