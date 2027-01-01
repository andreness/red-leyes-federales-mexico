import RedIndice

/-! Archivo generado por scripts/r6_lean.py. El núcleo de Lean comprueba y vuelve a contar el lote 7. -/

set_option Elab.async false

cargar_lote "datos/red/lean/p49.json" parrafos49 citas49
cargar_lote "datos/red/lean/p50.json" parrafos50 citas50
cargar_lote "datos/red/lean/p51.json" parrafos51 citas51
cargar_lote "datos/red/lean/p52.json" parrafos52 citas52
cargar_lote "datos/red/lean/p53.json" parrafos53 citas53
cargar_lote "datos/red/lean/p54.json" parrafos54 citas54
cargar_lote "datos/red/lean/p55.json" parrafos55 citas55
cargar_lote "datos/red/lean/p56.json" parrafos56 citas56

namespace Auditoria
theorem lote49 : LoteBien indice parrafos49 citas49 14400 14701 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta49 : totalCitas citas49 .valida = 300 ∧ totalCitas citas49 .derogada = 0 ∧ totalCitas citas49 .inexistente = 0 ∧ totalCitas citas49 .ambigua = 0 ∧ totalCitas citas49 .fuera = 0 ∧
    totalRojas citas49 = 0 ∧ citas49.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote50 : LoteBien indice parrafos50 citas50 14700 15001 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta50 : totalCitas citas50 .valida = 298 ∧ totalCitas citas50 .derogada = 2 ∧ totalCitas citas50 .inexistente = 0 ∧ totalCitas citas50 .ambigua = 0 ∧ totalCitas citas50 .fuera = 0 ∧
    totalRojas citas50 = 2 ∧ citas50.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote51 : LoteBien indice parrafos51 citas51 15000 15301 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta51 : totalCitas citas51 .valida = 298 ∧ totalCitas citas51 .derogada = 2 ∧ totalCitas citas51 .inexistente = 0 ∧ totalCitas citas51 .ambigua = 0 ∧ totalCitas citas51 .fuera = 0 ∧
    totalRojas citas51 = 2 ∧ citas51.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote52 : LoteBien indice parrafos52 citas52 15300 15601 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta52 : totalCitas citas52 .valida = 286 ∧ totalCitas citas52 .derogada = 0 ∧ totalCitas citas52 .inexistente = 0 ∧ totalCitas citas52 .ambigua = 0 ∧ totalCitas citas52 .fuera = 14 ∧
    totalRojas citas52 = 0 ∧ citas52.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote53 : LoteBien indice parrafos53 citas53 15600 15901 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta53 : totalCitas citas53 .valida = 264 ∧ totalCitas citas53 .derogada = 7 ∧ totalCitas citas53 .inexistente = 0 ∧ totalCitas citas53 .ambigua = 0 ∧ totalCitas citas53 .fuera = 29 ∧
    totalRojas citas53 = 7 ∧ citas53.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote54 : LoteBien indice parrafos54 citas54 15900 16201 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta54 : totalCitas citas54 .valida = 274 ∧ totalCitas citas54 .derogada = 5 ∧ totalCitas citas54 .inexistente = 0 ∧ totalCitas citas54 .ambigua = 0 ∧ totalCitas citas54 .fuera = 21 ∧
    totalRojas citas54 = 5 ∧ citas54.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote55 : LoteBien indice parrafos55 citas55 16200 16501 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta55 : totalCitas citas55 .valida = 269 ∧ totalCitas citas55 .derogada = 3 ∧ totalCitas citas55 .inexistente = 25 ∧ totalCitas citas55 .ambigua = 0 ∧ totalCitas citas55 .fuera = 3 ∧
    totalRojas citas55 = 1 ∧ citas55.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote56 : LoteBien indice parrafos56 citas56 16500 16801 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta56 : totalCitas citas56 .valida = 284 ∧ totalCitas citas56 .derogada = 12 ∧ totalCitas citas56 .inexistente = 1 ∧ totalCitas citas56 .ambigua = 0 ∧ totalCitas citas56 .fuera = 3 ∧
    totalRojas citas56 = 12 ∧ citas56.cuenta (fun _ => true) = 300 := by decide +kernel
end Auditoria
