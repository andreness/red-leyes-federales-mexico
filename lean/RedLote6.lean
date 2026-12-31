import RedIndice

/-! Archivo generado por scripts/r6_lean.py. El núcleo de Lean comprueba y vuelve a contar el lote 6. -/

set_option Elab.async false

cargar_lote "datos/red/lean/p41.json" parrafos41 citas41
cargar_lote "datos/red/lean/p42.json" parrafos42 citas42
cargar_lote "datos/red/lean/p43.json" parrafos43 citas43
cargar_lote "datos/red/lean/p44.json" parrafos44 citas44
cargar_lote "datos/red/lean/p45.json" parrafos45 citas45
cargar_lote "datos/red/lean/p46.json" parrafos46 citas46
cargar_lote "datos/red/lean/p47.json" parrafos47 citas47
cargar_lote "datos/red/lean/p48.json" parrafos48 citas48

namespace Auditoria
theorem lote41 : LoteBien indice parrafos41 citas41 12000 12301 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta41 : totalCitas citas41 .valida = 290 ∧ totalCitas citas41 .derogada = 0 ∧ totalCitas citas41 .inexistente = 0 ∧ totalCitas citas41 .ambigua = 0 ∧ totalCitas citas41 .fuera = 10 ∧
    totalRojas citas41 = 0 ∧ citas41.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote42 : LoteBien indice parrafos42 citas42 12300 12601 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta42 : totalCitas citas42 .valida = 275 ∧ totalCitas citas42 .derogada = 10 ∧ totalCitas citas42 .inexistente = 0 ∧ totalCitas citas42 .ambigua = 0 ∧ totalCitas citas42 .fuera = 15 ∧
    totalRojas citas42 = 7 ∧ citas42.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote43 : LoteBien indice parrafos43 citas43 12600 12901 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta43 : totalCitas citas43 .valida = 296 ∧ totalCitas citas43 .derogada = 2 ∧ totalCitas citas43 .inexistente = 1 ∧ totalCitas citas43 .ambigua = 0 ∧ totalCitas citas43 .fuera = 1 ∧
    totalRojas citas43 = 1 ∧ citas43.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote44 : LoteBien indice parrafos44 citas44 12900 13201 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta44 : totalCitas citas44 .valida = 292 ∧ totalCitas citas44 .derogada = 2 ∧ totalCitas citas44 .inexistente = 1 ∧ totalCitas citas44 .ambigua = 0 ∧ totalCitas citas44 .fuera = 5 ∧
    totalRojas citas44 = 2 ∧ citas44.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote45 : LoteBien indice parrafos45 citas45 13200 13501 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta45 : totalCitas citas45 .valida = 294 ∧ totalCitas citas45 .derogada = 2 ∧ totalCitas citas45 .inexistente = 1 ∧ totalCitas citas45 .ambigua = 0 ∧ totalCitas citas45 .fuera = 3 ∧
    totalRojas citas45 = 2 ∧ citas45.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote46 : LoteBien indice parrafos46 citas46 13500 13801 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta46 : totalCitas citas46 .valida = 296 ∧ totalCitas citas46 .derogada = 0 ∧ totalCitas citas46 .inexistente = 0 ∧ totalCitas citas46 .ambigua = 0 ∧ totalCitas citas46 .fuera = 4 ∧
    totalRojas citas46 = 0 ∧ citas46.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote47 : LoteBien indice parrafos47 citas47 13800 14101 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta47 : totalCitas citas47 .valida = 258 ∧ totalCitas citas47 .derogada = 14 ∧ totalCitas citas47 .inexistente = 16 ∧ totalCitas citas47 .ambigua = 0 ∧ totalCitas citas47 .fuera = 12 ∧
    totalRojas citas47 = 5 ∧ citas47.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote48 : LoteBien indice parrafos48 citas48 14100 14401 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta48 : totalCitas citas48 .valida = 254 ∧ totalCitas citas48 .derogada = 3 ∧ totalCitas citas48 .inexistente = 11 ∧ totalCitas citas48 .ambigua = 0 ∧ totalCitas citas48 .fuera = 32 ∧
    totalRojas citas48 = 3 ∧ citas48.cuenta (fun _ => true) = 300 := by decide +kernel
end Auditoria
