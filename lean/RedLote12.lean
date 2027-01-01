import RedIndice

/-! Archivo generado por scripts/r6_lean.py. El núcleo de Lean comprueba y vuelve a contar el lote 12. -/

set_option Elab.async false

cargar_lote "datos/red/lean/p89.json" parrafos89 citas89
cargar_lote "datos/red/lean/p90.json" parrafos90 citas90
cargar_lote "datos/red/lean/p91.json" parrafos91 citas91
cargar_lote "datos/red/lean/p92.json" parrafos92 citas92
cargar_lote "datos/red/lean/p93.json" parrafos93 citas93
cargar_lote "datos/red/lean/p94.json" parrafos94 citas94

namespace Auditoria
theorem lote89 : LoteBien indice parrafos89 citas89 26400 26701 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta89 : totalCitas citas89 .valida = 295 ∧ totalCitas citas89 .derogada = 3 ∧ totalCitas citas89 .inexistente = 0 ∧ totalCitas citas89 .ambigua = 0 ∧ totalCitas citas89 .fuera = 2 ∧
    totalRojas citas89 = 3 ∧ citas89.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote90 : LoteBien indice parrafos90 citas90 26700 27001 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta90 : totalCitas citas90 .valida = 264 ∧ totalCitas citas90 .derogada = 2 ∧ totalCitas citas90 .inexistente = 1 ∧ totalCitas citas90 .ambigua = 0 ∧ totalCitas citas90 .fuera = 33 ∧
    totalRojas citas90 = 2 ∧ citas90.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote91 : LoteBien indice parrafos91 citas91 27000 27301 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta91 : totalCitas citas91 .valida = 276 ∧ totalCitas citas91 .derogada = 5 ∧ totalCitas citas91 .inexistente = 0 ∧ totalCitas citas91 .ambigua = 0 ∧ totalCitas citas91 .fuera = 19 ∧
    totalRojas citas91 = 5 ∧ citas91.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote92 : LoteBien indice parrafos92 citas92 27300 27601 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta92 : totalCitas citas92 .valida = 284 ∧ totalCitas citas92 .derogada = 12 ∧ totalCitas citas92 .inexistente = 1 ∧ totalCitas citas92 .ambigua = 0 ∧ totalCitas citas92 .fuera = 3 ∧
    totalRojas citas92 = 0 ∧ citas92.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote93 : LoteBien indice parrafos93 citas93 27600 27901 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta93 : totalCitas citas93 .valida = 285 ∧ totalCitas citas93 .derogada = 5 ∧ totalCitas citas93 .inexistente = 0 ∧ totalCitas citas93 .ambigua = 0 ∧ totalCitas citas93 .fuera = 10 ∧
    totalRojas citas93 = 1 ∧ citas93.cuenta (fun _ => true) = 300 := by decide +kernel
theorem lote94 : LoteBien indice parrafos94 citas94 27900 28017 := ⟨by decide +kernel, by decide +kernel⟩
theorem cuenta94 : totalCitas citas94 .valida = 91 ∧ totalCitas citas94 .derogada = 17 ∧ totalCitas citas94 .inexistente = 0 ∧ totalCitas citas94 .ambigua = 0 ∧ totalCitas citas94 .fuera = 8 ∧
    totalRojas citas94 = 0 ∧ citas94.cuenta (fun _ => true) = 116 := by decide +kernel
end Auditoria
