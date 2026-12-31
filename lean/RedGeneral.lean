import General

/-
Red de leyes. Usa las definiciones de `General.lean`, con una diferencia: aquí hay
un índice de todas las leyes y sus artículos (`idx`) y, aparte, los párrafos que citan (`txt`),
repartidos en lotes para que cada uno se compruebe por separado.
-/

namespace Auditoria

/-- Una cita de la red. `clase` es el resultado que muestra el mapa; `roja`, si lo presenta como problema comprobado. -/
structure Cita where
  rem : Remision
  roja : Bool
  clase : Clase

abbrev Citas := Arbol Cita
def Cita.id (c : Cita) : Nat := c.rem.id

def esProblema : Clase → Bool
  | .derogada | .inexistente => true
  | _ => false

def citaBien (idx txt : Nodos) (c : Cita) : Bool :=
  (match txt.busca Nodo.id c.rem.origen with
    | none => false
    | some n => fragmentoBien n c.rem && existe idx n.padre) &&
  (c.rem.destinos.all (existe idx) &&
  ((c.rem.fuera || (!c.rem.destinos.isEmpty || (!Nat.beq c.rem.buscado 0 && !existe idx c.rem.buscado))) &&
  (decide (clasifica idx c.rem = c.clase) && (!c.roja || esProblema c.clase))))

theorem partesCita {idx txt : Nodos} {cs : Citas} (H : cs.todos (citaBien idx txt) = true) {c : Cita} (hc : c ∈ cs.lista) :
    (∃ n ∈ txt.lista, n.id = c.rem.origen ∧ fragmentoBien n c.rem = true ∧ existe idx n.padre = true) ∧
    (∀ d ∈ c.rem.destinos, existe idx d = true) ∧
    (c.rem.fuera = true ∨ c.rem.destinos ≠ [] ∨ (c.rem.buscado ≠ 0 ∧ existe idx c.rem.buscado = false)) ∧
    clasifica idx c.rem = c.clase ∧ (c.roja = true → esProblema (clasifica idx c.rem) = true) := by
  have h := Arbol.de_todos H c hc
  simp only [citaBien, Bool.and_eq_true] at h
  obtain ⟨h1, h2, h3, h5, h4⟩ := h
  have h5 := of_decide_eq_true h5
  refine ⟨?_, fun d hd => List.all_eq_true.mp h2 d hd, ?_, h5, ?_⟩
  · split at h1
    · simp at h1
    · next n hn =>
      simp only [Bool.and_eq_true] at h1
      exact ⟨n, (Arbol.de_busca hn).1, (Arbol.de_busca hn).2, h1.1, h1.2⟩
  · simp only [Bool.or_eq_true, Bool.and_eq_true, Bool.not_eq_true'] at h3
    rcases h3 with h | h | ⟨h, h'⟩
    · exact .inl h
    · exact .inr (.inl (by intro e; simp [e] at h))
    · exact .inr (.inr ⟨by intro e; simp [e] at h, h'⟩)
  · intro hr
    rw [h5]
    simpa [hr] using h4

/-- Lo que se prueba de cada lote de citas. -/
structure LoteBien (idx txt : Nodos) (cs : Citas) (a b : Nat) : Prop where
  orden : cs.ordenado Cita.id a b = true
  citas : cs.todos (citaBien idx txt) = true

section
variable {idx txt : Nodos} {cs : Citas} {a b : Nat} (L : LoteBien idx txt cs a b)
include L

/-- No hay dos citas con el mismo número, y todas caen en el tramo del lote. -/
theorem LoteBien.unicas : (cs.lista.map Cita.id).Nodup ∧ ∀ c ∈ cs.lista, a < c.id ∧ c.id < b :=
  ⟨Arbol.sin_repetir L.orden, (Arbol.de_ordenado L.orden).1⟩

/-- El fragmento de cada cita aparece letra por letra en su párrafo, y ese párrafo es de un artículo del índice. -/
theorem LoteBien.literales : ∀ c ∈ cs.lista, ∃ n ∈ txt.lista, n.id = c.rem.origen ∧ (∃ p ∈ idx.lista, p.id = n.padre) ∧
    ∀ t f : List Nat, (∀ x ∈ t, x < B) → (∀ x ∈ f, x < B) → cod t = n.texto → t.length = n.largo →
      cod f = c.rem.fragmento → f.length = c.rem.largo → Literal t f c.rem.ini := by
  intro c hc
  obtain ⟨n, hn, e, h, hp⟩ := (partesCita L.citas hc).1
  exact ⟨n, hn, e, de_existe hp, fun t f ht hf => fragmento_literal h t f ht hf⟩

/-- Todos los destinos anotados existen en el índice. -/
theorem LoteBien.destinos : ∀ c ∈ cs.lista, ∀ d ∈ c.rem.destinos, ∃ n ∈ idx.lista, n.id = d :=
  fun _ hc d hd => de_existe ((partesCita L.citas hc).2.1 d hd)

/-- El resultado que muestra el mapa es el que se calcula con las definiciones. -/
theorem LoteBien.clases : ∀ c ∈ cs.lista, clasifica idx c.rem = c.clase :=
  fun _ hc => (partesCita L.citas hc).2.2.2.1

/-- Lo que se presenta como problema comprobado está derogado (o su ley lo está) o no existe en el índice. -/
theorem LoteBien.rojas {x y : Nat} (O : idx.ordenado Nodo.id x y = true) : ∀ c ∈ cs.lista, c.roja = true →
    (∃ d, c.rem.destinos = [d] ∧ derogadoEn idx 12 d = true) ∨
    (c.rem.destinos = [] ∧ ∀ n ∈ idx.lista, n.id ≠ c.rem.buscado) := by
  intro c hc hr
  obtain ⟨_, _, h3, _, h4⟩ := partesCita L.citas hc
  have h := h4 hr
  unfold clasifica at h
  cases hf : c.rem.fuera <;> rw [hf] at h
  · simp only [Bool.cond_false] at h
    split at h
    · next e =>
      refine .inr ⟨e, ?_⟩
      rcases h3 with g | g | g
      · simp [hf] at g
      · exact absurd e g
      · exact de_no_existe O g.2
    · next d e =>
      refine .inl ⟨d, e, ?_⟩
      cases hd : derogadoEn idx 12 d
      · rw [hd] at h; simp [esProblema] at h
      · rfl
    · simp [esProblema] at h
  · simp [esProblema] at h
end

def totalCitas (cs : Citas) (k : Clase) : Nat := cs.cuenta (fun c => decide (c.clase = k))
def totalRojas (cs : Citas) : Nat := cs.cuenta (fun c => c.roja)

/-- Une la comprobación de dos ramas del árbol y de su nodo. -/
theorem Arbol.une {α : Type} {p : α → Bool} {i d : Arbol α} {x : α} (hi : i.todos p = true) (hx : p x = true) (hd : d.todos p = true) :
    (Arbol.nodo i x d).todos p = true := by simp [Arbol.todos, hi, hx, hd]

end Auditoria
