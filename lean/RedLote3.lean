import RedIndice

/-! Archivo generado por scripts/r6_lean.py. El núcleo de Lean comprueba y vuelve a contar el lote 3. -/

set_option Elab.async false

cargar_lote "datos/red/lean/p17.json" parrafos17 citas17
cargar_lote "datos/red/lean/p18.json" parrafos18 citas18
cargar_lote "datos/red/lean/p19.json" parrafos19 citas19
cargar_lote "datos/red/lean/p20.json" parrafos20 citas20
cargar_lote "datos/red/lean/p21.json" parrafos21 citas21
cargar_lote "datos/red/lean/p22.json" parrafos22 citas22
cargar_lote "datos/red/lean/p23.json" parrafos23 citas23
cargar_lote "datos/red/lean/p24.json" parrafos24 citas24

namespace Auditoria
theorem lote17 : LoteBien indice parrafos17 citas17 4800 5101 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta17 : totalCitas citas17 .valida = 299 ∧ totalCitas citas17 .derogada = 0 ∧ totalCitas citas17 .inexistente = 0 ∧ totalCitas citas17 .ambigua = 0 ∧ totalCitas citas17 .fuera = 1 ∧
    totalRojas citas17 = 0 ∧ citas17.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote18 : LoteBien indice parrafos18 citas18 5100 5401 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta18 : totalCitas citas18 .valida = 282 ∧ totalCitas citas18 .derogada = 10 ∧ totalCitas citas18 .inexistente = 0 ∧ totalCitas citas18 .ambigua = 0 ∧ totalCitas citas18 .fuera = 8 ∧
    totalRojas citas18 = 9 ∧ citas18.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote19 : LoteBien indice parrafos19 citas19 5400 5701 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta19 : totalCitas citas19 .valida = 277 ∧ totalCitas citas19 .derogada = 12 ∧ totalCitas citas19 .inexistente = 2 ∧ totalCitas citas19 .ambigua = 0 ∧ totalCitas citas19 .fuera = 9 ∧
    totalRojas citas19 = 11 ∧ citas19.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote20 : LoteBien indice parrafos20 citas20 5700 6001 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta20 : totalCitas citas20 .valida = 289 ∧ totalCitas citas20 .derogada = 3 ∧ totalCitas citas20 .inexistente = 2 ∧ totalCitas citas20 .ambigua = 0 ∧ totalCitas citas20 .fuera = 6 ∧
    totalRojas citas20 = 3 ∧ citas20.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote21 : LoteBien indice parrafos21 citas21 6000 6301 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta21 : totalCitas citas21 .valida = 263 ∧ totalCitas citas21 .derogada = 9 ∧ totalCitas citas21 .inexistente = 0 ∧ totalCitas citas21 .ambigua = 0 ∧ totalCitas citas21 .fuera = 28 ∧
    totalRojas citas21 = 9 ∧ citas21.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote22 : LoteBien indice parrafos22 citas22 6300 6601 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta22 : totalCitas citas22 .valida = 262 ∧ totalCitas citas22 .derogada = 5 ∧ totalCitas citas22 .inexistente = 0 ∧ totalCitas citas22 .ambigua = 0 ∧ totalCitas citas22 .fuera = 33 ∧
    totalRojas citas22 = 5 ∧ citas22.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote23 : LoteBien indice parrafos23 citas23 6600 6901 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta23 : totalCitas citas23 .valida = 277 ∧ totalCitas citas23 .derogada = 18 ∧ totalCitas citas23 .inexistente = 1 ∧ totalCitas citas23 .ambigua = 0 ∧ totalCitas citas23 .fuera = 4 ∧
    totalRojas citas23 = 18 ∧ citas23.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote24 : LoteBien indice parrafos24 citas24 6900 7201 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta24 : totalCitas citas24 .valida = 284 ∧ totalCitas citas24 .derogada = 3 ∧ totalCitas citas24 .inexistente = 2 ∧ totalCitas citas24 .ambigua = 0 ∧ totalCitas citas24 .fuera = 11 ∧
    totalRojas citas24 = 3 ∧ citas24.cuenta (fun _ => true) = 300 := by decide +kernel
end Auditoria
