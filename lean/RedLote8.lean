import RedIndice

/-! Archivo generado por scripts/r6_lean.py. El núcleo de Lean comprueba y vuelve a contar el lote 8. -/

set_option Elab.async false

cargar_lote "datos/red/lean/p57.json" parrafos57 citas57
cargar_lote "datos/red/lean/p58.json" parrafos58 citas58
cargar_lote "datos/red/lean/p59.json" parrafos59 citas59
cargar_lote "datos/red/lean/p60.json" parrafos60 citas60
cargar_lote "datos/red/lean/p61.json" parrafos61 citas61
cargar_lote "datos/red/lean/p62.json" parrafos62 citas62
cargar_lote "datos/red/lean/p63.json" parrafos63 citas63
cargar_lote "datos/red/lean/p64.json" parrafos64 citas64

namespace Auditoria
theorem lote57 : LoteBien indice parrafos57 citas57 16800 17101 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta57 : totalCitas citas57 .valida = 286 ∧ totalCitas citas57 .derogada = 10 ∧ totalCitas citas57 .inexistente = 0 ∧ totalCitas citas57 .ambigua = 0 ∧ totalCitas citas57 .fuera = 4 ∧
    totalRojas citas57 = 10 ∧ citas57.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote58 : LoteBien indice parrafos58 citas58 17100 17401 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta58 : totalCitas citas58 .valida = 262 ∧ totalCitas citas58 .derogada = 6 ∧ totalCitas citas58 .inexistente = 0 ∧ totalCitas citas58 .ambigua = 0 ∧ totalCitas citas58 .fuera = 32 ∧
    totalRojas citas58 = 6 ∧ citas58.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote59 : LoteBien indice parrafos59 citas59 17400 17701 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta59 : totalCitas citas59 .valida = 248 ∧ totalCitas citas59 .derogada = 14 ∧ totalCitas citas59 .inexistente = 1 ∧ totalCitas citas59 .ambigua = 0 ∧ totalCitas citas59 .fuera = 37 ∧
    totalRojas citas59 = 15 ∧ citas59.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote60 : LoteBien indice parrafos60 citas60 17700 18001 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta60 : totalCitas citas60 .valida = 290 ∧ totalCitas citas60 .derogada = 9 ∧ totalCitas citas60 .inexistente = 0 ∧ totalCitas citas60 .ambigua = 0 ∧ totalCitas citas60 .fuera = 1 ∧
    totalRojas citas60 = 9 ∧ citas60.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote61 : LoteBien indice parrafos61 citas61 18000 18301 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta61 : totalCitas citas61 .valida = 285 ∧ totalCitas citas61 .derogada = 5 ∧ totalCitas citas61 .inexistente = 2 ∧ totalCitas citas61 .ambigua = 0 ∧ totalCitas citas61 .fuera = 8 ∧
    totalRojas citas61 = 5 ∧ citas61.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote62 : LoteBien indice parrafos62 citas62 18300 18601 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta62 : totalCitas citas62 .valida = 264 ∧ totalCitas citas62 .derogada = 31 ∧ totalCitas citas62 .inexistente = 0 ∧ totalCitas citas62 .ambigua = 0 ∧ totalCitas citas62 .fuera = 5 ∧
    totalRojas citas62 = 31 ∧ citas62.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote63 : LoteBien indice parrafos63 citas63 18600 18901 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta63 : totalCitas citas63 .valida = 284 ∧ totalCitas citas63 .derogada = 9 ∧ totalCitas citas63 .inexistente = 1 ∧ totalCitas citas63 .ambigua = 0 ∧ totalCitas citas63 .fuera = 6 ∧
    totalRojas citas63 = 6 ∧ citas63.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote64 : LoteBien indice parrafos64 citas64 18900 19201 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta64 : totalCitas citas64 .valida = 254 ∧ totalCitas citas64 .derogada = 0 ∧ totalCitas citas64 .inexistente = 0 ∧ totalCitas citas64 .ambigua = 0 ∧ totalCitas citas64 .fuera = 46 ∧
    totalRojas citas64 = 0 ∧ citas64.cuenta (fun _ => true) = 300 := by decide +kernel
end Auditoria
