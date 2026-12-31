import RedCarga

/-! Archivo generado por scripts/r6_lean.py: todas las leyes y sus artículos. -/

set_option Elab.async false
cargar_indice "datos/red/lean/indice.json" 5

namespace Auditoria
theorem indice_ordenado : indice.ordenado Nodo.id 0 tope = true := by decide +kernel
theorem rama0_bien : rama0.todos (nodoBien indice) = true := by decide +kernel
theorem rama1_bien : rama1.todos (nodoBien indice) = true := by decide +kernel
theorem rama2_bien : rama2.todos (nodoBien indice) = true := by decide +kernel
theorem rama3_bien : rama3.todos (nodoBien indice) = true := by decide +kernel
theorem rama4_bien : rama4.todos (nodoBien indice) = true := by decide +kernel
theorem rama5_bien : rama5.todos (nodoBien indice) = true := by decide +kernel
theorem rama6_bien : rama6.todos (nodoBien indice) = true := by decide +kernel
theorem rama7_bien : rama7.todos (nodoBien indice) = true := by decide +kernel
theorem rama8_bien : rama8.todos (nodoBien indice) = true := by decide +kernel
theorem rama9_bien : rama9.todos (nodoBien indice) = true := by decide +kernel
theorem rama10_bien : rama10.todos (nodoBien indice) = true := by decide +kernel
theorem rama11_bien : rama11.todos (nodoBien indice) = true := by decide +kernel
theorem rama12_bien : rama12.todos (nodoBien indice) = true := by decide +kernel
theorem rama13_bien : rama13.todos (nodoBien indice) = true := by decide +kernel
theorem rama14_bien : rama14.todos (nodoBien indice) = true := by decide +kernel
theorem rama15_bien : rama15.todos (nodoBien indice) = true := by decide +kernel
theorem rama16_bien : rama16.todos (nodoBien indice) = true := by decide +kernel
theorem rama17_bien : rama17.todos (nodoBien indice) = true := by decide +kernel
theorem rama18_bien : rama18.todos (nodoBien indice) = true := by decide +kernel
theorem rama19_bien : rama19.todos (nodoBien indice) = true := by decide +kernel
theorem rama20_bien : rama20.todos (nodoBien indice) = true := by decide +kernel
theorem rama21_bien : rama21.todos (nodoBien indice) = true := by decide +kernel
theorem rama22_bien : rama22.todos (nodoBien indice) = true := by decide +kernel
theorem rama23_bien : rama23.todos (nodoBien indice) = true := by decide +kernel
theorem rama24_bien : rama24.todos (nodoBien indice) = true := by decide +kernel
theorem rama25_bien : rama25.todos (nodoBien indice) = true := by decide +kernel
theorem rama26_bien : rama26.todos (nodoBien indice) = true := by decide +kernel
theorem rama27_bien : rama27.todos (nodoBien indice) = true := by decide +kernel
theorem rama28_bien : rama28.todos (nodoBien indice) = true := by decide +kernel
theorem rama29_bien : rama29.todos (nodoBien indice) = true := by decide +kernel
theorem rama30_bien : rama30.todos (nodoBien indice) = true := by decide +kernel
theorem rama31_bien : rama31.todos (nodoBien indice) = true := by decide +kernel
theorem eje1_0_bien : nodoBien indice eje1_0 = true := by decide +kernel
theorem eje1_1_bien : nodoBien indice eje1_1 = true := by decide +kernel
theorem eje1_2_bien : nodoBien indice eje1_2 = true := by decide +kernel
theorem eje1_3_bien : nodoBien indice eje1_3 = true := by decide +kernel
theorem eje1_4_bien : nodoBien indice eje1_4 = true := by decide +kernel
theorem eje1_5_bien : nodoBien indice eje1_5 = true := by decide +kernel
theorem eje1_6_bien : nodoBien indice eje1_6 = true := by decide +kernel
theorem eje1_7_bien : nodoBien indice eje1_7 = true := by decide +kernel
theorem eje1_8_bien : nodoBien indice eje1_8 = true := by decide +kernel
theorem eje1_9_bien : nodoBien indice eje1_9 = true := by decide +kernel
theorem eje1_10_bien : nodoBien indice eje1_10 = true := by decide +kernel
theorem eje1_11_bien : nodoBien indice eje1_11 = true := by decide +kernel
theorem eje1_12_bien : nodoBien indice eje1_12 = true := by decide +kernel
theorem eje1_13_bien : nodoBien indice eje1_13 = true := by decide +kernel
theorem eje1_14_bien : nodoBien indice eje1_14 = true := by decide +kernel
theorem eje1_15_bien : nodoBien indice eje1_15 = true := by decide +kernel
theorem eje2_0_bien : nodoBien indice eje2_0 = true := by decide +kernel
theorem eje2_1_bien : nodoBien indice eje2_1 = true := by decide +kernel
theorem eje2_2_bien : nodoBien indice eje2_2 = true := by decide +kernel
theorem eje2_3_bien : nodoBien indice eje2_3 = true := by decide +kernel
theorem eje2_4_bien : nodoBien indice eje2_4 = true := by decide +kernel
theorem eje2_5_bien : nodoBien indice eje2_5 = true := by decide +kernel
theorem eje2_6_bien : nodoBien indice eje2_6 = true := by decide +kernel
theorem eje2_7_bien : nodoBien indice eje2_7 = true := by decide +kernel
theorem eje3_0_bien : nodoBien indice eje3_0 = true := by decide +kernel
theorem eje3_1_bien : nodoBien indice eje3_1 = true := by decide +kernel
theorem eje3_2_bien : nodoBien indice eje3_2 = true := by decide +kernel
theorem eje3_3_bien : nodoBien indice eje3_3 = true := by decide +kernel
theorem eje4_0_bien : nodoBien indice eje4_0 = true := by decide +kernel
theorem eje4_1_bien : nodoBien indice eje4_1 = true := by decide +kernel
theorem eje5_0_bien : nodoBien indice eje5_0 = true := by decide +kernel
theorem indice_revisado : indice.todos (nodoBien indice) = true := (Arbol.une (Arbol.une (Arbol.une (Arbol.une (Arbol.une rama0_bien eje1_0_bien rama1_bien) eje2_0_bien (Arbol.une rama2_bien eje1_1_bien rama3_bien)) eje3_0_bien (Arbol.une (Arbol.une rama4_bien eje1_2_bien rama5_bien) eje2_1_bien (Arbol.une rama6_bien eje1_3_bien rama7_bien))) eje4_0_bien (Arbol.une (Arbol.une (Arbol.une rama8_bien eje1_4_bien rama9_bien) eje2_2_bien (Arbol.une rama10_bien eje1_5_bien rama11_bien)) eje3_1_bien (Arbol.une (Arbol.une rama12_bien eje1_6_bien rama13_bien) eje2_3_bien (Arbol.une rama14_bien eje1_7_bien rama15_bien)))) eje5_0_bien (Arbol.une (Arbol.une (Arbol.une (Arbol.une rama16_bien eje1_8_bien rama17_bien) eje2_4_bien (Arbol.une rama18_bien eje1_9_bien rama19_bien)) eje3_2_bien (Arbol.une (Arbol.une rama20_bien eje1_10_bien rama21_bien) eje2_5_bien (Arbol.une rama22_bien eje1_11_bien rama23_bien))) eje4_1_bien (Arbol.une (Arbol.une (Arbol.une rama24_bien eje1_12_bien rama25_bien) eje2_6_bien (Arbol.une rama26_bien eje1_13_bien rama27_bien)) eje3_3_bien (Arbol.une (Arbol.une rama28_bien eje1_14_bien rama29_bien) eje2_7_bien (Arbol.une rama30_bien eje1_15_bien rama31_bien)))))
end Auditoria
