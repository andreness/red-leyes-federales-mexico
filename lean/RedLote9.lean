import RedIndice

/-! Archivo generado por scripts/r6_lean.py. El núcleo de Lean comprueba y vuelve a contar el lote 9. -/

set_option Elab.async false

cargar_lote "datos/red/lean/p65.json" parrafos65 citas65
cargar_lote "datos/red/lean/p66.json" parrafos66 citas66
cargar_lote "datos/red/lean/p67.json" parrafos67 citas67
cargar_lote "datos/red/lean/p68.json" parrafos68 citas68
cargar_lote "datos/red/lean/p69.json" parrafos69 citas69
cargar_lote "datos/red/lean/p70.json" parrafos70 citas70
cargar_lote "datos/red/lean/p71.json" parrafos71 citas71
cargar_lote "datos/red/lean/p72.json" parrafos72 citas72

namespace Auditoria
theorem lote65 : LoteBien indice parrafos65 citas65 19200 19501 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta65 : totalCitas citas65 .valida = 144 ∧ totalCitas citas65 .derogada = 2 ∧ totalCitas citas65 .inexistente = 0 ∧ totalCitas citas65 .ambigua = 0 ∧ totalCitas citas65 .fuera = 154 ∧
    totalRojas citas65 = 1 ∧ citas65.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote66 : LoteBien indice parrafos66 citas66 19500 19801 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta66 : totalCitas citas66 .valida = 289 ∧ totalCitas citas66 .derogada = 5 ∧ totalCitas citas66 .inexistente = 0 ∧ totalCitas citas66 .ambigua = 0 ∧ totalCitas citas66 .fuera = 6 ∧
    totalRojas citas66 = 2 ∧ citas66.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote67 : LoteBien indice parrafos67 citas67 19800 20101 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta67 : totalCitas citas67 .valida = 254 ∧ totalCitas citas67 .derogada = 14 ∧ totalCitas citas67 .inexistente = 2 ∧ totalCitas citas67 .ambigua = 0 ∧ totalCitas citas67 .fuera = 30 ∧
    totalRojas citas67 = 12 ∧ citas67.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote68 : LoteBien indice parrafos68 citas68 20100 20401 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta68 : totalCitas citas68 .valida = 272 ∧ totalCitas citas68 .derogada = 10 ∧ totalCitas citas68 .inexistente = 0 ∧ totalCitas citas68 .ambigua = 0 ∧ totalCitas citas68 .fuera = 18 ∧
    totalRojas citas68 = 10 ∧ citas68.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote69 : LoteBien indice parrafos69 citas69 20400 20701 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta69 : totalCitas citas69 .valida = 279 ∧ totalCitas citas69 .derogada = 6 ∧ totalCitas citas69 .inexistente = 1 ∧ totalCitas citas69 .ambigua = 0 ∧ totalCitas citas69 .fuera = 14 ∧
    totalRojas citas69 = 6 ∧ citas69.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote70 : LoteBien indice parrafos70 citas70 20700 21001 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta70 : totalCitas citas70 .valida = 290 ∧ totalCitas citas70 .derogada = 1 ∧ totalCitas citas70 .inexistente = 0 ∧ totalCitas citas70 .ambigua = 0 ∧ totalCitas citas70 .fuera = 9 ∧
    totalRojas citas70 = 1 ∧ citas70.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote71 : LoteBien indice parrafos71 citas71 21000 21301 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta71 : totalCitas citas71 .valida = 280 ∧ totalCitas citas71 .derogada = 13 ∧ totalCitas citas71 .inexistente = 1 ∧ totalCitas citas71 .ambigua = 0 ∧ totalCitas citas71 .fuera = 6 ∧
    totalRojas citas71 = 6 ∧ citas71.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote72 : LoteBien indice parrafos72 citas72 21300 21601 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta72 : totalCitas citas72 .valida = 279 ∧ totalCitas citas72 .derogada = 15 ∧ totalCitas citas72 .inexistente = 0 ∧ totalCitas citas72 .ambigua = 0 ∧ totalCitas citas72 .fuera = 6 ∧
    totalRojas citas72 = 2 ∧ citas72.cuenta (fun _ => true) = 300 := by decide +kernel
end Auditoria
