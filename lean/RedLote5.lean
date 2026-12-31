import RedIndice

/-! Archivo generado por scripts/r6_lean.py. El núcleo de Lean comprueba y vuelve a contar el lote 5. -/

set_option Elab.async false

cargar_lote "datos/red/lean/p33.json" parrafos33 citas33
cargar_lote "datos/red/lean/p34.json" parrafos34 citas34
cargar_lote "datos/red/lean/p35.json" parrafos35 citas35
cargar_lote "datos/red/lean/p36.json" parrafos36 citas36
cargar_lote "datos/red/lean/p37.json" parrafos37 citas37
cargar_lote "datos/red/lean/p38.json" parrafos38 citas38
cargar_lote "datos/red/lean/p39.json" parrafos39 citas39
cargar_lote "datos/red/lean/p40.json" parrafos40 citas40

namespace Auditoria
theorem lote33 : LoteBien indice parrafos33 citas33 9600 9901 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta33 : totalCitas citas33 .valida = 297 ∧ totalCitas citas33 .derogada = 1 ∧ totalCitas citas33 .inexistente = 0 ∧ totalCitas citas33 .ambigua = 0 ∧ totalCitas citas33 .fuera = 2 ∧
    totalRojas citas33 = 1 ∧ citas33.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote34 : LoteBien indice parrafos34 citas34 9900 10201 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta34 : totalCitas citas34 .valida = 300 ∧ totalCitas citas34 .derogada = 0 ∧ totalCitas citas34 .inexistente = 0 ∧ totalCitas citas34 .ambigua = 0 ∧ totalCitas citas34 .fuera = 0 ∧
    totalRojas citas34 = 0 ∧ citas34.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote35 : LoteBien indice parrafos35 citas35 10200 10501 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta35 : totalCitas citas35 .valida = 263 ∧ totalCitas citas35 .derogada = 19 ∧ totalCitas citas35 .inexistente = 1 ∧ totalCitas citas35 .ambigua = 0 ∧ totalCitas citas35 .fuera = 17 ∧
    totalRojas citas35 = 12 ∧ citas35.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote36 : LoteBien indice parrafos36 citas36 10500 10801 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta36 : totalCitas citas36 .valida = 261 ∧ totalCitas citas36 .derogada = 0 ∧ totalCitas citas36 .inexistente = 1 ∧ totalCitas citas36 .ambigua = 0 ∧ totalCitas citas36 .fuera = 38 ∧
    totalRojas citas36 = 0 ∧ citas36.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote37 : LoteBien indice parrafos37 citas37 10800 11101 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta37 : totalCitas citas37 .valida = 218 ∧ totalCitas citas37 .derogada = 10 ∧ totalCitas citas37 .inexistente = 51 ∧ totalCitas citas37 .ambigua = 0 ∧ totalCitas citas37 .fuera = 21 ∧
    totalRojas citas37 = 14 ∧ citas37.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote38 : LoteBien indice parrafos38 citas38 11100 11401 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta38 : totalCitas citas38 .valida = 283 ∧ totalCitas citas38 .derogada = 7 ∧ totalCitas citas38 .inexistente = 2 ∧ totalCitas citas38 .ambigua = 0 ∧ totalCitas citas38 .fuera = 8 ∧
    totalRojas citas38 = 9 ∧ citas38.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote39 : LoteBien indice parrafos39 citas39 11400 11701 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta39 : totalCitas citas39 .valida = 285 ∧ totalCitas citas39 .derogada = 6 ∧ totalCitas citas39 .inexistente = 3 ∧ totalCitas citas39 .ambigua = 0 ∧ totalCitas citas39 .fuera = 6 ∧
    totalRojas citas39 = 6 ∧ citas39.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote40 : LoteBien indice parrafos40 citas40 11700 12001 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta40 : totalCitas citas40 .valida = 259 ∧ totalCitas citas40 .derogada = 19 ∧ totalCitas citas40 .inexistente = 1 ∧ totalCitas citas40 .ambigua = 0 ∧ totalCitas citas40 .fuera = 21 ∧
    totalRojas citas40 = 9 ∧ citas40.cuenta (fun _ => true) = 300 := by decide +kernel
end Auditoria
