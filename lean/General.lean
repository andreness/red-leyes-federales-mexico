/-
Etapa 4. Definiciones y teoremas generales, en Lean 4 sin Mathlib. No dependen de los datos.

Los textos y los identificadores se guardan como números: cada letra es un
dígito en base 2^21, que alcanza para cualquier carácter Unicode. `cod_inj`
prueba que dos textos de igual largo con el mismo número son el mismo texto.
-/

namespace Auditoria

/-! ## 1. Definiciones -/

/-- Una letra es un dígito en base `B`. -/
abbrev B : Nat := 2097152

/-- Número que representa un texto (lista de códigos Unicode). -/
def cod : List Nat → Nat
  | [] => 0
  | c :: cs => c + B * cod cs

structure Nodo where
  id : Nat
  padre : Nat          -- 0 si es la raíz
  derogado : Bool
  largo : Nat
  texto : Nat

structure Remision where
  id : Nat
  origen : Nat
  ini : Nat
  largo : Nat
  fragmento : Nat
  fuera : Bool         -- cita a otra ley
  destinos : List Nat
  buscado : Nat        -- identificador que se buscó y no se halló; 0 si no aplica

inductive Arbol (α : Type) where
  | vacio : Arbol α
  | nodo : Arbol α → α → Arbol α → Arbol α

namespace Arbol
variable {α : Type}

def lista : Arbol α → List α
  | vacio => []
  | nodo i x d => i.lista ++ x :: d.lista

def todos (p : α → Bool) : Arbol α → Bool
  | vacio => true
  | nodo i x d => p x && (i.todos p && d.todos p)

def cuenta (p : α → Bool) : Arbol α → Nat
  | vacio => 0
  | nodo i x d => i.cuenta p + (bif p x then 1 else 0) + d.cuenta p

/-- Claves en orden estrictamente creciente, todas entre `a` y `b`. -/
def ordenado (k : α → Nat) : Arbol α → Nat → Nat → Bool
  | vacio, _, _ => true
  | nodo i x d, a, b => Nat.blt a (k x) && (Nat.blt (k x) b && (i.ordenado k a (k x) && d.ordenado k (k x) b))

def busca (k : α → Nat) (v : Nat) : Arbol α → Option α
  | vacio => none
  | nodo i x d => bif Nat.beq v (k x) then some x else bif Nat.blt v (k x) then i.busca k v else d.busca k v

end Arbol

abbrev Nodos := Arbol Nodo
abbrev Remisiones := Arbol Remision

def existe (ns : Nodos) (v : Nat) : Bool := (ns.busca Nodo.id v).isSome

/-- El nodo o alguno de los que lo contienen está marcado como derogado. -/
def derogadoEn (ns : Nodos) : Nat → Nat → Bool
  | 0, _ => false
  | pasos + 1, v => match ns.busca Nodo.id v with
    | none => false
    | some n => n.derogado || derogadoEn ns pasos n.padre

inductive Clase where
  | valida | derogada | inexistente | ambigua | fuera
  deriving DecidableEq, Repr

def clasifica (ns : Nodos) (r : Remision) : Clase :=
  bif r.fuera then .fuera else match r.destinos with
    | [] => .inexistente
    | [d] => bif derogadoEn ns 12 d then .derogada else .valida
    | _ :: _ :: _ => .ambigua

def nodoBien (ns : Nodos) (n : Nodo) : Bool := Nat.beq n.padre 0 || existe ns n.padre

def fragmentoBien (n : Nodo) (r : Remision) : Bool :=
  Nat.ble (r.ini + r.largo) n.largo && Nat.beq (n.texto / B ^ r.ini % B ^ r.largo) r.fragmento

def remisionBien (ns : Nodos) (r : Remision) : Bool :=
  (match ns.busca Nodo.id r.origen with
    | none => false
    | some n => fragmentoBien n r) &&
  (r.destinos.all (existe ns) &&
  -- sin destino y dentro del alcance: consta qué se buscó, y no está
  (r.fuera || !r.destinos.isEmpty || (!Nat.beq r.buscado 0 && !existe ns r.buscado)))

/-! ## 2. Teoremas generales: qué significa que cada comprobación dé `true` -/

namespace Arbol
variable {α : Type}

theorem de_todos {p : α → Bool} : ∀ {a : Arbol α}, a.todos p = true → ∀ x ∈ a.lista, p x = true
  | vacio, _, x, hx => by simp [lista] at hx
  | nodo i y d, h, x, hx => by
    simp only [todos, Bool.and_eq_true] at h
    simp only [lista, List.mem_append, List.mem_cons] at hx
    rcases hx with hx | rfl | hx
    · exact de_todos h.2.1 x hx
    · exact h.1
    · exact de_todos h.2.2 x hx

theorem de_ordenado {k : α → Nat} : ∀ {t : Arbol α} {a b : Nat}, t.ordenado k a b = true →
    (∀ x ∈ t.lista, a < k x ∧ k x < b) ∧ t.lista.Pairwise (fun x y => k x < k y)
  | vacio, _, _, _ => by simp [lista]
  | nodo i y d, a, b, h => by
    simp only [ordenado, Bool.and_eq_true, Nat.blt_eq] at h
    obtain ⟨h1, h2, h3, h4⟩ := h
    have ⟨ri, pi⟩ := de_ordenado h3
    have ⟨rd, pd⟩ := de_ordenado h4
    constructor
    · intro x hx
      simp only [lista, List.mem_append, List.mem_cons] at hx
      rcases hx with hx | rfl | hx
      · have := ri x hx; omega
      · exact ⟨h1, h2⟩
      · have := rd x hx; omega
    · simp only [lista, List.pairwise_append, List.pairwise_cons, List.mem_cons]
      refine ⟨pi, ⟨fun x hx => (rd x hx).1, pd⟩, ?_⟩
      intro x hx z hz
      have h5 := ri x hx
      rcases hz with rfl | hz
      · exact h5.2
      · have := rd z hz; omega

theorem sin_repetir {k : α → Nat} {t : Arbol α} {a b : Nat} (h : t.ordenado k a b = true) :
    (t.lista.map k).Nodup := by
  rw [List.nodup_iff_pairwise_ne, List.pairwise_map]
  exact (de_ordenado h).2.imp (fun h => Nat.ne_of_lt h)

theorem de_busca {k : α → Nat} {v : Nat} : ∀ {t : Arbol α} {x : α}, t.busca k v = some x → x ∈ t.lista ∧ k x = v
  | vacio, _, h => by simp [busca] at h
  | nodo i y d, x, h => by
    simp only [busca, cond_eq_ite] at h
    simp only [lista, List.mem_append, List.mem_cons]
    split at h
    · next e => cases h; exact ⟨.inr (.inl rfl), (Nat.eq_of_beq_eq_true e).symm⟩
    · split at h
      · exact ⟨.inl (de_busca h).1, (de_busca h).2⟩
      · exact ⟨.inr (.inr (de_busca h).1), (de_busca h).2⟩

theorem busca_halla {k : α → Nat} : ∀ {t : Arbol α} {a b : Nat}, t.ordenado k a b = true →
    ∀ x ∈ t.lista, t.busca k (k x) = some x
  | vacio, _, _, _, x, hx => by simp [lista] at hx
  | nodo i y d, a, b, h, x, hx => by
    simp only [ordenado, Bool.and_eq_true, Nat.blt_eq] at h
    obtain ⟨_, _, h3, h4⟩ := h
    simp only [lista, List.mem_append, List.mem_cons] at hx
    simp only [busca, cond_eq_ite]
    rcases hx with hx | rfl | hx
    · have := ((de_ordenado h3).1 x hx).2
      have e : ¬ (Nat.beq (k x) (k y) = true) := fun e => by have := Nat.eq_of_beq_eq_true e; omega
      have l : Nat.blt (k x) (k y) = true := by rw [Nat.blt_eq]; exact this
      rw [ite_eq_right e, ite_eq_left l]; exact busca_halla h3 x hx
    · simp
    · have := ((de_ordenado h4).1 x hx).1
      have e : ¬ (Nat.beq (k x) (k y) = true) := fun e => by have := Nat.eq_of_beq_eq_true e; omega
      have l : ¬ (Nat.blt (k x) (k y) = true) := by rw [Nat.blt_eq]; omega
      rw [ite_eq_right e, ite_eq_right l]; exact busca_halla h4 x hx

end Arbol

theorem de_existe {ns : Nodos} {v : Nat} (h : existe ns v = true) : ∃ n ∈ ns.lista, n.id = v := by
  unfold existe at h
  obtain ⟨n, hn⟩ := Option.isSome_iff_exists.mp h
  exact ⟨n, Arbol.de_busca hn⟩

theorem de_no_existe {ns : Nodos} {a b v : Nat} (o : ns.ordenado Nodo.id a b = true) (h : existe ns v = false) :
    ∀ n ∈ ns.lista, n.id ≠ v := by
  intro n hn e
  have := Arbol.busca_halla o n hn
  rw [e] at this
  simp [existe, this] at h

theorem cod_quita : ∀ (t : List Nat) (i : Nat), (∀ c ∈ t, c < B) → cod t / B ^ i = cod (t.drop i)
  | t, 0, _ => by simp
  | [], i + 1, _ => by simp [cod]
  | c :: t, i + 1, h => by
    have hc : c < B := h c (by simp)
    rw [Nat.pow_succ, Nat.mul_comm, ← Nat.div_div_eq_div_mul, List.drop_succ_cons]
    have : cod (c :: t) / B = cod t := by
      simp only [cod]
      rw [Nat.add_mul_div_left _ _ (by decide : 0 < B), Nat.div_eq_of_lt hc, Nat.zero_add]
    rw [this]
    exact cod_quita t i (fun x hx => h x (by simp [hx]))

theorem cod_toma : ∀ (t : List Nat) (n : Nat), (∀ c ∈ t, c < B) → cod t % B ^ n = cod (t.take n)
  | t, 0, _ => by simp [cod, Nat.mod_one]
  | [], n + 1, _ => by simp [cod]
  | c :: t, n + 1, h => by
    have hc : c < B := h c (by simp)
    have ih := cod_toma t n (fun x hx => h x (by simp [hx]))
    simp only [cod, List.take_succ_cons]
    rw [← ih, Nat.pow_succ, Nat.mul_comm (B ^ n) B, Nat.mod_mul,
      Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt hc,
      Nat.add_mul_div_left _ _ (by decide : 0 < B), Nat.div_eq_of_lt hc, Nat.zero_add]

/-- Dos textos de igual largo con el mismo número son el mismo texto. -/
theorem cod_inj : ∀ (s t : List Nat), (∀ c ∈ s, c < B) → (∀ c ∈ t, c < B) → s.length = t.length →
    cod s = cod t → s = t
  | [], [], _, _, _, _ => rfl
  | [], _ :: _, _, _, l, _ => by simp at l
  | _ :: _, [], _, _, l, _ => by simp at l
  | a :: s, b :: t, hs, ht, l, h => by
    have ha : a < 2097152 := hs a (by simp)
    have hb : b < 2097152 := ht b (by simp)
    simp only [cod, B] at h
    have e1 : a = b := by omega
    have e2 : cod s = cod t := by omega
    rw [e1, cod_inj s t (fun x hx => hs x (by simp [hx])) (fun x hx => ht x (by simp [hx])) (by simpa using l) e2]

/-- `f` aparece letra por letra en `t` a partir de la posición `ini`. -/
def Literal (t f : List Nat) (ini : Nat) : Prop := (t.drop ini).take f.length = f

/-- Si la comprobación numérica da `true`, el fragmento es literal. -/
theorem fragmento_literal {n : Nodo} {r : Remision} (h : fragmentoBien n r = true)
    (t f : List Nat) (ht : ∀ c ∈ t, c < B) (hf : ∀ c ∈ f, c < B)
    (t1 : cod t = n.texto) (t2 : t.length = n.largo) (f1 : cod f = r.fragmento) (f2 : f.length = r.largo) :
    Literal t f r.ini := by
  simp only [fragmentoBien, Bool.and_eq_true] at h
  have h1 := Nat.le_of_ble_eq_true h.1
  have h2 := Nat.eq_of_beq_eq_true h.2
  have hd : ∀ c ∈ t.drop r.ini, c < B := fun c hc => ht c (List.mem_of_mem_drop hc)
  unfold Literal
  apply cod_inj _ _ (fun c hc => hd c (List.mem_of_mem_take hc)) hf
  · simp only [List.length_take, List.length_drop]; omega
  · rw [f2, ← cod_toma _ _ hd, ← cod_quita t _ ht, t1, f1]; exact h2

theorem padres_existen' {ns : Nodos} (H : ns.todos (nodoBien ns) = true) :
    ∀ n ∈ ns.lista, n.padre = 0 ∨ ∃ p ∈ ns.lista, p.id = n.padre := by
  intro n hn
  have h := Arbol.de_todos H n hn
  simp only [nodoBien, Bool.or_eq_true] at h
  exact h.imp Nat.eq_of_beq_eq_true de_existe

theorem partes {ns : Nodos} {rs : Remisiones} (H : rs.todos (remisionBien ns) = true) {r : Remision} (hr : r ∈ rs.lista) :
    (∃ n ∈ ns.lista, n.id = r.origen ∧ fragmentoBien n r = true) ∧ (∀ d ∈ r.destinos, existe ns d = true) ∧
    (r.fuera = true ∨ r.destinos ≠ [] ∨ (r.buscado ≠ 0 ∧ existe ns r.buscado = false)) := by
  have h := Arbol.de_todos H r hr
  simp only [remisionBien, Bool.and_eq_true] at h
  obtain ⟨h1, h2, h3⟩ := h
  refine ⟨?_, fun d hd => List.all_eq_true.mp h2 d hd, ?_⟩
  · split at h1
    · simp at h1
    · next n hn => exact ⟨n, (Arbol.de_busca hn).1, (Arbol.de_busca hn).2, h1⟩
  · simp only [Bool.or_eq_true, Bool.and_eq_true, Bool.not_eq_true'] at h3
    rcases h3 with (h | h) | ⟨h, h'⟩
    · exact .inl h
    · exact .inr (.inl (by intro e; simp [e] at h))
    · exact .inr (.inr ⟨by intro e; simp [e] at h, h'⟩)

/-- El fragmento de cada remisión aparece letra por letra en su nodo de origen, en la posición indicada. -/
theorem fragmentos_literales' {ns : Nodos} {rs : Remisiones} (H : rs.todos (remisionBien ns) = true) : ∀ r ∈ rs.lista, ∃ n ∈ ns.lista, n.id = r.origen ∧
    ∀ t f : List Nat, (∀ c ∈ t, c < B) → (∀ c ∈ f, c < B) → cod t = n.texto → t.length = n.largo →
      cod f = r.fragmento → f.length = r.largo → Literal t f r.ini := by
  intro r hr
  obtain ⟨n, hn, e, h⟩ := (partes H hr).1
  exact ⟨n, hn, e, fun t f ht hf => fragmento_literal h t f ht hf⟩

/-- Todos los destinos anotados existen. -/
theorem destinos_existen' {ns : Nodos} {rs : Remisiones} (H : rs.todos (remisionBien ns) = true) : ∀ r ∈ rs.lista, ∀ d ∈ r.destinos, ∃ n ∈ ns.lista, n.id = d :=
  fun _ hr d hd => de_existe ((partes H hr).2.1 d hd)

/-- En las remisiones «inexistentes», el identificador buscado no es el de ningún nodo. -/
theorem inexistentes_no_estan' {ns : Nodos} {rs : Remisiones} {a b : Nat} (O : ns.ordenado Nodo.id a b = true)
    (H : rs.todos (remisionBien ns) = true) : ∀ r ∈ rs.lista, clasifica ns r = .inexistente →
    r.buscado ≠ 0 ∧ ∀ n ∈ ns.lista, n.id ≠ r.buscado := by
  intro r hr hc
  rcases (partes H hr).2.2 with h | h | h
  · simp [clasifica, h] at hc
  · unfold clasifica at hc
    cases hf : r.fuera <;> rw [hf] at hc
    · simp only [Bool.cond_false] at hc
      split at hc
      · next e => exact absurd e h
      · cases hd : derogadoEn ns 12 _ <;> rw [hd] at hc <;> simp at hc
      · simp at hc
    · simp at hc
  · exact ⟨h.1, de_no_existe O h.2⟩

/-- «Válida» significa: dentro del alcance, con un solo destino, que existe y no está derogado
(ni él ni lo que lo contiene). -/
theorem validas' {ns : Nodos} {rs : Remisiones} (H : rs.todos (remisionBien ns) = true) : ∀ r ∈ rs.lista, clasifica ns r = .valida →
    r.fuera = false ∧ ∃ d, r.destinos = [d] ∧ (∃ n ∈ ns.lista, n.id = d) ∧ derogadoEn ns 12 d = false := by
  intro r hr hc
  unfold clasifica at hc
  cases hf : r.fuera <;> rw [hf] at hc
  · simp only [Bool.cond_false] at hc
    split at hc
    · simp at hc
    · next d e =>
      refine ⟨rfl, d, e, destinos_existen' H r hr d (by simp [e]), ?_⟩
      cases hd : derogadoEn ns 12 d
      · rfl
      · rw [hd] at hc; simp at hc
    · simp at hc
  · simp at hc

def total (ns : Nodos) (rs : Remisiones) (c : Clase) : Nat := rs.cuenta (fun r => decide (clasifica ns r = c))

/-- Cota mayor que cualquier identificador (hasta 100 letras). -/
def tope : Nat := B ^ 100

end Auditoria
