import RedIndice

/-! Archivo generado por scripts/r6_lean.py. El núcleo de Lean comprueba y vuelve a contar el lote 1. -/

set_option Elab.async false

cargar_lote "datos/red/lean/p1.json" parrafos1 citas1
cargar_lote "datos/red/lean/p2.json" parrafos2 citas2
cargar_lote "datos/red/lean/p3.json" parrafos3 citas3
cargar_lote "datos/red/lean/p4.json" parrafos4 citas4
cargar_lote "datos/red/lean/p5.json" parrafos5 citas5
cargar_lote "datos/red/lean/p6.json" parrafos6 citas6
cargar_lote "datos/red/lean/p7.json" parrafos7 citas7
cargar_lote "datos/red/lean/p8.json" parrafos8 citas8

namespace Auditoria
theorem lote1 : LoteBien indice parrafos1 citas1 0 301 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta1 : totalCitas citas1 .valida = 262 ∧ totalCitas citas1 .derogada = 1 ∧ totalCitas citas1 .inexistente = 0 ∧ totalCitas citas1 .ambigua = 0 ∧ totalCitas citas1 .fuera = 37 ∧
    totalRojas citas1 = 1 ∧ citas1.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote2 : LoteBien indice parrafos2 citas2 300 601 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta2 : totalCitas citas2 .valida = 290 ∧ totalCitas citas2 .derogada = 1 ∧ totalCitas citas2 .inexistente = 0 ∧ totalCitas citas2 .ambigua = 0 ∧ totalCitas citas2 .fuera = 9 ∧
    totalRojas citas2 = 0 ∧ citas2.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote3 : LoteBien indice parrafos3 citas3 600 901 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta3 : totalCitas citas3 .valida = 280 ∧ totalCitas citas3 .derogada = 1 ∧ totalCitas citas3 .inexistente = 0 ∧ totalCitas citas3 .ambigua = 0 ∧ totalCitas citas3 .fuera = 19 ∧
    totalRojas citas3 = 0 ∧ citas3.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote4 : LoteBien indice parrafos4 citas4 900 1201 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta4 : totalCitas citas4 .valida = 286 ∧ totalCitas citas4 .derogada = 2 ∧ totalCitas citas4 .inexistente = 0 ∧ totalCitas citas4 .ambigua = 0 ∧ totalCitas citas4 .fuera = 12 ∧
    totalRojas citas4 = 1 ∧ citas4.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote5 : LoteBien indice parrafos5 citas5 1200 1501 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta5 : totalCitas citas5 .valida = 283 ∧ totalCitas citas5 .derogada = 4 ∧ totalCitas citas5 .inexistente = 1 ∧ totalCitas citas5 .ambigua = 0 ∧ totalCitas citas5 .fuera = 12 ∧
    totalRojas citas5 = 4 ∧ citas5.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote6 : LoteBien indice parrafos6 citas6 1500 1801 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta6 : totalCitas citas6 .valida = 292 ∧ totalCitas citas6 .derogada = 5 ∧ totalCitas citas6 .inexistente = 0 ∧ totalCitas citas6 .ambigua = 0 ∧ totalCitas citas6 .fuera = 3 ∧
    totalRojas citas6 = 5 ∧ citas6.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote7 : LoteBien indice parrafos7 citas7 1800 2101 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta7 : totalCitas citas7 .valida = 288 ∧ totalCitas citas7 .derogada = 7 ∧ totalCitas citas7 .inexistente = 0 ∧ totalCitas citas7 .ambigua = 0 ∧ totalCitas citas7 .fuera = 5 ∧
    totalRojas citas7 = 6 ∧ citas7.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote8 : LoteBien indice parrafos8 citas8 2100 2401 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta8 : totalCitas citas8 .valida = 296 ∧ totalCitas citas8 .derogada = 3 ∧ totalCitas citas8 .inexistente = 0 ∧ totalCitas citas8 .ambigua = 0 ∧ totalCitas citas8 .fuera = 1 ∧
    totalRojas citas8 = 3 ∧ citas8.cuenta (fun _ => true) = 300 := by decide +kernel
end Auditoria
