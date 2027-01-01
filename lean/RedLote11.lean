import RedIndice

/-! Archivo generado por scripts/r6_lean.py. El núcleo de Lean comprueba y vuelve a contar el lote 11. -/

set_option Elab.async false

cargar_lote "datos/red/lean/p81.json" parrafos81 citas81
cargar_lote "datos/red/lean/p82.json" parrafos82 citas82
cargar_lote "datos/red/lean/p83.json" parrafos83 citas83
cargar_lote "datos/red/lean/p84.json" parrafos84 citas84
cargar_lote "datos/red/lean/p85.json" parrafos85 citas85
cargar_lote "datos/red/lean/p86.json" parrafos86 citas86
cargar_lote "datos/red/lean/p87.json" parrafos87 citas87
cargar_lote "datos/red/lean/p88.json" parrafos88 citas88

namespace Auditoria
theorem lote81 : LoteBien indice parrafos81 citas81 24000 24301 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta81 : totalCitas citas81 .valida = 271 ∧ totalCitas citas81 .derogada = 11 ∧ totalCitas citas81 .inexistente = 0 ∧ totalCitas citas81 .ambigua = 0 ∧ totalCitas citas81 .fuera = 18 ∧
    totalRojas citas81 = 10 ∧ citas81.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote82 : LoteBien indice parrafos82 citas82 24300 24601 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta82 : totalCitas citas82 .valida = 272 ∧ totalCitas citas82 .derogada = 1 ∧ totalCitas citas82 .inexistente = 1 ∧ totalCitas citas82 .ambigua = 0 ∧ totalCitas citas82 .fuera = 26 ∧
    totalRojas citas82 = 1 ∧ citas82.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote83 : LoteBien indice parrafos83 citas83 24600 24901 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta83 : totalCitas citas83 .valida = 235 ∧ totalCitas citas83 .derogada = 11 ∧ totalCitas citas83 .inexistente = 3 ∧ totalCitas citas83 .ambigua = 0 ∧ totalCitas citas83 .fuera = 51 ∧
    totalRojas citas83 = 11 ∧ citas83.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote84 : LoteBien indice parrafos84 citas84 24900 25201 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta84 : totalCitas citas84 .valida = 236 ∧ totalCitas citas84 .derogada = 7 ∧ totalCitas citas84 .inexistente = 3 ∧ totalCitas citas84 .ambigua = 0 ∧ totalCitas citas84 .fuera = 54 ∧
    totalRojas citas84 = 7 ∧ citas84.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote85 : LoteBien indice parrafos85 citas85 25200 25501 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta85 : totalCitas citas85 .valida = 289 ∧ totalCitas citas85 .derogada = 1 ∧ totalCitas citas85 .inexistente = 1 ∧ totalCitas citas85 .ambigua = 0 ∧ totalCitas citas85 .fuera = 9 ∧
    totalRojas citas85 = 1 ∧ citas85.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote86 : LoteBien indice parrafos86 citas86 25500 25801 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta86 : totalCitas citas86 .valida = 266 ∧ totalCitas citas86 .derogada = 4 ∧ totalCitas citas86 .inexistente = 1 ∧ totalCitas citas86 .ambigua = 0 ∧ totalCitas citas86 .fuera = 29 ∧
    totalRojas citas86 = 4 ∧ citas86.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote87 : LoteBien indice parrafos87 citas87 25800 26101 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta87 : totalCitas citas87 .valida = 284 ∧ totalCitas citas87 .derogada = 12 ∧ totalCitas citas87 .inexistente = 0 ∧ totalCitas citas87 .ambigua = 0 ∧ totalCitas citas87 .fuera = 4 ∧
    totalRojas citas87 = 5 ∧ citas87.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote88 : LoteBien indice parrafos88 citas88 26100 26401 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta88 : totalCitas citas88 .valida = 299 ∧ totalCitas citas88 .derogada = 0 ∧ totalCitas citas88 .inexistente = 0 ∧ totalCitas citas88 .ambigua = 0 ∧ totalCitas citas88 .fuera = 1 ∧
    totalRojas citas88 = 0 ∧ citas88.cuenta (fun _ => true) = 300 := by decide +kernel
end Auditoria
