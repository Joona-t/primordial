-- SPDX-License-Identifier: AGPL-3.0-or-later
import Init
/-!
Mechanized Lean 4 durability, replay, detached-call, outbox, and typed-boundary
invariants for Primordial's schema-2 journal (`durable.rs` / `general_runtime.py`).

Proves nine operational invariants over multi-step traces (`Reachable`) from
a fresh store (`initState maxCalls`):
  1. `foreign_at_most_once`
  2. `replay_determinism_no_reexecution`
  3. `live_holder_no_duplicate_model_call`
  4. `call_budget_soundness`
  5. `detached_call_zero_loss`
  6. `outbox_exact_once_publication`
  7. `typed_boundary_soundness`
  8. `foreign_never_model_retried`
  9. `events_append_only_monotonic`
-/

namespace PrimordialDurability

abbrev Addr := String
abbrev Holder := Nat

inductive OpKind where
  | modelCall
  | foreignCall
  | publish
  deriving DecidableEq, Repr

/-- Closed Primordial data types (including row-typed records and tagged unions)
    plus opaque host handles (`Artifact`, `Recovery`, `Receipt`, `Child`). -/
inductive Ty where
  | i64
  | bool
  | text
  | unit
  | list (elem : Ty)
  | pair (fst snd : Ty)
  | recordNil
  | recordCons (label : String) (head tail : Ty)
  | unionNil
  | unionCons (tag : String) (payload rest : Ty)
  | opaqueHandle
  deriving DecidableEq, Repr

/-- Runtime values crossing the durable journal and typed model boundary. -/
inductive Val where
  | vInt (n : Int)
  | vBool (b : Bool)
  | vText (id : Nat)
  | vUnit
  | vList (xs : List Val)
  | vPair (a b : Val)
  | vRecordNil
  | vRecordCons (label : String) (val rest : Val)
  | vUnion (tag : String) (payload : Val)
  | vOk (v : Val)
  | vErr (code : String)
  | vOpaque (handleId : Nat)

/-- Static non-opaque predicate enforced by `checker.py` and `verify.rs` on `derive_typed<T>`. -/
def NoOpaque : Ty → Prop
  | .i64 => True
  | .bool => True
  | .text => True
  | .unit => True
  | .list e => NoOpaque e
  | .pair a b => NoOpaque a ∧ NoOpaque b
  | .recordNil => True
  | .recordCons _ h t => NoOpaque h ∧ NoOpaque t
  | .unionNil => True
  | .unionCons _ p r => NoOpaque p ∧ NoOpaque r
  | .opaqueHandle => False

/-- Value-level absence of opaque handles (a model answer can never fabricate authority handles). -/
def NoOpaqueVal : Val → Prop
  | .vInt _ => True
  | .vBool _ => True
  | .vText _ => True
  | .vUnit => True
  | .vList xs => ∀ x, x ∈ xs → NoOpaqueVal x
  | .vPair a b => NoOpaqueVal a ∧ NoOpaqueVal b
  | .vRecordNil => True
  | .vRecordCons _ v r => NoOpaqueVal v ∧ NoOpaqueVal r
  | .vUnion _ p => NoOpaqueVal p
  | .vOk v => NoOpaqueVal v
  | .vErr _ => True
  | .vOpaque _ => False

/-- Strict boundary typing predicate (`decode_typed_value` with zero coercion). -/
def WellTyped : Ty → Val → Prop
  | .i64, .vInt _ => True
  | .bool, .vBool _ => True
  | .text, .vText _ => True
  | .unit, .vUnit => True
  | .list e, .vList xs => ∀ x, x ∈ xs → WellTyped e x
  | .pair a b, .vPair va vb => WellTyped a va ∧ WellTyped b vb
  | .recordNil, .vRecordNil => True
  | .recordCons lbl ht tt, .vRecordCons vlbl hv tv => lbl = vlbl ∧ WellTyped ht hv ∧ WellTyped tt tv
  | .unionCons tag pt rt, .vUnion vtag pv => (tag = vtag ∧ WellTyped pt pv) ∨ WellTyped rt (.vUnion vtag pv)
  | .opaqueHandle, .vOpaque _ => True
  | _, _ => False

/-- Every `derive_typed<T>` committed result is `Outcome<T>`: `Ok(v)` with `WellTyped T v`, or `Err(code)`. -/
def OutcomeTyped (t : Ty) (v : Val) : Prop :=
  (∃ x, v = .vOk x ∧ WellTyped t x) ∨ (∃ code, v = .vErr code)

theorem wellTyped_noOpaque_val : ∀ {t : Ty} {v : Val}, NoOpaque t → WellTyped t v → NoOpaqueVal v := by
  intro t v
  induction t generalizing v with
  | i64 =>
    cases v <;> intro _ hw <;> simp [WellTyped, NoOpaqueVal] at hw ⊢
  | bool =>
    cases v <;> intro _ hw <;> simp [WellTyped, NoOpaqueVal] at hw ⊢
  | text =>
    cases v <;> intro _ hw <;> simp [WellTyped, NoOpaqueVal] at hw ⊢
  | unit =>
    cases v <;> intro _ hw <;> simp [WellTyped, NoOpaqueVal] at hw ⊢
  | opaqueHandle =>
    intro hno _; exact False.elim hno
  | list e ih =>
    cases v with
    | vList xs =>
      intro hno hw
      simp only [NoOpaqueVal]
      intro x hx
      exact ih hno (hw x hx)
    | _ => intro _ hw; exact False.elim hw
  | pair a b iha ihb =>
    cases v with
    | vPair va vb =>
      intro hno hw
      simp only [NoOpaqueVal]
      exact ⟨iha hno.1 hw.1, ihb hno.2 hw.2⟩
    | _ => intro _ hw; exact False.elim hw
  | recordNil =>
    cases v <;> intro _ hw <;> simp [WellTyped, NoOpaqueVal] at hw ⊢
  | recordCons _ ht tt ihh iht =>
    cases v with
    | vRecordCons _ hv tv =>
      intro hno hw
      simp only [NoOpaqueVal]
      exact ⟨ihh hno.1 hw.2.1, iht hno.2 hw.2.2⟩
    | _ => intro _ hw; exact False.elim hw
  | unionNil =>
    cases v <;> intro _ hw <;> exact False.elim hw
  | unionCons _ pt rt ihp ihr =>
    cases v with
    | vUnion _ pv =>
      intro hno hw
      cases hw with
      | inl h =>
        simp only [NoOpaqueVal]
        exact ihp hno.1 h.2
      | inr h =>
        exact ihr hno.2 h
    | _ => intro _ hw; exact False.elim hw

structure IntentEntry where
  addr : Addr
  kind : OpKind
  holder : Holder
  isRetry : Bool
  deriving DecidableEq, Repr

structure EventEntry where
  addr : Addr
  kind : OpKind
  inputHash : Nat
  targetTy : Option Ty
  result : Val

structure OutboxEntry where
  addr : Addr
  artifactId : Nat
  deriving DecidableEq, Repr

inductive DetachedStatus where
  | none
  | pending (worker : Holder)
  | answered (val : Val)
  | faulted

/-- Matches `row_settles` in `durable.rs` and `_row_settles` in `general_runtime.py`. -/
def settles (st : DetachedStatus) (alive : Holder → Bool) : Prop :=
  (∃ v, st = .answered v) ∨ (∃ w, st = .pending w ∧ alive w = true)

structure JournalState where
  intents : List IntentEntry
  events : List EventEntry
  outbox : List OutboxEntry
  detached : Addr → DetachedStatus
  foreignExecs : Addr → Nat
  modelExecs : Addr → Nat
  totalExecs : Nat
  maxCalls : Nat
  alive : Holder → Bool

def initState (maxCalls : Nat) (alive : Holder → Bool) : JournalState :=
  { intents := []
    events := []
    outbox := []
    detached := fun _ => .none
    foreignExecs := fun _ => 0
    modelExecs := fun _ => 0
    totalExecs := 0
    maxCalls := maxCalls
    alive := alive }

def hasEvent (s : JournalState) (a : Addr) : Prop :=
  ∃ e, e ∈ s.events ∧ e.addr = a

def hasIntent (s : JournalState) (a : Addr) : Prop :=
  ∃ i, i ∈ s.intents ∧ i.addr = a

def hasOutbox (s : JournalState) (a : Addr) : Prop :=
  ∃ o, o ∈ s.outbox ∧ o.addr = a

/-- Most recent intent/marker row for `a` (`intents` prepends newest at head). -/
def latestIntent (intents : List IntentEntry) (a : Addr) : Option IntentEntry :=
  intents.find? (fun i => i.addr == a)

/-- Latest holder recorded on the most recent intent/marker row for `a`. -/
def latestHolder (intents : List IntentEntry) (a : Addr) : Option Holder :=
  match latestIntent intents a with
  | some entry => some entry.holder
  | none => Option.none

private theorem latestIntent_mem_and_addr {intents : List IntentEntry} {a : Addr} {entry : IntentEntry}
    (h : latestIntent intents a = some entry) :
    entry ∈ intents ∧ entry.addr = a := by
  unfold latestIntent at h
  induction intents with
  | nil => simp [List.find?] at h
  | cons hd tl ih =>
    simp only [List.find?] at h
    cases hcmp : (hd.addr == a) with
    | true =>
      rw [hcmp] at h
      injection h with heq
      subst heq
      exact ⟨List.Mem.head _, beq_iff_eq.mp hcmp⟩
    | false =>
      rw [hcmp] at h
      have ⟨hm, ha⟩ := ih h
      exact ⟨List.Mem.tail _ hm, ha⟩

/-- Restart-retry guard from `durable.rs::reserve` and `general_runtime.py::_derive`:
    requires no committed event, an existing `.modelCall` intent whose latest holder is dead,
    no settled detached worker row, and remaining call budget. -/
def CanRestartRetry (s : JournalState) (a : Addr) : Prop :=
  ¬ hasEvent s a ∧
  (∃ entry, latestIntent s.intents a = some entry ∧ entry.kind = .modelCall ∧ s.alive entry.holder = false) ∧
  ¬ settles (s.detached a) s.alive ∧
  s.intents.length < s.maxCalls

def updateFn {α : Type} (f : Addr → α) (a : Addr) (v : α) : Addr → α :=
  fun x => if x = a then v else f x

/-- Small-step operational semantics of Primordial's schema-2 durable journal. -/
inductive Step : JournalState → JournalState → Prop where
  | reserveForeign (s : JournalState) (a : Addr) (h : Holder)
      (hNoEv : ¬ hasEvent s a)
      (hNoInt : ¬ hasIntent s a)
      (hBud : s.intents.length < s.maxCalls) :
      Step s { s with
        intents := { addr := a, kind := .foreignCall, holder := h, isRetry := false } :: s.intents
        foreignExecs := updateFn s.foreignExecs a (s.foreignExecs a + 1)
        totalExecs := s.totalExecs + 1 }

  | commitForeign (s : JournalState) (a : Addr) (inHash : Nat) (v : Val)
      (hNoEv : ¬ hasEvent s a)
      (hHasInt : ∃ i, i ∈ s.intents ∧ i.addr = a ∧ i.kind = .foreignCall) :
      Step s { s with
        events := { addr := a, kind := .foreignCall, inputHash := inHash, targetTy := Option.none, result := v } :: s.events }

  | reserveModel (s : JournalState) (a : Addr) (h : Holder)
      (hNoEv : ¬ hasEvent s a)
      (hNoInt : ¬ hasIntent s a)
      (hBud : s.intents.length < s.maxCalls) :
      Step s { s with
        intents := { addr := a, kind := .modelCall, holder := h, isRetry := false } :: s.intents
        modelExecs := updateFn s.modelExecs a (s.modelExecs a + 1)
        totalExecs := s.totalExecs + 1 }

  | retryModelAfterCrash (s : JournalState) (a : Addr) (newHolder : Holder)
      (hCan : CanRestartRetry s a) :
      Step s { s with
        intents := { addr := a, kind := .modelCall, holder := newHolder, isRetry := true } :: s.intents
        modelExecs := updateFn s.modelExecs a (s.modelExecs a + 1)
        totalExecs := s.totalExecs + 1 }

  | retryModelInProcess (s : JournalState) (a : Addr) (h : Holder)
      (hNoEv : ¬ hasEvent s a)
      (hLatest : ∃ entry, latestIntent s.intents a = some entry ∧ entry.kind = .modelCall ∧ entry.holder = h)
      (hBud : s.intents.length < s.maxCalls) :
      Step s { s with
        intents := { addr := a, kind := .modelCall, holder := h, isRetry := true } :: s.intents
        modelExecs := updateFn s.modelExecs a (s.modelExecs a + 1)
        totalExecs := s.totalExecs + 1 }

  | detachedClaim (s : JournalState) (a : Addr) (w : Holder)
      (hNoEv : ¬ hasEvent s a)
      (hHasInt : hasIntent s a) :
      Step s { s with detached := updateFn s.detached a (.pending w) }

  | detachedAnswer (s : JournalState) (a : Addr) (w : Holder) (v : Val)
      (hNoEv : ¬ hasEvent s a)
      (hHasInt : hasIntent s a)
      (hPend : s.detached a = .pending w) :
      Step s { s with detached := updateFn s.detached a (.answered v) }

  | commitDetached (s : JournalState) (a : Addr) (inHash : Nat) (t : Ty) (v : Val)
      (hNoEv : ¬ hasEvent s a)
      (hHasInt : hasIntent s a)
      (hAns : s.detached a = .answered v)
      (hNoOp : NoOpaque t)
      (hTyped : OutcomeTyped t v) :
      Step s { s with
        events := { addr := a, kind := .modelCall, inputHash := inHash, targetTy := some t, result := v } :: s.events }

  | commitTypedOk (s : JournalState) (a : Addr) (inHash : Nat) (t : Ty) (v : Val)
      (hNoEv : ¬ hasEvent s a)
      (hHasInt : hasIntent s a)
      (hNoOp : NoOpaque t)
      (hValid : WellTyped t v) :
      Step s { s with
        events := { addr := a, kind := .modelCall, inputHash := inHash, targetTy := some t, result := .vOk v } :: s.events }

  | commitTypedErr (s : JournalState) (a : Addr) (inHash : Nat) (t : Ty)
      (hNoEv : ¬ hasEvent s a)
      (hHasInt : hasIntent s a)
      (hNoOp : NoOpaque t) :
      Step s { s with
        events := { addr := a, kind := .modelCall, inputHash := inHash, targetTy := some t, result := .vErr "E_MODEL_SHAPE" } :: s.events }

  | replayEvent (s : JournalState) (e : EventEntry)
      (hEv : e ∈ s.events) :
      Step s s

  | publishOutbox (s : JournalState) (a : Addr) (inHash : Nat) (artId : Nat) (rcptId : Nat)
      (hNoEv : ¬ hasEvent s a)
      (hNoOut : ¬ hasOutbox s a) :
      Step s { s with
        outbox := { addr := a, artifactId := artId } :: s.outbox
        events := { addr := a, kind := .publish, inputHash := inHash, targetTy := Option.none, result := .vOpaque rcptId } :: s.events }

  | holderDies (s : JournalState) (h : Holder) :
      Step s { s with alive := fun x => if x = h then false else s.alive x }

/-- Reflexive-transitive closure of `Step`. -/
inductive Reachable : JournalState → JournalState → Prop where
  | refl (s : JournalState) : Reachable s s
  | step {s1 s2 s3 : JournalState} : Reachable s1 s2 → Step s2 s3 → Reachable s1 s3

/-- Master inductive invariant holding across every reachable state from `initState`. -/
structure JournalInv (s : JournalState) : Prop where
  foreignZeroWithoutIntent : ∀ a, ¬ hasIntent s a → s.foreignExecs a = 0
  modelZeroWithoutIntent : ∀ a, ¬ hasIntent s a → s.modelExecs a = 0
  foreignAtMostOne : ∀ a, s.foreignExecs a ≤ 1
  intentKindsUniform : ∀ i1 i2, i1 ∈ s.intents → i2 ∈ s.intents → i1.addr = i2.addr → i1.kind = i2.kind
  modelZeroOnForeign : ∀ i, i ∈ s.intents → i.kind = .foreignCall → s.modelExecs i.addr = 0
  budgetBounded : s.intents.length ≤ s.maxCalls
  execsBoundedByIntents : s.totalExecs ≤ s.intents.length
  uniqueEvents : ∀ e1 e2, e1 ∈ s.events → e2 ∈ s.events → e1.addr = e2.addr → e1 = e2
  uniqueOutbox : ∀ a, (s.outbox.filter (fun o => o.addr == a)).length ≤ 1
  outboxMatchesEvent : ∀ o, o ∈ s.outbox → ∃ e, e ∈ s.events ∧ e.addr = o.addr ∧ e.kind = .publish
  typedEventsSound : ∀ e t, e ∈ s.events → e.targetTy = some t → NoOpaque t ∧ OutcomeTyped t e.result

private theorem filter_empty_of_not_hasOutbox {xs : List OutboxEntry} {a : Addr}
    (h : ¬ ∃ o, o ∈ xs ∧ o.addr = a) :
    xs.filter (fun o => o.addr == a) = [] := by
  induction xs with
  | nil => rfl
  | cons hd tl ih =>
    have hneq : (hd.addr == a) = false := by
      cases hcmp : (hd.addr == a) with
      | false => rfl
      | true =>
        have heq : hd.addr = a := beq_iff_eq.mp hcmp
        exact False.elim (h ⟨hd, List.Mem.head _, heq⟩)
    simp only [List.filter, hneq]
    exact ih (fun ⟨o, hm, ha⟩ => h ⟨o, List.Mem.tail _ hm, ha⟩)

private theorem initState_inv (maxCalls : Nat) (alive : Holder → Bool) :
    JournalInv (initState maxCalls alive) where
  foreignZeroWithoutIntent := fun _ _ => rfl
  modelZeroWithoutIntent := fun _ _ => rfl
  foreignAtMostOne := fun _ => Nat.zero_le 1
  intentKindsUniform := fun _ _ h1 => nomatch h1
  modelZeroOnForeign := fun _ h => nomatch h
  budgetBounded := Nat.zero_le maxCalls
  execsBoundedByIntents := Nat.le_refl 0
  uniqueEvents := fun _ _ h1 => nomatch h1
  uniqueOutbox := fun _ => Nat.zero_le 1
  outboxMatchesEvent := fun _ h => nomatch h
  typedEventsSound := fun _ _ h => nomatch h

private theorem step_preserves_inv {s s' : JournalState} (hInv : JournalInv s) (hStep : Step s s') :
    JournalInv s' := by
  cases hStep with
  | reserveForeign a h hNoEv hNoInt hBud =>
    refine {
      foreignZeroWithoutIntent := fun x hx => ?_
      modelZeroWithoutIntent := fun x hx =>
        hInv.modelZeroWithoutIntent x (fun ⟨i, hm, ha⟩ => hx ⟨i, List.Mem.tail _ hm, ha⟩)
      foreignAtMostOne := fun x => ?_
      intentKindsUniform := fun i1 i2 h1 h2 ha => ?_
      modelZeroOnForeign := fun i hi hk => ?_
      budgetBounded := by simpa [List.length] using Nat.succ_le_of_lt hBud
      execsBoundedByIntents := by simpa [List.length] using Nat.succ_le_succ hInv.execsBoundedByIntents
      uniqueEvents := hInv.uniqueEvents
      uniqueOutbox := hInv.uniqueOutbox
      outboxMatchesEvent := hInv.outboxMatchesEvent
      typedEventsSound := hInv.typedEventsSound
    }
    · have hneq : x ≠ a := fun hxa => hx ⟨_, List.Mem.head _, hxa.symm⟩
      simp only [updateFn, hneq, ite_false]
      exact hInv.foreignZeroWithoutIntent x (fun ⟨i, hm, ha⟩ => hx ⟨i, List.Mem.tail _ hm, ha⟩)
    · by_cases hxa : x = a
      · subst hxa
        simp only [updateFn, ite_true]
        rw [hInv.foreignZeroWithoutIntent x hNoInt]
        exact Nat.le_refl 1
      · simp only [updateFn, hxa, ite_false]
        exact hInv.foreignAtMostOne x
    · cases h1 with
      | head =>
        cases h2 with
        | head => rfl
        | tail _ h2t => exact False.elim (hNoInt ⟨i2, h2t, ha.symm⟩)
      | tail _ h1t =>
        cases h2 with
        | head => exact False.elim (hNoInt ⟨i1, h1t, ha⟩)
        | tail _ h2t => exact hInv.intentKindsUniform i1 i2 h1t h2t ha
    · cases hi with
      | head => exact hInv.modelZeroWithoutIntent a hNoInt
      | tail _ htl => exact hInv.modelZeroOnForeign i htl hk
  | commitForeign a inHash v hNoEv hHasInt =>
    refine {
      foreignZeroWithoutIntent := hInv.foreignZeroWithoutIntent
      modelZeroWithoutIntent := hInv.modelZeroWithoutIntent
      foreignAtMostOne := hInv.foreignAtMostOne
      intentKindsUniform := hInv.intentKindsUniform
      modelZeroOnForeign := hInv.modelZeroOnForeign
      budgetBounded := hInv.budgetBounded
      execsBoundedByIntents := hInv.execsBoundedByIntents
      uniqueEvents := fun e1 e2 h1 h2 ha => ?_
      uniqueOutbox := hInv.uniqueOutbox
      outboxMatchesEvent := fun o ho =>
        let ⟨e, hm, ha, hk⟩ := hInv.outboxMatchesEvent o ho
        ⟨e, List.Mem.tail _ hm, ha, hk⟩
      typedEventsSound := fun e t hm ht => by
        cases hm with
        | head => simp at ht
        | tail _ htl => exact hInv.typedEventsSound e t htl ht
    }
    cases h1 with
    | head =>
      cases h2 with
      | head => rfl
      | tail _ h2t => exact False.elim (hNoEv ⟨e2, h2t, ha.symm⟩)
    | tail _ h1t =>
      cases h2 with
      | head => exact False.elim (hNoEv ⟨e1, h1t, ha⟩)
      | tail _ h2t => exact hInv.uniqueEvents e1 e2 h1t h2t ha
  | reserveModel a h hNoEv hNoInt hBud =>
    refine {
      foreignZeroWithoutIntent := fun x hx =>
        hInv.foreignZeroWithoutIntent x (fun ⟨i, hm, ha⟩ => hx ⟨i, List.Mem.tail _ hm, ha⟩)
      modelZeroWithoutIntent := fun x hx => ?_
      foreignAtMostOne := hInv.foreignAtMostOne
      intentKindsUniform := fun i1 i2 h1 h2 ha => ?_
      modelZeroOnForeign := fun i hi hk => ?_
      budgetBounded := by simpa [List.length] using Nat.succ_le_of_lt hBud
      execsBoundedByIntents := by simpa [List.length] using Nat.succ_le_succ hInv.execsBoundedByIntents
      uniqueEvents := hInv.uniqueEvents
      uniqueOutbox := hInv.uniqueOutbox
      outboxMatchesEvent := hInv.outboxMatchesEvent
      typedEventsSound := hInv.typedEventsSound
    }
    · have hneq : x ≠ a := fun hxa => hx ⟨_, List.Mem.head _, hxa.symm⟩
      simp only [updateFn, hneq, ite_false]
      exact hInv.modelZeroWithoutIntent x (fun ⟨i, hm, ha⟩ => hx ⟨i, List.Mem.tail _ hm, ha⟩)
    · cases h1 with
      | head =>
        cases h2 with
        | head => rfl
        | tail _ h2t => exact False.elim (hNoInt ⟨i2, h2t, ha.symm⟩)
      | tail _ h1t =>
        cases h2 with
        | head => exact False.elim (hNoInt ⟨i1, h1t, ha⟩)
        | tail _ h2t => exact hInv.intentKindsUniform i1 i2 h1t h2t ha
    · cases hi with
      | head => nomatch hk
      | tail _ htl =>
        have hneq : i.addr ≠ a := fun hia => hNoInt ⟨i, htl, hia⟩
        simp only [updateFn, hneq, ite_false]
        exact hInv.modelZeroOnForeign i htl hk
  | retryModelAfterCrash a newHolder hCan =>
    rcases hCan.2.1 with ⟨entry, hLat, hKind, _⟩
    have ⟨hEntMem, hEntAddr⟩ := latestIntent_mem_and_addr hLat
    refine {
      foreignZeroWithoutIntent := fun x hx =>
        hInv.foreignZeroWithoutIntent x (fun ⟨i, hm, ha⟩ => hx ⟨i, List.Mem.tail _ hm, ha⟩)
      modelZeroWithoutIntent := fun x hx => ?_
      foreignAtMostOne := hInv.foreignAtMostOne
      intentKindsUniform := fun i1 i2 h1 h2 ha => ?_
      modelZeroOnForeign := fun i hi hk => ?_
      budgetBounded := by simpa [List.length] using Nat.succ_le_of_lt hCan.2.2.2
      execsBoundedByIntents := by simpa [List.length] using Nat.succ_le_succ hInv.execsBoundedByIntents
      uniqueEvents := hInv.uniqueEvents
      uniqueOutbox := hInv.uniqueOutbox
      outboxMatchesEvent := hInv.outboxMatchesEvent
      typedEventsSound := hInv.typedEventsSound
    }
    · have hneq : x ≠ a := fun hxa => hx ⟨_, List.Mem.head _, hxa.symm⟩
      simp only [updateFn, hneq, ite_false]
      exact hInv.modelZeroWithoutIntent x (fun ⟨i, hm, ha⟩ => hx ⟨i, List.Mem.tail _ hm, ha⟩)
    · cases h1 with
      | head =>
        cases h2 with
        | head => rfl
        | tail _ h2t =>
          have hEq := hInv.intentKindsUniform entry i2 hEntMem h2t (hEntAddr.trans ha)
          exact hKind.symm.trans hEq
      | tail _ h1t =>
        cases h2 with
        | head =>
          have hEq := hInv.intentKindsUniform i1 entry h1t hEntMem (ha.trans hEntAddr.symm)
          exact hEq.trans hKind
        | tail _ h2t => exact hInv.intentKindsUniform i1 i2 h1t h2t ha
    · cases hi with
      | head => nomatch hk
      | tail _ htl =>
        have hneq : i.addr ≠ a := by
          intro hia
          have hEq := hInv.intentKindsUniform i entry htl hEntMem (hia.trans hEntAddr.symm)
          rw [hk, hKind] at hEq
          nomatch hEq
        simp only [updateFn, hneq, ite_false]
        exact hInv.modelZeroOnForeign i htl hk
  | retryModelInProcess a h hNoEv hLatest hBud =>
    rcases hLatest with ⟨entry, hLat, hKind, _⟩
    have ⟨hEntMem, hEntAddr⟩ := latestIntent_mem_and_addr hLat
    refine {
      foreignZeroWithoutIntent := fun x hx =>
        hInv.foreignZeroWithoutIntent x (fun ⟨i, hm, ha⟩ => hx ⟨i, List.Mem.tail _ hm, ha⟩)
      modelZeroWithoutIntent := fun x hx => ?_
      foreignAtMostOne := hInv.foreignAtMostOne
      intentKindsUniform := fun i1 i2 h1 h2 ha => ?_
      modelZeroOnForeign := fun i hi hk => ?_
      budgetBounded := by simpa [List.length] using Nat.succ_le_of_lt hBud
      execsBoundedByIntents := by simpa [List.length] using Nat.succ_le_succ hInv.execsBoundedByIntents
      uniqueEvents := hInv.uniqueEvents
      uniqueOutbox := hInv.uniqueOutbox
      outboxMatchesEvent := hInv.outboxMatchesEvent
      typedEventsSound := hInv.typedEventsSound
    }
    · have hneq : x ≠ a := fun hxa => hx ⟨_, List.Mem.head _, hxa.symm⟩
      simp only [updateFn, hneq, ite_false]
      exact hInv.modelZeroWithoutIntent x (fun ⟨i, hm, ha⟩ => hx ⟨i, List.Mem.tail _ hm, ha⟩)
    · cases h1 with
      | head =>
        cases h2 with
        | head => rfl
        | tail _ h2t =>
          have hEq := hInv.intentKindsUniform entry i2 hEntMem h2t (hEntAddr.trans ha)
          exact hKind.symm.trans hEq
      | tail _ h1t =>
        cases h2 with
        | head =>
          have hEq := hInv.intentKindsUniform i1 entry h1t hEntMem (ha.trans hEntAddr.symm)
          exact hEq.trans hKind
        | tail _ h2t => exact hInv.intentKindsUniform i1 i2 h1t h2t ha
    · cases hi with
      | head => nomatch hk
      | tail _ htl =>
        have hneq : i.addr ≠ a := by
          intro hia
          have hEq := hInv.intentKindsUniform i entry htl hEntMem (hia.trans hEntAddr.symm)
          rw [hk, hKind] at hEq
          nomatch hEq
        simp only [updateFn, hneq, ite_false]
        exact hInv.modelZeroOnForeign i htl hk
  | detachedClaim a w hNoEv hHasInt =>
    exact { hInv with }
  | detachedAnswer a w v hNoEv hHasInt hPend =>
    exact { hInv with }
  | commitDetached a inHash t v hNoEv hHasInt hAns hNoOp hTyped =>
    refine {
      foreignZeroWithoutIntent := hInv.foreignZeroWithoutIntent
      modelZeroWithoutIntent := hInv.modelZeroWithoutIntent
      foreignAtMostOne := hInv.foreignAtMostOne
      intentKindsUniform := hInv.intentKindsUniform
      modelZeroOnForeign := hInv.modelZeroOnForeign
      budgetBounded := hInv.budgetBounded
      execsBoundedByIntents := hInv.execsBoundedByIntents
      uniqueEvents := fun e1 e2 h1 h2 ha => ?_
      uniqueOutbox := hInv.uniqueOutbox
      outboxMatchesEvent := fun o ho =>
        let ⟨e, hm, ha, hk⟩ := hInv.outboxMatchesEvent o ho
        ⟨e, List.Mem.tail _ hm, ha, hk⟩
      typedEventsSound := fun e t' hm ht => by
        cases hm with
        | head =>
          injection ht with heq
          subst heq
          exact ⟨hNoOp, hTyped⟩
        | tail _ htl => exact hInv.typedEventsSound e t' htl ht
    }
    cases h1 with
    | head =>
      cases h2 with
      | head => rfl
      | tail _ h2t => exact False.elim (hNoEv ⟨e2, h2t, ha.symm⟩)
    | tail _ h1t =>
      cases h2 with
      | head => exact False.elim (hNoEv ⟨e1, h1t, ha⟩)
      | tail _ h2t => exact hInv.uniqueEvents e1 e2 h1t h2t ha
  | commitTypedOk a inHash t v hNoEv hHasInt hNoOp hValid =>
    refine {
      foreignZeroWithoutIntent := hInv.foreignZeroWithoutIntent
      modelZeroWithoutIntent := hInv.modelZeroWithoutIntent
      foreignAtMostOne := hInv.foreignAtMostOne
      intentKindsUniform := hInv.intentKindsUniform
      modelZeroOnForeign := hInv.modelZeroOnForeign
      budgetBounded := hInv.budgetBounded
      execsBoundedByIntents := hInv.execsBoundedByIntents
      uniqueEvents := fun e1 e2 h1 h2 ha => ?_
      uniqueOutbox := hInv.uniqueOutbox
      outboxMatchesEvent := fun o ho =>
        let ⟨e, hm, ha, hk⟩ := hInv.outboxMatchesEvent o ho
        ⟨e, List.Mem.tail _ hm, ha, hk⟩
      typedEventsSound := fun e t' hm ht => by
        cases hm with
        | head =>
          injection ht with heq
          subst heq
          exact ⟨hNoOp, Or.inl ⟨v, rfl, hValid⟩⟩
        | tail _ htl => exact hInv.typedEventsSound e t' htl ht
    }
    cases h1 with
    | head =>
      cases h2 with
      | head => rfl
      | tail _ h2t => exact False.elim (hNoEv ⟨e2, h2t, ha.symm⟩)
    | tail _ h1t =>
      cases h2 with
      | head => exact False.elim (hNoEv ⟨e1, h1t, ha⟩)
      | tail _ h2t => exact hInv.uniqueEvents e1 e2 h1t h2t ha
  | commitTypedErr a inHash t hNoEv hHasInt hNoOp =>
    refine {
      foreignZeroWithoutIntent := hInv.foreignZeroWithoutIntent
      modelZeroWithoutIntent := hInv.modelZeroWithoutIntent
      foreignAtMostOne := hInv.foreignAtMostOne
      intentKindsUniform := hInv.intentKindsUniform
      modelZeroOnForeign := hInv.modelZeroOnForeign
      budgetBounded := hInv.budgetBounded
      execsBoundedByIntents := hInv.execsBoundedByIntents
      uniqueEvents := fun e1 e2 h1 h2 ha => ?_
      uniqueOutbox := hInv.uniqueOutbox
      outboxMatchesEvent := fun o ho =>
        let ⟨e, hm, ha, hk⟩ := hInv.outboxMatchesEvent o ho
        ⟨e, List.Mem.tail _ hm, ha, hk⟩
      typedEventsSound := fun e t' hm ht => by
        cases hm with
        | head =>
          injection ht with heq
          subst heq
          exact ⟨hNoOp, Or.inr ⟨"E_MODEL_SHAPE", rfl⟩⟩
        | tail _ htl => exact hInv.typedEventsSound e t' htl ht
    }
    cases h1 with
    | head =>
      cases h2 with
      | head => rfl
      | tail _ h2t => exact False.elim (hNoEv ⟨e2, h2t, ha.symm⟩)
    | tail _ h1t =>
      cases h2 with
      | head => exact False.elim (hNoEv ⟨e1, h1t, ha⟩)
      | tail _ h2t => exact hInv.uniqueEvents e1 e2 h1t h2t ha
  | replayEvent e hEv =>
    exact hInv
  | publishOutbox a inHash artId rcptId hNoEv hNoOut =>
    refine {
      foreignZeroWithoutIntent := hInv.foreignZeroWithoutIntent
      modelZeroWithoutIntent := hInv.modelZeroWithoutIntent
      foreignAtMostOne := hInv.foreignAtMostOne
      intentKindsUniform := hInv.intentKindsUniform
      modelZeroOnForeign := hInv.modelZeroOnForeign
      budgetBounded := hInv.budgetBounded
      execsBoundedByIntents := hInv.execsBoundedByIntents
      uniqueEvents := fun e1 e2 h1 h2 ha => ?_
      uniqueOutbox := fun x => ?_
      outboxMatchesEvent := fun o ho => ?_
      typedEventsSound := fun e t hm ht => by
        cases hm with
        | head => simp at ht
        | tail _ htl => exact hInv.typedEventsSound e t htl ht
    }
    · cases h1 with
      | head =>
        cases h2 with
        | head => rfl
        | tail _ h2t => exact False.elim (hNoEv ⟨e2, h2t, ha.symm⟩)
      | tail _ h1t =>
        cases h2 with
        | head => exact False.elim (hNoEv ⟨e1, h1t, ha⟩)
        | tail _ h2t => exact hInv.uniqueEvents e1 e2 h1t h2t ha
    · by_cases hxa : a = x
      · subst hxa
        have hbeq : (a == a) = true := beq_self_eq_true a
        simp only [List.filter, hbeq]
        rw [filter_empty_of_not_hasOutbox hNoOut]
        exact Nat.le_refl 1
      · have hbeq : (a == x) = false := beq_false_of_ne hxa
        simp only [List.filter, hbeq]
        exact hInv.uniqueOutbox x
    · cases ho with
      | head => exact ⟨_, List.Mem.head _, rfl, rfl⟩
      | tail _ htl =>
        let ⟨e, hm, ha, hk⟩ := hInv.outboxMatchesEvent o htl
        exact ⟨e, List.Mem.tail _ hm, ha, hk⟩
  | holderDies h =>
    exact { hInv with }

private theorem reachable_inv {maxCalls : Nat} {alive : Holder → Bool} {s : JournalState}
    (hReach : Reachable (initState maxCalls alive) s) : JournalInv s := by
  induction hReach with
  | refl => exact initState_inv maxCalls alive
  | step _ hStep ih => exact step_preserves_inv ih hStep

private theorem step_events_monotonic {s s' : JournalState} {e : EventEntry}
    (hStep : Step s s') (hEv : e ∈ s.events) : e ∈ s'.events := by
  cases hStep <;> first | exact hEv | exact List.Mem.tail _ hEv

private theorem step_committed_no_reexec {s s' : JournalState} {e : EventEntry}
    (hStep : Step s s') (hEv : e ∈ s.events) :
    s'.modelExecs e.addr = s.modelExecs e.addr ∧ s'.foreignExecs e.addr = s.foreignExecs e.addr := by
  cases hStep with
  | reserveForeign a _ hNoEv _ _ =>
    have hne : e.addr ≠ a := fun heq => hNoEv ⟨e, hEv, heq⟩
    simp [updateFn, hne]
  | reserveModel a _ hNoEv _ _ =>
    have hne : e.addr ≠ a := fun heq => hNoEv ⟨e, hEv, heq⟩
    simp [updateFn, hne]
  | retryModelAfterCrash a _ hCan =>
    have hne : e.addr ≠ a := fun heq => hCan.1 ⟨e, hEv, heq⟩
    simp [updateFn, hne]
  | retryModelInProcess a _ hNoEv _ _ =>
    have hne : e.addr ≠ a := fun heq => hNoEv ⟨e, hEv, heq⟩
    simp [updateFn, hne]
  | _ => exact ⟨rfl, rfl⟩

/-! ### The Nine Mechanized Durability & Typed-Boundary Theorems -/

/-- Theorem 1: Every foreign endpoint at any event address executes at most once across all crashes and replays. -/
theorem foreign_at_most_once
    (hReach : Reachable (initState maxCalls alive) s) (a : Addr) :
    s.foreignExecs a ≤ 1 :=
  (reachable_inv hReach).foreignAtMostOne a

/-- Theorem 2: Committed event replay is deterministic (unique result per address) and performs zero re-execution across all future multi-step executions. -/
theorem replay_determinism_no_reexecution
    (hReach : Reachable (initState maxCalls alive) s)
    (he1 : e1 ∈ s.events) (he2 : e2 ∈ s.events) (hAddr : e1.addr = e2.addr) :
    e1.result = e2.result ∧
    (∀ s', Reachable s s' →
      e1 ∈ s'.events ∧
      s'.modelExecs e1.addr = s.modelExecs e1.addr ∧
      s'.foreignExecs e1.addr = s.foreignExecs e1.addr) := by
  have heq : e1 = e2 := (reachable_inv hReach).uniqueEvents e1 e2 he1 he2 hAddr
  refine ⟨congrArg EventEntry.result heq, ?_⟩
  intro s' hMore
  induction hMore with
  | refl => exact ⟨he1, rfl, rfl⟩
  | step _ hStep ih =>
    have ⟨hInPrev, hModPrev, hForPrev⟩ := ih
    have ⟨hModStep, hForStep⟩ := step_committed_no_reexec hStep hInPrev
    exact ⟨step_events_monotonic hStep hInPrev, hModStep.trans hModPrev, hForStep.trans hForPrev⟩

/-- Theorem 3: A model call whose latest holder is alive can never be duplicated by a restarting runner. -/
theorem live_holder_no_duplicate_model_call
    (hLatest : latestHolder s.intents a = some h) (hAlive : s.alive h = true) :
    ¬ CanRestartRetry s a := by
  intro hCan
  rcases hCan.2.1 with ⟨entry, hLat, _, hDead⟩
  unfold latestHolder at hLatest
  rw [hLat] at hLatest
  injection hLatest with heq
  rw [heq, hAlive] at hDead
  contradiction

/-- Theorem 4: Total external invocations (foreign + model calls + retries) never exceed `maxCalls`. -/
theorem call_budget_soundness
    (hReach : Reachable (initState maxCalls alive) s) :
    s.totalExecs ≤ s.maxCalls ∧ s.intents.length ≤ s.maxCalls := by
  have inv := reachable_inv hReach
  exact ⟨Nat.le_trans inv.execsBoundedByIntents inv.budgetBounded, inv.budgetBounded⟩

/-- Theorem 5: A settled detached call (answered or live worker) blocks restart re-issue and commits with zero extra model calls. -/
theorem detached_call_zero_loss
    (hSettles : settles (s.detached a) s.alive) :
    ¬ CanRestartRetry s a ∧
    (∀ inHash t v, ¬ hasEvent s a → hasIntent s a →
       s.detached a = .answered v → NoOpaque t → OutcomeTyped t v →
       let s' : JournalState :=
         { s with events := { addr := a, kind := .modelCall, inputHash := inHash, targetTy := some t, result := v } :: s.events }
       Step s s' ∧ s'.modelExecs a = s.modelExecs a ∧ hasEvent s' a) := by
  refine ⟨fun hCan => hCan.2.2.1 hSettles, ?_⟩
  intro inHash t v hNoEv hHasInt hAns hNoOp hTyped
  exact ⟨Step.commitDetached s a inHash t v hNoEv hHasInt hAns hNoOp hTyped, rfl, ⟨_, List.Mem.head _, rfl⟩⟩

/-- Theorem 6: Outbox publication is exact-once per event address and atomically matched by a committed `.publish` event. -/
theorem outbox_exact_once_publication
    (hReach : Reachable (initState maxCalls alive) s) (a : Addr) :
    (s.outbox.filter (fun o => o.addr == a)).length ≤ 1 ∧
    (∀ o, o ∈ s.outbox → ∃ e, e ∈ s.events ∧ e.addr = o.addr ∧ e.kind = .publish) := by
  have inv := reachable_inv hReach
  exact ⟨inv.uniqueOutbox a, inv.outboxMatchesEvent⟩

/-- Theorem 7: Every committed `derive_typed<T>` event produces a strictly `OutcomeTyped T` value containing zero opaque handles. -/
theorem typed_boundary_soundness
    (hReach : Reachable (initState maxCalls alive) s)
    (hEv : e ∈ s.events) (hTy : e.targetTy = some t) :
    NoOpaque t ∧ OutcomeTyped t e.result ∧ NoOpaqueVal e.result := by
  have ⟨hNoOp, hOut⟩ := (reachable_inv hReach).typedEventsSound e t hEv hTy
  refine ⟨hNoOp, hOut, ?_⟩
  cases hOut with
  | inl hOk =>
    rcases hOk with ⟨x, hEq, hWT⟩
    rw [hEq]
    simp only [NoOpaqueVal]
    exact wellTyped_noOpaque_val hNoOp hWT
  | inr hErr =>
    rcases hErr with ⟨code, hEq⟩
    rw [hEq]
    simp [NoOpaqueVal]

/-- Theorem 8: An address reserved for a foreign call can never take a model retry transition and executes zero model calls across all crashes and restarts. -/
theorem foreign_never_model_retried
    (hReach : Reachable (initState maxCalls alive) s)
    (hInt : i ∈ s.intents) (hForeign : i.kind = .foreignCall) :
    s.modelExecs i.addr = 0 ∧ ¬ CanRestartRetry s i.addr := by
  have inv := reachable_inv hReach
  refine ⟨inv.modelZeroOnForeign i hInt hForeign, ?_⟩
  intro hCan
  rcases hCan.2.1 with ⟨entry, hLat, hKind, _⟩
  have ⟨hEntMem, hEntAddr⟩ := latestIntent_mem_and_addr hLat
  have hEqKind := inv.intentKindsUniform i entry hInt hEntMem hEntAddr.symm
  rw [hForeign, hKind] at hEqKind
  nomatch hEqKind

/-- Theorem 9: Committed journal events are strictly append-only across all multi-step executions, crashes, and replays. -/
theorem events_append_only_monotonic
    (hReach : Reachable s s') (hEv : e ∈ s.events) :
    e ∈ s'.events := by
  induction hReach with
  | refl => exact hEv
  | step _ hStep ih => exact step_events_monotonic hStep ih

#print axioms foreign_at_most_once
#print axioms replay_determinism_no_reexecution
#print axioms live_holder_no_duplicate_model_call
#print axioms call_budget_soundness
#print axioms detached_call_zero_loss
#print axioms outbox_exact_once_publication
#print axioms typed_boundary_soundness
#print axioms foreign_never_model_retried
#print axioms events_append_only_monotonic

end PrimordialDurability
