import RedIndice

/-! Archivo generado por scripts/r6_lean.py. El núcleo de Lean comprueba y vuelve a contar el lote 2. -/

set_option Elab.async false

cargar_lote "datos/red/lean/p9.json" parrafos9 citas9
cargar_lote "datos/red/lean/p10.json" parrafos10 citas10
cargar_lote "datos/red/lean/p11.json" parrafos11 citas11
cargar_lote "datos/red/lean/p12.json" parrafos12 citas12
cargar_lote "datos/red/lean/p13.json" parrafos13 citas13
cargar_lote "datos/red/lean/p14.json" parrafos14 citas14
cargar_lote "datos/red/lean/p15.json" parrafos15 citas15
cargar_lote "datos/red/lean/p16.json" parrafos16 citas16

namespace Auditoria
theorem lote9 : LoteBien indice parrafos9 citas9 2400 2701 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta9 : totalCitas citas9 .valida = 242 ∧ totalCitas citas9 .derogada = 3 ∧ totalCitas citas9 .inexistente = 3 ∧ totalCitas citas9 .ambigua = 0 ∧ totalCitas citas9 .fuera = 52 ∧
    totalRojas citas9 = 3 ∧ citas9.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote10 : LoteBien indice parrafos10 citas10 2700 3001 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta10 : totalCitas citas10 .valida = 255 ∧ totalCitas citas10 .derogada = 3 ∧ totalCitas citas10 .inexistente = 11 ∧ totalCitas citas10 .ambigua = 0 ∧ totalCitas citas10 .fuera = 31 ∧
    totalRojas citas10 = 3 ∧ citas10.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote11 : LoteBien indice parrafos11 citas11 3000 3301 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta11 : totalCitas citas11 .valida = 276 ∧ totalCitas citas11 .derogada = 8 ∧ totalCitas citas11 .inexistente = 10 ∧ totalCitas citas11 .ambigua = 0 ∧ totalCitas citas11 .fuera = 6 ∧
    totalRojas citas11 = 4 ∧ citas11.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote12 : LoteBien indice parrafos12 citas12 3300 3601 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta12 : totalCitas citas12 .valida = 270 ∧ totalCitas citas12 .derogada = 3 ∧ totalCitas citas12 .inexistente = 0 ∧ totalCitas citas12 .ambigua = 0 ∧ totalCitas citas12 .fuera = 27 ∧
    totalRojas citas12 = 2 ∧ citas12.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote13 : LoteBien indice parrafos13 citas13 3600 3901 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta13 : totalCitas citas13 .valida = 296 ∧ totalCitas citas13 .derogada = 1 ∧ totalCitas citas13 .inexistente = 0 ∧ totalCitas citas13 .ambigua = 0 ∧ totalCitas citas13 .fuera = 3 ∧
    totalRojas citas13 = 1 ∧ citas13.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote14 : LoteBien indice parrafos14 citas14 3900 4201 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta14 : totalCitas citas14 .valida = 293 ∧ totalCitas citas14 .derogada = 2 ∧ totalCitas citas14 .inexistente = 0 ∧ totalCitas citas14 .ambigua = 0 ∧ totalCitas citas14 .fuera = 5 ∧
    totalRojas citas14 = 2 ∧ citas14.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote15 : LoteBien indice parrafos15 citas15 4200 4501 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta15 : totalCitas citas15 .valida = 284 ∧ totalCitas citas15 .derogada = 4 ∧ totalCitas citas15 .inexistente = 0 ∧ totalCitas citas15 .ambigua = 0 ∧ totalCitas citas15 .fuera = 12 ∧
    totalRojas citas15 = 3 ∧ citas15.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote16 : LoteBien indice parrafos16 citas16 4500 4801 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta16 : totalCitas citas16 .valida = 284 ∧ totalCitas citas16 .derogada = 13 ∧ totalCitas citas16 .inexistente = 2 ∧ totalCitas citas16 .ambigua = 0 ∧ totalCitas citas16 .fuera = 1 ∧
    totalRojas citas16 = 10 ∧ citas16.cuenta (fun _ => true) = 300 := by decide +kernel
end Auditoria
