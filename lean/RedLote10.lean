import RedIndice

/-! Archivo generado por scripts/r6_lean.py. El núcleo de Lean comprueba y vuelve a contar el lote 10. -/

set_option Elab.async false

cargar_lote "datos/red/lean/p73.json" parrafos73 citas73
cargar_lote "datos/red/lean/p74.json" parrafos74 citas74
cargar_lote "datos/red/lean/p75.json" parrafos75 citas75
cargar_lote "datos/red/lean/p76.json" parrafos76 citas76
cargar_lote "datos/red/lean/p77.json" parrafos77 citas77
cargar_lote "datos/red/lean/p78.json" parrafos78 citas78
cargar_lote "datos/red/lean/p79.json" parrafos79 citas79
cargar_lote "datos/red/lean/p80.json" parrafos80 citas80

namespace Auditoria
theorem lote73 : LoteBien indice parrafos73 citas73 21600 21901 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta73 : totalCitas citas73 .valida = 275 ∧ totalCitas citas73 .derogada = 19 ∧ totalCitas citas73 .inexistente = 0 ∧ totalCitas citas73 .ambigua = 0 ∧ totalCitas citas73 .fuera = 6 ∧
    totalRojas citas73 = 17 ∧ citas73.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote74 : LoteBien indice parrafos74 citas74 21900 22201 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta74 : totalCitas citas74 .valida = 293 ∧ totalCitas citas74 .derogada = 2 ∧ totalCitas citas74 .inexistente = 0 ∧ totalCitas citas74 .ambigua = 0 ∧ totalCitas citas74 .fuera = 5 ∧
    totalRojas citas74 = 1 ∧ citas74.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote75 : LoteBien indice parrafos75 citas75 22200 22501 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta75 : totalCitas citas75 .valida = 294 ∧ totalCitas citas75 .derogada = 3 ∧ totalCitas citas75 .inexistente = 0 ∧ totalCitas citas75 .ambigua = 0 ∧ totalCitas citas75 .fuera = 3 ∧
    totalRojas citas75 = 3 ∧ citas75.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote76 : LoteBien indice parrafos76 citas76 22500 22801 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta76 : totalCitas citas76 .valida = 298 ∧ totalCitas citas76 .derogada = 0 ∧ totalCitas citas76 .inexistente = 0 ∧ totalCitas citas76 .ambigua = 0 ∧ totalCitas citas76 .fuera = 2 ∧
    totalRojas citas76 = 0 ∧ citas76.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote77 : LoteBien indice parrafos77 citas77 22800 23101 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta77 : totalCitas citas77 .valida = 296 ∧ totalCitas citas77 .derogada = 1 ∧ totalCitas citas77 .inexistente = 0 ∧ totalCitas citas77 .ambigua = 0 ∧ totalCitas citas77 .fuera = 3 ∧
    totalRojas citas77 = 1 ∧ citas77.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote78 : LoteBien indice parrafos78 citas78 23100 23401 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta78 : totalCitas citas78 .valida = 279 ∧ totalCitas citas78 .derogada = 14 ∧ totalCitas citas78 .inexistente = 1 ∧ totalCitas citas78 .ambigua = 0 ∧ totalCitas citas78 .fuera = 6 ∧
    totalRojas citas78 = 12 ∧ citas78.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote79 : LoteBien indice parrafos79 citas79 23400 23701 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta79 : totalCitas citas79 .valida = 275 ∧ totalCitas citas79 .derogada = 19 ∧ totalCitas citas79 .inexistente = 1 ∧ totalCitas citas79 .ambigua = 0 ∧ totalCitas citas79 .fuera = 5 ∧
    totalRojas citas79 = 19 ∧ citas79.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote80 : LoteBien indice parrafos80 citas80 23700 24001 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta80 : totalCitas citas80 .valida = 278 ∧ totalCitas citas80 .derogada = 3 ∧ totalCitas citas80 .inexistente = 0 ∧ totalCitas citas80 .ambigua = 0 ∧ totalCitas citas80 .fuera = 19 ∧
    totalRojas citas80 = 3 ∧ citas80.cuenta (fun _ => true) = 300 := by decide +kernel
end Auditoria
