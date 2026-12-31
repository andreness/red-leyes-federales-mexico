import RedIndice

/-! Archivo generado por scripts/r6_lean.py. El núcleo de Lean comprueba y vuelve a contar el lote 4. -/

set_option Elab.async false

cargar_lote "datos/red/lean/p25.json" parrafos25 citas25
cargar_lote "datos/red/lean/p26.json" parrafos26 citas26
cargar_lote "datos/red/lean/p27.json" parrafos27 citas27
cargar_lote "datos/red/lean/p28.json" parrafos28 citas28
cargar_lote "datos/red/lean/p29.json" parrafos29 citas29
cargar_lote "datos/red/lean/p30.json" parrafos30 citas30
cargar_lote "datos/red/lean/p31.json" parrafos31 citas31
cargar_lote "datos/red/lean/p32.json" parrafos32 citas32

namespace Auditoria
theorem lote25 : LoteBien indice parrafos25 citas25 7200 7501 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta25 : totalCitas citas25 .valida = 274 ∧ totalCitas citas25 .derogada = 0 ∧ totalCitas citas25 .inexistente = 16 ∧ totalCitas citas25 .ambigua = 0 ∧ totalCitas citas25 .fuera = 10 ∧
    totalRojas citas25 = 0 ∧ citas25.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote26 : LoteBien indice parrafos26 citas26 7500 7801 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta26 : totalCitas citas26 .valida = 276 ∧ totalCitas citas26 .derogada = 11 ∧ totalCitas citas26 .inexistente = 5 ∧ totalCitas citas26 .ambigua = 0 ∧ totalCitas citas26 .fuera = 8 ∧
    totalRojas citas26 = 3 ∧ citas26.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote27 : LoteBien indice parrafos27 citas27 7800 8101 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta27 : totalCitas citas27 .valida = 293 ∧ totalCitas citas27 .derogada = 1 ∧ totalCitas citas27 .inexistente = 0 ∧ totalCitas citas27 .ambigua = 0 ∧ totalCitas citas27 .fuera = 6 ∧
    totalRojas citas27 = 1 ∧ citas27.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote28 : LoteBien indice parrafos28 citas28 8100 8401 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta28 : totalCitas citas28 .valida = 296 ∧ totalCitas citas28 .derogada = 2 ∧ totalCitas citas28 .inexistente = 1 ∧ totalCitas citas28 .ambigua = 0 ∧ totalCitas citas28 .fuera = 1 ∧
    totalRojas citas28 = 2 ∧ citas28.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote29 : LoteBien indice parrafos29 citas29 8400 8701 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta29 : totalCitas citas29 .valida = 298 ∧ totalCitas citas29 .derogada = 0 ∧ totalCitas citas29 .inexistente = 2 ∧ totalCitas citas29 .ambigua = 0 ∧ totalCitas citas29 .fuera = 0 ∧
    totalRojas citas29 = 2 ∧ citas29.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote30 : LoteBien indice parrafos30 citas30 8700 9001 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta30 : totalCitas citas30 .valida = 296 ∧ totalCitas citas30 .derogada = 2 ∧ totalCitas citas30 .inexistente = 1 ∧ totalCitas citas30 .ambigua = 0 ∧ totalCitas citas30 .fuera = 1 ∧
    totalRojas citas30 = 2 ∧ citas30.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote31 : LoteBien indice parrafos31 citas31 9000 9301 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta31 : totalCitas citas31 .valida = 297 ∧ totalCitas citas31 .derogada = 0 ∧ totalCitas citas31 .inexistente = 0 ∧ totalCitas citas31 .ambigua = 0 ∧ totalCitas citas31 .fuera = 3 ∧
    totalRojas citas31 = 0 ∧ citas31.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote32 : LoteBien indice parrafos32 citas32 9300 9601 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta32 : totalCitas citas32 .valida = 300 ∧ totalCitas citas32 .derogada = 0 ∧ totalCitas citas32 .inexistente = 0 ∧ totalCitas citas32 .ambigua = 0 ∧ totalCitas citas32 .fuera = 0 ∧
    totalRojas citas32 = 0 ∧ citas32.cuenta (fun _ => true) = 300 := by decide +kernel
end Auditoria
