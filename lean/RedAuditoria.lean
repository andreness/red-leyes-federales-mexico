import RedLote1
import RedLote2
import RedLote3
import RedLote4
import RedLote5
import RedLote6
import RedLote7
import RedLote8
import RedLote9
import RedLote10
import RedLote11
import RedLote12

/-!
Archivo generado por scripts/r6_lean.py. Resultado final para toda la red de leyes.
`#print axioms` muestra al compilar de qué depende cada teorema.
-/

set_option maxRecDepth 20000

namespace Auditoria

/-- Todas las piezas: párrafos que citan y citas. -/
noncomputable def lotes : List (Nodos × Citas) := [
  (parrafos1, citas1),
  (parrafos2, citas2),
  (parrafos3, citas3),
  (parrafos4, citas4),
  (parrafos5, citas5),
  (parrafos6, citas6),
  (parrafos7, citas7),
  (parrafos8, citas8),
  (parrafos9, citas9),
  (parrafos10, citas10),
  (parrafos11, citas11),
  (parrafos12, citas12),
  (parrafos13, citas13),
  (parrafos14, citas14),
  (parrafos15, citas15),
  (parrafos16, citas16),
  (parrafos17, citas17),
  (parrafos18, citas18),
  (parrafos19, citas19),
  (parrafos20, citas20),
  (parrafos21, citas21),
  (parrafos22, citas22),
  (parrafos23, citas23),
  (parrafos24, citas24),
  (parrafos25, citas25),
  (parrafos26, citas26),
  (parrafos27, citas27),
  (parrafos28, citas28),
  (parrafos29, citas29),
  (parrafos30, citas30),
  (parrafos31, citas31),
  (parrafos32, citas32),
  (parrafos33, citas33),
  (parrafos34, citas34),
  (parrafos35, citas35),
  (parrafos36, citas36),
  (parrafos37, citas37),
  (parrafos38, citas38),
  (parrafos39, citas39),
  (parrafos40, citas40),
  (parrafos41, citas41),
  (parrafos42, citas42),
  (parrafos43, citas43),
  (parrafos44, citas44),
  (parrafos45, citas45),
  (parrafos46, citas46),
  (parrafos47, citas47),
  (parrafos48, citas48),
  (parrafos49, citas49),
  (parrafos50, citas50),
  (parrafos51, citas51),
  (parrafos52, citas52),
  (parrafos53, citas53),
  (parrafos54, citas54),
  (parrafos55, citas55),
  (parrafos56, citas56),
  (parrafos57, citas57),
  (parrafos58, citas58),
  (parrafos59, citas59),
  (parrafos60, citas60),
  (parrafos61, citas61),
  (parrafos62, citas62),
  (parrafos63, citas63),
  (parrafos64, citas64),
  (parrafos65, citas65),
  (parrafos66, citas66),
  (parrafos67, citas67),
  (parrafos68, citas68),
  (parrafos69, citas69),
  (parrafos70, citas70),
  (parrafos71, citas71),
  (parrafos72, citas72),
  (parrafos73, citas73),
  (parrafos74, citas74),
  (parrafos75, citas75),
  (parrafos76, citas76),
  (parrafos77, citas77),
  (parrafos78, citas78),
  (parrafos79, citas79),
  (parrafos80, citas80),
  (parrafos81, citas81),
  (parrafos82, citas82),
  (parrafos83, citas83),
  (parrafos84, citas84),
  (parrafos85, citas85),
  (parrafos86, citas86),
  (parrafos87, citas87),
  (parrafos88, citas88),
  (parrafos89, citas89),
  (parrafos90, citas90),
  (parrafos91, citas91),
  (parrafos92, citas92),
  (parrafos93, citas93),
  (parrafos94, citas94),
  (parrafos95, citas95)]

theorem lotes_bien : ∀ l ∈ lotes, ∃ a b, LoteBien indice l.1 l.2 a b :=
  List.forall_mem_cons.mpr ⟨⟨_, _, lote1⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote2⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote3⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote4⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote5⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote6⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote7⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote8⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote9⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote10⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote11⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote12⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote13⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote14⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote15⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote16⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote17⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote18⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote19⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote20⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote21⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote22⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote23⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote24⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote25⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote26⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote27⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote28⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote29⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote30⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote31⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote32⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote33⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote34⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote35⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote36⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote37⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote38⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote39⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote40⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote41⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote42⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote43⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote44⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote45⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote46⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote47⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote48⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote49⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote50⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote51⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote52⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote53⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote54⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote55⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote56⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote57⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote58⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote59⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote60⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote61⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote62⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote63⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote64⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote65⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote66⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote67⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote68⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote69⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote70⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote71⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote72⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote73⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote74⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote75⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote76⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote77⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote78⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote79⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote80⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote81⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote82⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote83⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote84⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote85⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote86⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote87⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote88⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote89⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote90⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote91⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote92⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote93⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote94⟩,
  List.forall_mem_cons.mpr ⟨⟨_, _, lote95⟩,
  fun _ h => nomatch h⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩⟩

/-- No hay dos leyes ni dos artículos con el mismo identificador. -/
theorem red_ids_unicos : (indice.lista.map Nodo.id).Nodup := Arbol.sin_repetir indice_ordenado

/-- Todo artículo pertenece a una ley de la lista. -/
theorem red_padres : ∀ n ∈ indice.lista, n.padre = 0 ∨ ∃ p ∈ indice.lista, p.id = n.padre := padres_existen' indice_revisado

/-- Cada cita aparece letra por letra en el párrafo anotado, y ese párrafo es de un artículo de la lista. -/
theorem red_literales : ∀ l ∈ lotes, ∀ c ∈ l.2.lista, ∃ n ∈ l.1.lista, n.id = c.rem.origen ∧ (∃ p ∈ indice.lista, p.id = n.padre) ∧
    ∀ t f : List Nat, (∀ x ∈ t, x < B) → (∀ x ∈ f, x < B) → cod t = n.texto → t.length = n.largo →
      cod f = c.rem.fragmento → f.length = c.rem.largo → Literal t f c.rem.ini :=
  fun l h => let ⟨_, _, L⟩ := lotes_bien l h; L.literales

/-- Todo destino anotado existe. -/
theorem red_destinos : ∀ l ∈ lotes, ∀ c ∈ l.2.lista, ∀ d ∈ c.rem.destinos, ∃ n ∈ indice.lista, n.id = d :=
  fun l h => let ⟨_, _, L⟩ := lotes_bien l h; L.destinos

/-- El resultado de cada cita es el que se calcula con las definiciones. -/
theorem red_clases : ∀ l ∈ lotes, ∀ c ∈ l.2.lista, clasifica indice c.rem = c.clase :=
  fun l h => let ⟨_, _, L⟩ := lotes_bien l h; L.clases

/-- Todo problema «comprobado» apunta a algo derogado o a algo que no está en la lista. -/
theorem red_rojas : ∀ l ∈ lotes, ∀ c ∈ l.2.lista, c.roja = true →
    (∃ d, c.rem.destinos = [d] ∧ derogadoEn indice 12 d = true) ∨
    (c.rem.destinos = [] ∧ ∀ n ∈ indice.lista, n.id ≠ c.rem.buscado) :=
  fun l h => let ⟨_, _, L⟩ := lotes_bien l h; L.rojas indice_ordenado

/-- Los totales que muestra el mapa. -/
theorem red_cuentas :
    (lotes.map (fun l => totalCitas l.2 .valida)).sum = 26082 ∧
    (lotes.map (fun l => totalCitas l.2 .derogada)).sum = 553 ∧
    (lotes.map (fun l => totalCitas l.2 .inexistente)).sum = 214 ∧
    (lotes.map (fun l => totalCitas l.2 .ambigua)).sum = 0 ∧
    (lotes.map (fun l => totalCitas l.2 .fuera)).sum = 1365 ∧
    (lotes.map (fun l => totalRojas l.2)).sum = 442 ∧
    (lotes.map (fun l => l.2.cuenta (fun _ => true))).sum = 28214 := by decide +kernel

#print axioms red_ids_unicos
#print axioms red_padres
#print axioms red_literales
#print axioms red_destinos
#print axioms red_clases
#print axioms red_rojas
#print axioms red_cuentas

end Auditoria
