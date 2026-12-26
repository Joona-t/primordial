-- SPDX-License-Identifier: AGPL-3.0-or-later
import Init
/-!
Mechanized Lean 4 swarm invariants for Primordial v1.2 Swarm Core.

Proves six operational and algebraic theorems over a pure `import Init` model:
  S1. `child_address_prefix_disjoint`
  S2. `parallel_foreign_at_most_once`
  S3. `swarm_budget_conservation`
  S4. `board_append_only_monotonic`
  S5. `dual_bilattice_laws`
  S6. `taskgroup_zero_orphan`
-/

namespace PrimordialSwarm

abbrev EventAddr := List String
abbrev TaskId := Nat
abbrev Role := String
abbrev BoardName := String
abbrev EntryId := String

def rootTaskId : TaskId := 0

/-! ### S1: Prefix-Disjoint Child Event Addressing (Arbitrary Recursive/Nested Spawns) -/

/-- Dynamic event address inside a child task spawned at `spawnAddr`, with relative
    call-path suffix `rel`. -/
def childAddr (spawnAddr rel : List String) : List String :=
  spawnAddr ++ ["child"] ++ rel

/-- A relative call-path suffix inside a single task frame contains no `"child"`
    delimiter segment (normal frame segments have the form `<module>:<offset>:<occ>`). -/
def NoChildSeg (rel : List String) : Prop :=
  "child" ∉ rel

private theorem split_at_first_sep {α : Type} {sep : α} :
    ∀ {xs ys p q : List α},
      sep ∉ xs → sep ∉ ys →
      xs ++ sep :: p = ys ++ sep :: q →
      xs = ys ∧ p = q := by
  intro xs
  induction xs with
  | nil =>
    intro ys p q _ hys hEq
    cases ys with
    | nil =>
      injection hEq with _ hTail
      exact ⟨rfl, hTail⟩
    | cons y ys' =>
      simp only [List.nil_append, List.cons_append] at hEq
      injection hEq with hHead _
      exact False.elim (hys (hHead ▸ List.Mem.head _))
  | cons x xs' ih =>
    intro ys p q hxs hys hEq
    cases ys with
    | nil =>
      simp only [List.nil_append, List.cons_append] at hEq
      injection hEq with hHead _
      exact False.elim (hxs (hHead.symm ▸ List.Mem.head _))
    | cons y ys' =>
      simp only [List.cons_append] at hEq
      injection hEq with hHead hTail
      have hxs' : sep ∉ xs' := fun hm => hxs (List.Mem.tail _ hm)
      have hys' : sep ∉ ys' := fun hm => hys (List.Mem.tail _ hm)
      have ⟨hTailEq, hPQ⟩ := ih hxs' hys' hTail
      exact ⟨by rw [hHead, hTailEq], hPQ⟩

private theorem not_mem_reverse {α : Type} {x : α} {xs : List α} (h : x ∉ xs) :
    x ∉ xs.reverse := by
  intro hm
  exact h (List.mem_reverse.mp hm)

/-- Theorem S1: Distinct spawn addresses induce strictly disjoint child event address
    namespaces, including across arbitrary recursive and nested grandchild spawns. -/
theorem child_address_prefix_disjoint
    {a1 a2 rel1 rel2 : List String}
    (h1 : NoChildSeg rel1) (h2 : NoChildSeg rel2) (hNe : a1 ≠ a2) :
    childAddr a1 rel1 ≠ childAddr a2 rel2 := by
  intro hEq
  unfold childAddr at hEq
  have hRev := congrArg List.reverse hEq
  simp only [List.reverse_append, List.reverse_cons,
    List.nil_append, List.append_assoc, List.cons_append] at hRev
  have ⟨_, hARevEq⟩ := split_at_first_sep (not_mem_reverse h1) (not_mem_reverse h2) hRev
  have hAEq : a1 = a2 := by
    have h := congrArg List.reverse hARevEq
    simpa [List.reverse_reverse] using h
  exact hNe hAEq

/-! ### S5: 18-Element CIA-Epistemic Product Lattice with Asymmetric Join/Merge (`stateJoin` & `stateMerge`) -/

inductive Knowledge where
  | known
  | unknown
  | invalid
  deriving DecidableEq, Repr

inductive Storage where
  | resident
  | recoverable
  | missing
  deriving DecidableEq, Repr

inductive Access where
  | allowed
  | withheld
  deriving DecidableEq, Repr

/-- Primordial's 18-element state space (`Knowledge × Storage × Access`). -/
structure State where
  knowledge : Knowledge
  storage   : Storage
  access    : Access
  deriving DecidableEq, Repr

/-- Pessimistic dependency/IFC knowledge join: `Known < Unknown < Invalid`. -/
def joinKnowledge : Knowledge → Knowledge → Knowledge
  | .invalid, _ => .invalid
  | _, .invalid => .invalid
  | .unknown, _ => .unknown
  | _, .unknown => .unknown
  | .known, .known => .known

/-- Pessimistic dependency/IFC storage join: `Resident < Recoverable < Missing`. -/
def joinStorage : Storage → Storage → Storage
  | .missing, _ => .missing
  | _, .missing => .missing
  | .recoverable, _ => .recoverable
  | _, .recoverable => .recoverable
  | .resident, .resident => .resident

/-- Pessimistic capability access join: `Allowed < Withheld` (shared by both lattice ops). -/
def joinAccess : Access → Access → Access
  | .withheld, _ => .withheld
  | _, .withheld => .withheld
  | .allowed, .allowed => .allowed

/-- Optimistic observation knowledge merge: `Unknown < Known < Invalid` (`Invalid` sticky). -/
def mergeKnowledge : Knowledge → Knowledge → Knowledge
  | .invalid, _ => .invalid
  | _, .invalid => .invalid
  | .known, _ => .known
  | _, .known => .known
  | .unknown, .unknown => .unknown

/-- Optimistic observation storage merge: `Missing < Recoverable < Resident`. -/
def mergeStorage : Storage → Storage → Storage
  | .resident, _ => .resident
  | _, .resident => .resident
  | .recoverable, _ => .recoverable
  | _, .recoverable => .recoverable
  | .missing, .missing => .missing

/-- Pessimistic dependency/IFC join on `State`. -/
def stateJoin (a b : State) : State :=
  { knowledge := joinKnowledge a.knowledge b.knowledge
    storage   := joinStorage a.storage b.storage
    access    := joinAccess a.access b.access }

/-- Optimistic observation merge on `State` (`Access` remains pessimistic; not an interlaced Fitting bilattice). -/
def stateMerge (a b : State) : State :=
  { knowledge := mergeKnowledge a.knowledge b.knowledge
    storage   := mergeStorage a.storage b.storage
    access    := joinAccess a.access b.access }

/-- Exact identity element for `stateJoin`: `Known / Resident / Allowed`. -/
def State.joinIdentity : State :=
  { knowledge := .known, storage := .resident, access := .allowed }

/-- Exact identity element for `stateMerge`: `Unknown / Missing / Allowed`. -/
def State.mergeIdentity : State :=
  { knowledge := .unknown, storage := .missing, access := .allowed }

/-- List fold for `stateJoin` starting from `State.joinIdentity`. -/
def stateJoinAll (xs : List State) : State :=
  xs.foldl stateJoin State.joinIdentity

/-- List fold for `stateMerge` starting from `State.mergeIdentity`. -/
def stateMergeAll (xs : List State) : State :=
  xs.foldl stateMerge State.mergeIdentity

/-- Set-level equivalence of two lists (captures arbitrary permutations AND duplications). -/
def SameElements {α : Type} (xs ys : List α) : Prop :=
  ∀ x, x ∈ xs ↔ x ∈ ys

private theorem stateJoin_comm (a b : State) : stateJoin a b = stateJoin b a := by
  cases a with | mk ka sa aa =>
  cases b with | mk kb sb ab =>
  cases ka <;> cases kb <;> cases sa <;> cases sb <;> cases aa <;> cases ab <;> rfl

private theorem stateJoin_assoc (a b c : State) :
    stateJoin (stateJoin a b) c = stateJoin a (stateJoin b c) := by
  cases a with | mk ka sa aa =>
  cases b with | mk kb sb ab =>
  cases c with | mk kc sc ac =>
  have hk : joinKnowledge (joinKnowledge ka kb) kc = joinKnowledge ka (joinKnowledge kb kc) := by
    cases ka <;> cases kb <;> cases kc <;> rfl
  have hs : joinStorage (joinStorage sa sb) sc = joinStorage sa (joinStorage sb sc) := by
    cases sa <;> cases sb <;> cases sc <;> rfl
  have ha : joinAccess (joinAccess aa ab) ac = joinAccess aa (joinAccess ab ac) := by
    cases aa <;> cases ab <;> cases ac <;> rfl
  simp only [stateJoin, hk, hs, ha]

private theorem stateJoin_idem (a : State) : stateJoin a a = a := by
  cases a with | mk ka sa aa =>
  cases ka <;> cases sa <;> cases aa <;> rfl

private theorem stateJoin_left_id (a : State) : stateJoin State.joinIdentity a = a := by
  cases a with | mk ka sa aa =>
  cases ka <;> cases sa <;> cases aa <;> rfl

private theorem stateJoin_right_id (a : State) : stateJoin a State.joinIdentity = a := by
  rw [stateJoin_comm, stateJoin_left_id]

private theorem stateMerge_comm (a b : State) : stateMerge a b = stateMerge b a := by
  cases a with | mk ka sa aa =>
  cases b with | mk kb sb ab =>
  cases ka <;> cases kb <;> cases sa <;> cases sb <;> cases aa <;> cases ab <;> rfl

private theorem stateMerge_assoc (a b c : State) :
    stateMerge (stateMerge a b) c = stateMerge a (stateMerge b c) := by
  cases a with | mk ka sa aa =>
  cases b with | mk kb sb ab =>
  cases c with | mk kc sc ac =>
  have hk : mergeKnowledge (mergeKnowledge ka kb) kc = mergeKnowledge ka (mergeKnowledge kb kc) := by
    cases ka <;> cases kb <;> cases kc <;> rfl
  have hs : mergeStorage (mergeStorage sa sb) sc = mergeStorage sa (mergeStorage sb sc) := by
    cases sa <;> cases sb <;> cases sc <;> rfl
  have ha : joinAccess (joinAccess aa ab) ac = joinAccess aa (joinAccess ab ac) := by
    cases aa <;> cases ab <;> cases ac <;> rfl
  simp only [stateMerge, hk, hs, ha]

private theorem stateMerge_idem (a : State) : stateMerge a a = a := by
  cases a with | mk ka sa aa =>
  cases ka <;> cases sa <;> cases aa <;> rfl

private theorem stateMerge_left_id (a : State) : stateMerge State.mergeIdentity a = a := by
  cases a with | mk ka sa aa =>
  cases ka <;> cases sa <;> cases aa <;> rfl

private theorem stateMerge_right_id (a : State) : stateMerge a State.mergeIdentity = a := by
  rw [stateMerge_comm, stateMerge_left_id]

private theorem foldl_pull_acc {α : Type} (op : α → α → α) (e : α)
    (hAssoc : ∀ a b c, op (op a b) c = op a (op b c))
    (hLeftId : ∀ a, op e a = a)
    (hRightId : ∀ a, op a e = a) :
    ∀ (xs : List α) (acc : α), xs.foldl op acc = op acc (xs.foldl op e) := by
  intro xs
  induction xs with
  | nil =>
    intro acc
    simp only [List.foldl, hRightId]
  | cons x xs ih =>
    intro acc
    simp only [List.foldl]
    rw [ih (op acc x), ih (op e x), hLeftId x, hAssoc]

private theorem foldl_absorb_mem {α : Type} (op : α → α → α) (e : α)
    (hComm : ∀ a b, op a b = op b a)
    (hAssoc : ∀ a b c, op (op a b) c = op a (op b c))
    (hIdem : ∀ a, op a a = a)
    (hLeftId : ∀ a, op e a = a)
    (hRightId : ∀ a, op a e = a) :
    ∀ {xs : List α} {a : α}, a ∈ xs → op a (xs.foldl op e) = xs.foldl op e := by
  intro xs
  induction xs with
  | nil =>
    intro _ hMem
    nomatch hMem
  | cons x xs ih =>
    intro a hMem
    have hUnfold : (x :: xs).foldl op e = op x (xs.foldl op e) := by
      simp only [List.foldl]
      rw [foldl_pull_acc op e hAssoc hLeftId hRightId xs (op e x), hLeftId]
    rw [hUnfold]
    cases hMem with
    | head =>
      rw [← hAssoc, hIdem]
    | tail _ hTail =>
      rw [← hAssoc, hComm a x, hAssoc, ih hTail]

private theorem foldl_absorb_subset {α : Type} (op : α → α → α) (e : α)
    (hComm : ∀ a b, op a b = op b a)
    (hAssoc : ∀ a b c, op (op a b) c = op a (op b c))
    (hIdem : ∀ a, op a a = a)
    (hLeftId : ∀ a, op e a = a)
    (hRightId : ∀ a, op a e = a) :
    ∀ {xs ys : List α}, (∀ a, a ∈ xs → a ∈ ys) →
      op (xs.foldl op e) (ys.foldl op e) = ys.foldl op e := by
  intro xs
  induction xs with
  | nil =>
    intro ys _
    simp only [List.foldl, hLeftId]
  | cons x xs ih =>
    intro ys hSub
    have hUnfold : (x :: xs).foldl op e = op x (xs.foldl op e) := by
      simp only [List.foldl]
      rw [foldl_pull_acc op e hAssoc hLeftId hRightId xs (op e x), hLeftId]
    rw [hUnfold, hAssoc]
    rw [ih (fun a ha => hSub a (List.Mem.tail _ ha))]
    exact foldl_absorb_mem op e hComm hAssoc hIdem hLeftId hRightId (hSub x (List.Mem.head _))

private theorem semilattice_foldl_same_elements {α : Type} (op : α → α → α) (e : α)
    (hComm : ∀ a b, op a b = op b a)
    (hAssoc : ∀ a b c, op (op a b) c = op a (op b c))
    (hIdem : ∀ a, op a a = a)
    (hLeftId : ∀ a, op e a = a)
    (hRightId : ∀ a, op a e = a)
    {xs ys : List α} (hSame : SameElements xs ys) :
    xs.foldl op e = ys.foldl op e := by
  have h1 := foldl_absorb_subset op e hComm hAssoc hIdem hLeftId hRightId (fun a ha => (hSame a).mp ha)
  have h2 := foldl_absorb_subset op e hComm hAssoc hIdem hLeftId hRightId (fun a ha => (hSame a).mpr ha)
  rw [← h2, hComm, h1]

/-- Theorem S5: Complete dual bilattice laws for Primordial's 18-element `State`.
    Proves commutativity, associativity, idempotence, exact left/right identities,
    and permutation/duplication-invariant list-fold convergence for BOTH `stateJoin`
    (pessimistic dependency/IFC join) and `stateMerge` (Belnap–Fitting epistemic
    observation merge), plus confidentiality preservation under `stateMerge`. -/
theorem dual_bilattice_laws :
    (∀ a b, stateJoin a b = stateJoin b a) ∧
    (∀ a b c, stateJoin (stateJoin a b) c = stateJoin a (stateJoin b c)) ∧
    (∀ a, stateJoin a a = a) ∧
    (∀ a, stateJoin State.joinIdentity a = a ∧ stateJoin a State.joinIdentity = a) ∧
    (∀ xs ys, SameElements xs ys → stateJoinAll xs = stateJoinAll ys) ∧
    (∀ a b, stateMerge a b = stateMerge b a) ∧
    (∀ a b c, stateMerge (stateMerge a b) c = stateMerge a (stateMerge b c)) ∧
    (∀ a, stateMerge a a = a) ∧
    (∀ a, stateMerge State.mergeIdentity a = a ∧ stateMerge a State.mergeIdentity = a) ∧
    (∀ xs ys, SameElements xs ys → stateMergeAll xs = stateMergeAll ys) ∧
    (∀ a b, (a.access = .withheld ∨ b.access = .withheld) → (stateMerge a b).access = .withheld) := by
  refine ⟨stateJoin_comm, stateJoin_assoc, stateJoin_idem,
    fun a => ⟨stateJoin_left_id a, stateJoin_right_id a⟩,
    fun _ _ hSame => semilattice_foldl_same_elements stateJoin State.joinIdentity
      stateJoin_comm stateJoin_assoc stateJoin_idem stateJoin_left_id stateJoin_right_id hSame,
    stateMerge_comm, stateMerge_assoc, stateMerge_idem,
    fun a => ⟨stateMerge_left_id a, stateMerge_right_id a⟩,
    fun _ _ hSame => semilattice_foldl_same_elements stateMerge State.mergeIdentity
      stateMerge_comm stateMerge_assoc stateMerge_idem stateMerge_left_id stateMerge_right_id hSame,
    ?_⟩
  intro a b hW
  cases a with | mk _ _ aa =>
  cases b with | mk _ _ ab =>
  cases hW with
  | inl ha =>
    simp only at ha
    subst ha
    cases ab <;> rfl
  | inr hb =>
    simp only at hb
    subst hb
    cases aa <;> rfl

/-! ### Multi-Step Concurrent Swarm Operational Semantics (S2, S3, S4, S6) -/

inductive SwarmOpKind where
  | foreignCall
  | modelCall
  | boardPost
  deriving DecidableEq, Repr

inductive RootPhase where
  | running
  | completed
  deriving DecidableEq, Repr

inductive ChildLifecycle where
  | active
  | finished
  | awaited
  | cancelled
  deriving DecidableEq, Repr

structure SwarmIntent where
  addr   : EventAddr
  taskId : TaskId
  kind   : SwarmOpKind
  role   : Option Role
  deriving DecidableEq, Repr

structure SwarmEvent where
  addr       : EventAddr
  kind       : SwarmOpKind
  resultHash : Nat
  deriving DecidableEq, Repr

structure BoardEntry where
  seq         : Nat
  entryId     : EntryId
  postAddr    : EventAddr
  author      : TaskId
  payloadHash : Nat
  deriving DecidableEq, Repr

/-- Operational state of Primordial v1.2's multi-worker durable swarm runtime:
    hierarchical task/child budgets, per-role call ceilings, concurrent foreign/model
    intents and events, typed append-only blackboards, and TaskGroup child lifecycle. -/
structure SwarmState where
  rootMaxCalls : Nat
  roleMaxCalls : Role → Nat
  taskMax      : TaskId → Nat
  taskUsed     : TaskId → Nat
  ancestors    : TaskId → List TaskId
  roleUsed     : Role → Nat
  totalCalls   : Nat
  foreignExecs : EventAddr → Nat
  intents      : List SwarmIntent
  events       : List SwarmEvent
  children     : TaskId → Option ChildLifecycle
  board        : BoardName → List BoardEntry
  boardNextSeq : BoardName → Nat
  rootPhase    : RootPhase

def initSwarmState (rootMax : Nat) (roleMax : Role → Nat) : SwarmState :=
  { rootMaxCalls := rootMax
    roleMaxCalls := roleMax
    taskMax      := fun t => if t = rootTaskId then rootMax else 0
    taskUsed     := fun _ => 0
    ancestors    := fun t => if t = rootTaskId then [rootTaskId] else []
    roleUsed     := fun _ => 0
    totalCalls   := 0
    foreignExecs := fun _ => 0
    intents      := []
    events       := []
    children     := fun _ => none
    board        := fun _ => []
    boardNextSeq := fun _ => 1
    rootPhase    := .running }

def TaskLive (s : SwarmState) (tid : TaskId) : Prop :=
  tid = rootTaskId ∨ s.children tid = some .active

def hasSwarmEvent (s : SwarmState) (a : EventAddr) : Prop :=
  ∃ e, e ∈ s.events ∧ e.addr = a

def hasSwarmIntent (s : SwarmState) (a : EventAddr) : Prop :=
  ∃ i, i ∈ s.intents ∧ i.addr = a

def updateTask {α : Type} (f : TaskId → α) (tid : TaskId) (v : α) : TaskId → α :=
  fun x => if x = tid then v else f x

def updateAddr {α : Type} (f : EventAddr → α) (a : EventAddr) (v : α) : EventAddr → α :=
  fun x => if x = a then v else f x

def updateRole {α : Type} (f : Role → α) (r : Role) (v : α) : Role → α :=
  fun x => if x = r then v else f x

def updateBoard {α : Type} (f : BoardName → α) (b : BoardName) (v : α) : BoardName → α :=
  fun x => if x = b then v else f x

def chargeAncestors (used : TaskId → Nat) (ancs : List TaskId) : TaskId → Nat :=
  fun t => if t ∈ ancs then used t + 1 else used t

def attenuateBudget (reqMax parentMax : Nat) : Nat :=
  if reqMax = 0 then parentMax else min reqMax parentMax

private theorem attenuateBudget_le (reqMax parentMax : Nat) :
    attenuateBudget reqMax parentMax ≤ parentMax := by
  unfold attenuateBudget
  split
  · exact Nat.le_refl parentMax
  · exact Nat.min_le_right reqMax parentMax

/-- Structured scope-exit cleanup modeling `TaskGroup::close()` (`durable.rs:3644`,
    `children.rs:224-242`, `concurrency.py:199-205`): cancels every still-active child
    and reaps every un-awaited finished child handle, leaving `.awaited`, `.cancelled`,
    and unallocated (`none`) slots unchanged. (Models cooperative cancellation and
    handle reaping; arbitrary non-cooperative host callbacks remain outside the model.) -/
def cancelActiveChildren (children : TaskId → Option ChildLifecycle) :
    TaskId → Option ChildLifecycle :=
  fun cid =>
    match children cid with
    | some .active   => some .cancelled
    | some .finished => some .cancelled
    | other          => other

private theorem cancelActiveChildren_ne_active
    (children : TaskId → Option ChildLifecycle) (cid : TaskId) :
    cancelActiveChildren children cid ≠ some .active := by
  unfold cancelActiveChildren
  cases children cid with
  | none => simp
  | some st => cases st <;> simp

private theorem cancelActiveChildren_none_iff
    (children : TaskId → Option ChildLifecycle) (cid : TaskId) :
    cancelActiveChildren children cid = none ↔ children cid = none := by
  unfold cancelActiveChildren
  cases children cid with
  | none => simp
  | some st => cases st <;> simp

private theorem cancelActiveChildren_no_orphan
    (children : TaskId → Option ChildLifecycle) :
    ∀ cid st, cancelActiveChildren children cid = some st → st = .awaited ∨ st = .cancelled := by
  intro cid st h
  unfold cancelActiveChildren at h
  cases hCur : children cid with
  | none => rw [hCur] at h; nomatch h
  | some cur =>
    cases cur <;> rw [hCur] at h <;> injection h with hEq <;> subst hEq
    · exact Or.inr rfl
    · exact Or.inr rfl
    · exact Or.inl rfl
    · exact Or.inr rfl

/-- Small-step concurrent transition system for Primordial v1.2 Swarm Core. -/
inductive SwarmStep : SwarmState → SwarmState → Prop where
  | spawnChild (s : SwarmState) (pid cid : TaskId) (reqMax : Nat)
      (hRun : s.rootPhase = .running)
      (hParentLive : TaskLive s pid)
      (hFreshNeRoot : cid ≠ rootTaskId)
      (hFreshChild : s.children cid = none) :
      SwarmStep s { s with
        children  := updateTask s.children cid (some .active)
        taskMax   := updateTask s.taskMax cid (attenuateBudget reqMax (s.taskMax pid))
        ancestors := updateTask s.ancestors cid (cid :: s.ancestors pid) }

  | finishChild (s : SwarmState) (cid : TaskId)
      (hRun : s.rootPhase = .running)
      (hActive : s.children cid = some .active) :
      SwarmStep s { s with
        children := updateTask s.children cid (some .finished) }

  | awaitChild (s : SwarmState) (cid : TaskId)
      (hRun : s.rootPhase = .running)
      (hWaitable : s.children cid = some .active ∨ s.children cid = some .finished) :
      SwarmStep s { s with
        children := updateTask s.children cid (some .awaited) }

  | cancelChild (s : SwarmState) (cid : TaskId)
      (hRun : s.rootPhase = .running)
      (hCancelable : s.children cid = some .active ∨ s.children cid = some .finished) :
      SwarmStep s { s with
        children := updateTask s.children cid (some .cancelled) }

  | cancelAllChildren (s : SwarmState)
      (hRun : s.rootPhase = .running) :
      SwarmStep s { s with
        children := cancelActiveChildren s.children }

  | reserveForeign (s : SwarmState) (tid : TaskId) (a : EventAddr)
      (hRun : s.rootPhase = .running)
      (hLive : TaskLive s tid)
      (hNoEv : ¬ hasSwarmEvent s a)
      (hNoInt : ¬ hasSwarmIntent s a)
      (hTreeBud : ∀ anc, anc ∈ s.ancestors tid → s.taskUsed anc < s.taskMax anc) :
      SwarmStep s { s with
        intents      := { addr := a, taskId := tid, kind := .foreignCall, role := none } :: s.intents
        foreignExecs := updateAddr s.foreignExecs a (s.foreignExecs a + 1)
        taskUsed     := chargeAncestors s.taskUsed (s.ancestors tid)
        totalCalls   := s.totalCalls + 1 }

  | commitForeign (s : SwarmState) (a : EventAddr) (resHash : Nat)
      (hRun : s.rootPhase = .running)
      (hNoEv : ¬ hasSwarmEvent s a)
      (hHasInt : ∃ i, i ∈ s.intents ∧ i.addr = a ∧ i.kind = .foreignCall) :
      SwarmStep s { s with
        events := { addr := a, kind := .foreignCall, resultHash := resHash } :: s.events }

  | reserveModel (s : SwarmState) (tid : TaskId) (a : EventAddr) (r : Role)
      (hRun : s.rootPhase = .running)
      (hLive : TaskLive s tid)
      (hNoEv : ¬ hasSwarmEvent s a)
      (hNoInt : ¬ hasSwarmIntent s a)
      (hTreeBud : ∀ anc, anc ∈ s.ancestors tid → s.taskUsed anc < s.taskMax anc)
      (hRoleBud : s.roleUsed r < s.roleMaxCalls r) :
      SwarmStep s { s with
        intents    := { addr := a, taskId := tid, kind := .modelCall, role := some r } :: s.intents
        taskUsed   := chargeAncestors s.taskUsed (s.ancestors tid)
        roleUsed   := updateRole s.roleUsed r (s.roleUsed r + 1)
        totalCalls := s.totalCalls + 1 }

  | retryModel (s : SwarmState) (tid : TaskId) (a : EventAddr) (r : Role)
      (hRun : s.rootPhase = .running)
      (hLive : TaskLive s tid)
      (hNoEv : ¬ hasSwarmEvent s a)
      (hHasModelInt : ∃ i, i ∈ s.intents ∧ i.addr = a ∧ i.kind = .modelCall)
      (hTreeBud : ∀ anc, anc ∈ s.ancestors tid → s.taskUsed anc < s.taskMax anc)
      (hRoleBud : s.roleUsed r < s.roleMaxCalls r) :
      SwarmStep s { s with
        intents    := { addr := a, taskId := tid, kind := .modelCall, role := some r } :: s.intents
        taskUsed   := chargeAncestors s.taskUsed (s.ancestors tid)
        roleUsed   := updateRole s.roleUsed r (s.roleUsed r + 1)
        totalCalls := s.totalCalls + 1 }

  | commitModel (s : SwarmState) (a : EventAddr) (resHash : Nat)
      (hRun : s.rootPhase = .running)
      (hNoEv : ¬ hasSwarmEvent s a)
      (hHasInt : ∃ i, i ∈ s.intents ∧ i.addr = a ∧ i.kind = .modelCall) :
      SwarmStep s { s with
        events := { addr := a, kind := .modelCall, resultHash := resHash } :: s.events }

  | postBoard (s : SwarmState) (tid : TaskId) (b : BoardName) (eid : EntryId)
      (a : EventAddr) (ph : Nat)
      (hRun : s.rootPhase = .running)
      (hLive : TaskLive s tid)
      (hNoEv : ¬ hasSwarmEvent s a)
      (hNoEntry : ∀ e, e ∈ s.board b → e.entryId ≠ eid) :
      SwarmStep s { s with
        board := updateBoard s.board b
          (s.board b ++ [{ seq := s.boardNextSeq b, entryId := eid, postAddr := a,
                           author := tid, payloadHash := ph }])
        boardNextSeq := updateBoard s.boardNextSeq b (s.boardNextSeq b + 1)
        events := { addr := a, kind := .boardPost, resultHash := s.boardNextSeq b } :: s.events }

  | postBoardIdempotent (s : SwarmState) (tid : TaskId) (b : BoardName) (eid : EntryId)
      (a : EventAddr) (existing : BoardEntry)
      (hRun : s.rootPhase = .running)
      (hLive : TaskLive s tid)
      (hNoEv : ¬ hasSwarmEvent s a)
      (hExists : existing ∈ s.board b ∧ existing.entryId = eid) :
      SwarmStep s { s with
        events := { addr := a, kind := .boardPost, resultHash := existing.seq } :: s.events }

  | replayEvent (s : SwarmState) (ev : SwarmEvent)
      (hEv : ev ∈ s.events) :
      SwarmStep s s

  | completeRoot (s : SwarmState)
      (hRun : s.rootPhase = .running) :
      SwarmStep s { s with
        children  := cancelActiveChildren s.children
        rootPhase := .completed }

/-- Reflexive-transitive closure of `SwarmStep`. -/
inductive SwarmReachable : SwarmState → SwarmState → Prop where
  | refl (s : SwarmState) : SwarmReachable s s
  | step {s1 s2 s3 : SwarmState} : SwarmReachable s1 s2 → SwarmStep s2 s3 → SwarmReachable s1 s3

/-! ### Pairwise & Filter Helper Lemmas -/

private theorem pairwise_append_singleton {α : Type} {R : α → α → Prop}
    {xs : List α} {x : α}
    (hp : xs.Pairwise R) (hall : ∀ y, y ∈ xs → R y x) :
    (xs ++ [x]).Pairwise R := by
  induction xs with
  | nil =>
    exact List.Pairwise.cons (fun _ h => nomatch h) List.Pairwise.nil
  | cons hd tl ih =>
    cases hp with
    | cons hhd htl =>
      refine List.Pairwise.cons ?_ (ih htl (fun y hy => hall y (List.Mem.tail _ hy)))
      intro y hy
      rcases List.mem_append.mp hy with hyl | hyr
      · exact hhd y hyl
      · simp at hyr
        subst hyr
        exact hall hd (List.Mem.head _)

private theorem eq_of_pairwise_lt {α : Type} {f : α → Nat} {xs : List α}
    (hp : xs.Pairwise (fun a b => f a < f b))
    {a b : α} (ha : a ∈ xs) (hb : b ∈ xs) (hEq : f a = f b) : a = b := by
  induction hp with
  | nil => nomatch ha
  | @cons hd tl hhd htl ih =>
    cases ha with
    | head =>
      cases hb with
      | head => rfl
      | tail _ hbt => exact False.elim (Nat.ne_of_lt (hhd b hbt) hEq)
    | tail _ hat =>
      cases hb with
      | head => exact False.elim (Nat.ne_of_lt (hhd a hat) hEq.symm)
      | tail _ hbt => exact ih hat hbt

private theorem filter_empty_of_all_ne {xs : List BoardEntry} {a : EventAddr}
    (h : ∀ e, e ∈ xs → e.postAddr ≠ a) :
    xs.filter (fun e => e.postAddr == a) = [] := by
  induction xs with
  | nil => rfl
  | cons hd tl ih =>
    have hneq : (hd.postAddr == a) = false := beq_false_of_ne (h hd (List.Mem.head _))
    simp only [List.filter, hneq]
    exact ih (fun e he => h e (List.Mem.tail _ he))

private theorem filter_length_le_one_of_pairwise_ne {xs : List BoardEntry} {a : EventAddr}
    (hp : xs.Pairwise (fun e1 e2 => e1.postAddr ≠ e2.postAddr)) :
    (xs.filter (fun e => e.postAddr == a)).length ≤ 1 := by
  induction hp with
  | nil => exact Nat.zero_le 1
  | @cons hd tl hhd htl ih =>
    cases hcmp : (hd.postAddr == a) with
    | false =>
      simp only [List.filter, hcmp]
      exact ih
    | true =>
      have heq : hd.postAddr = a := beq_iff_eq.mp hcmp
      simp only [List.filter, hcmp]
      rw [filter_empty_of_all_ne (fun y hy => fun hyEq => hhd y hy (heq.trans hyEq.symm))]
      exact Nat.le_refl 1

/-! ### Master Inductive Invariant (`SwarmInv`) -/

structure SwarmInv (s : SwarmState) : Prop where
  rootMaxUnchanged      : s.taskMax rootTaskId = s.rootMaxCalls
  rootNotChild          : s.children rootTaskId = none
  rootInLiveAncestors   : ∀ t, TaskLive s t → rootTaskId ∈ s.ancestors t
  ancestorsAllocated    : ∀ t anc, TaskLive s t → anc ∈ s.ancestors t → anc = rootTaskId ∨ s.children anc ≠ none
  unallocatedZeroUsed   : ∀ t, t ≠ rootTaskId → s.children t = none → s.taskUsed t = 0
  taskBudgetBounded     : ∀ t, s.taskUsed t ≤ s.taskMax t
  childMaxBounded       : ∀ t, s.taskMax t ≤ s.rootMaxCalls
  totalCallsEqRootUsed  : s.totalCalls = s.taskUsed rootTaskId
  intentsLenEqTotal     : s.intents.length = s.totalCalls
  roleBudgetBounded     : ∀ r, s.roleUsed r ≤ s.roleMaxCalls r
  foreignZeroWithoutInt : ∀ a, ¬ hasSwarmIntent s a → s.foreignExecs a = 0
  foreignAtMostOne      : ∀ a, s.foreignExecs a ≤ 1
  uniqueEvents          : ∀ e1 e2, e1 ∈ s.events → e2 ∈ s.events → e1.addr = e2.addr → e1 = e2
  boardNextSeqPos       : ∀ b, 1 ≤ s.boardNextSeq b
  boardSeqBounds        : ∀ b e, e ∈ s.board b → 1 ≤ e.seq ∧ e.seq < s.boardNextSeq b
  boardSeqIncreasing    : ∀ b, (s.board b).Pairwise (fun e1 e2 => e1.seq < e2.seq)
  boardUniqueEntryId    : ∀ b e1 e2, e1 ∈ s.board b → e2 ∈ s.board b → e1.entryId = e2.entryId → e1 = e2
  boardHasEvent         : ∀ b e, e ∈ s.board b → hasSwarmEvent s e.postAddr
  boardPairwisePostAddr : ∀ b, (s.board b).Pairwise (fun e1 e2 => e1.postAddr ≠ e2.postAddr)
  completedNoOrphan     : s.rootPhase = .completed → ∀ cid st, s.children cid = some st → st = .awaited ∨ st = .cancelled

private theorem initSwarmState_inv (rootMax : Nat) (roleMax : Role → Nat) :
    SwarmInv (initSwarmState rootMax roleMax) where
  rootMaxUnchanged := by simp [initSwarmState]
  rootNotChild := rfl
  rootInLiveAncestors := by
    intro t ht
    cases ht with
    | inl hEq =>
      subst hEq
      simp [initSwarmState]
    | inr hC => simp [initSwarmState] at hC
  ancestorsAllocated := by
    intro t anc ht hAnc
    cases ht with
    | inl hEq =>
      subst hEq
      simp only [initSwarmState, ite_true, List.mem_singleton] at hAnc
      exact Or.inl hAnc
    | inr hC => simp [initSwarmState] at hC
  unallocatedZeroUsed := fun _ _ _ => rfl
  taskBudgetBounded := fun _ => Nat.zero_le _
  childMaxBounded := by
    intro t
    simp only [initSwarmState]
    split
    · exact Nat.le_refl rootMax
    · exact Nat.zero_le rootMax
  totalCallsEqRootUsed := rfl
  intentsLenEqTotal := rfl
  roleBudgetBounded := fun _ => Nat.zero_le _
  foreignZeroWithoutInt := fun _ _ => rfl
  foreignAtMostOne := fun _ => Nat.zero_le 1
  uniqueEvents := fun _ _ h1 => nomatch h1
  boardNextSeqPos := fun _ => Nat.le_refl 1
  boardSeqBounds := fun _ _ h => nomatch h
  boardSeqIncreasing := fun _ => List.Pairwise.nil
  boardUniqueEntryId := fun _ _ _ h1 => nomatch h1
  boardHasEvent := fun _ _ h => nomatch h
  boardPairwisePostAddr := fun _ => List.Pairwise.nil
  completedNoOrphan := fun h => nomatch h

private theorem step_preserves_swarmInv {s s' : SwarmState}
    (hInv : SwarmInv s) (hStep : SwarmStep s s') : SwarmInv s' := by
  cases hStep with
  | spawnChild pid cid reqMax hRun hParentLive hFreshNeRoot hFreshChild =>
    refine {
      rootMaxUnchanged := by
        simp only [updateTask, hFreshNeRoot.symm, ite_false]
        exact hInv.rootMaxUnchanged
      rootNotChild := by
        simp only [updateTask, hFreshNeRoot.symm, ite_false]
        exact hInv.rootNotChild
      rootInLiveAncestors := fun t ht => ?_
      ancestorsAllocated := fun t anc ht hAnc => ?_
      unallocatedZeroUsed := fun t hNeRoot hNone => ?_
      taskBudgetBounded := fun t => ?_
      childMaxBounded := fun t => ?_
      totalCallsEqRootUsed := hInv.totalCallsEqRootUsed
      intentsLenEqTotal := hInv.intentsLenEqTotal
      roleBudgetBounded := hInv.roleBudgetBounded
      foreignZeroWithoutInt := hInv.foreignZeroWithoutInt
      foreignAtMostOne := hInv.foreignAtMostOne
      uniqueEvents := hInv.uniqueEvents
      boardNextSeqPos := hInv.boardNextSeqPos
      boardSeqBounds := hInv.boardSeqBounds
      boardSeqIncreasing := hInv.boardSeqIncreasing
      boardUniqueEntryId := hInv.boardUniqueEntryId
      boardHasEvent := hInv.boardHasEvent
      boardPairwisePostAddr := hInv.boardPairwisePostAddr
      completedNoOrphan := fun hComp => by rw [hRun] at hComp; nomatch hComp
    }
    · by_cases htc : t = cid
      · subst htc
        simp only [updateTask, ite_true]
        exact List.Mem.tail _ (hInv.rootInLiveAncestors pid hParentLive)
      · simp only [updateTask, htc, ite_false]
        have htPrev : TaskLive s t := by
          cases ht with
          | inl hR => exact Or.inl hR
          | inr hC =>
            simp only [updateTask, htc, ite_false] at hC
            exact Or.inr hC
        exact hInv.rootInLiveAncestors t htPrev
    · by_cases htc : t = cid
      · subst htc
        simp only [updateTask, ite_true] at hAnc
        cases hAnc with
        | head =>
          right
          simp [updateTask]
        | tail _ hPrev =>
          cases hInv.ancestorsAllocated pid anc hParentLive hPrev with
          | inl hR => exact Or.inl hR
          | inr hSome =>
            right
            by_cases hac : anc = t
            · subst hac; simp [updateTask]
            · simp only [updateTask, hac, ite_false]; exact hSome
      · simp only [updateTask, htc, ite_false] at hAnc
        have htPrev : TaskLive s t := by
          cases ht with
          | inl hR => exact Or.inl hR
          | inr hC =>
            simp only [updateTask, htc, ite_false] at hC
            exact Or.inr hC
        cases hInv.ancestorsAllocated t anc htPrev hAnc with
        | inl hR => exact Or.inl hR
        | inr hSome =>
          right
          by_cases hac : anc = cid
          · subst hac; simp [updateTask]
          · simp only [updateTask, hac, ite_false]; exact hSome
    · by_cases htc : t = cid
      · subst htc
        simp [updateTask] at hNone
      · simp only [updateTask, htc, ite_false] at hNone
        exact hInv.unallocatedZeroUsed t hNeRoot hNone
    · by_cases htc : t = cid
      · subst htc
        simp only [updateTask, ite_true]
        rw [hInv.unallocatedZeroUsed t hFreshNeRoot hFreshChild]
        exact Nat.zero_le _
      · simp only [updateTask, htc, ite_false]
        exact hInv.taskBudgetBounded t
    · by_cases htc : t = cid
      · subst htc
        simp only [updateTask, ite_true]
        exact Nat.le_trans (attenuateBudget_le reqMax (s.taskMax pid)) (hInv.childMaxBounded pid)
      · simp only [updateTask, htc, ite_false]
        exact hInv.childMaxBounded t
  | finishChild cid hRun hActive =>
    have hNeRoot : cid ≠ rootTaskId := by
      intro hEq; subst hEq; rw [hInv.rootNotChild] at hActive; nomatch hActive
    have hLiveShrink : ∀ t, (t = rootTaskId ∨ updateTask s.children cid (some .finished) t = some .active) → TaskLive s t := by
      intro t ht
      cases ht with
      | inl hR => exact Or.inl hR
      | inr hC =>
        by_cases htc : t = cid
        · subst htc; simp [updateTask] at hC
        · simp only [updateTask, htc, ite_false] at hC; exact Or.inr hC
    refine { hInv with
      rootNotChild := by simp only [updateTask, hNeRoot.symm, ite_false]; exact hInv.rootNotChild
      rootInLiveAncestors := fun t ht => hInv.rootInLiveAncestors t (hLiveShrink t ht)
      ancestorsAllocated := fun t anc ht hAnc => by
        cases hInv.ancestorsAllocated t anc (hLiveShrink t ht) hAnc with
        | inl hR => exact Or.inl hR
        | inr hSome =>
          right
          by_cases hac : anc = cid
          · subst hac; simp [updateTask]
          · simp only [updateTask, hac, ite_false]; exact hSome
      unallocatedZeroUsed := fun t hNeR hNone => by
        by_cases htc : t = cid
        · subst htc; simp [updateTask] at hNone
        · simp only [updateTask, htc, ite_false] at hNone
          exact hInv.unallocatedZeroUsed t hNeR hNone
      completedNoOrphan := fun hComp => by rw [hRun] at hComp; nomatch hComp
    }
  | awaitChild cid hRun hWaitable =>
    have hNeRoot : cid ≠ rootTaskId := by
      intro hEq; subst hEq
      cases hWaitable with
      | inl h => rw [hInv.rootNotChild] at h; nomatch h
      | inr h => rw [hInv.rootNotChild] at h; nomatch h
    have hLiveShrink : ∀ t, (t = rootTaskId ∨ updateTask s.children cid (some .awaited) t = some .active) → TaskLive s t := by
      intro t ht
      cases ht with
      | inl hR => exact Or.inl hR
      | inr hC =>
        by_cases htc : t = cid
        · subst htc; simp [updateTask] at hC
        · simp only [updateTask, htc, ite_false] at hC; exact Or.inr hC
    refine { hInv with
      rootNotChild := by simp only [updateTask, hNeRoot.symm, ite_false]; exact hInv.rootNotChild
      rootInLiveAncestors := fun t ht => hInv.rootInLiveAncestors t (hLiveShrink t ht)
      ancestorsAllocated := fun t anc ht hAnc => by
        cases hInv.ancestorsAllocated t anc (hLiveShrink t ht) hAnc with
        | inl hR => exact Or.inl hR
        | inr hSome =>
          right
          by_cases hac : anc = cid
          · subst hac; simp [updateTask]
          · simp only [updateTask, hac, ite_false]; exact hSome
      unallocatedZeroUsed := fun t hNeR hNone => by
        by_cases htc : t = cid
        · subst htc; simp [updateTask] at hNone
        · simp only [updateTask, htc, ite_false] at hNone
          exact hInv.unallocatedZeroUsed t hNeR hNone
      completedNoOrphan := fun hComp => by rw [hRun] at hComp; nomatch hComp
    }
  | cancelChild cid hRun hCancelable =>
    have hNeRoot : cid ≠ rootTaskId := by
      intro hEq; subst hEq
      cases hCancelable with
      | inl h => rw [hInv.rootNotChild] at h; nomatch h
      | inr h => rw [hInv.rootNotChild] at h; nomatch h
    have hLiveShrink : ∀ t, (t = rootTaskId ∨ updateTask s.children cid (some .cancelled) t = some .active) → TaskLive s t := by
      intro t ht
      cases ht with
      | inl hR => exact Or.inl hR
      | inr hC =>
        by_cases htc : t = cid
        · subst htc; simp [updateTask] at hC
        · simp only [updateTask, htc, ite_false] at hC; exact Or.inr hC
    refine { hInv with
      rootNotChild := by simp only [updateTask, hNeRoot.symm, ite_false]; exact hInv.rootNotChild
      rootInLiveAncestors := fun t ht => hInv.rootInLiveAncestors t (hLiveShrink t ht)
      ancestorsAllocated := fun t anc ht hAnc => by
        cases hInv.ancestorsAllocated t anc (hLiveShrink t ht) hAnc with
        | inl hR => exact Or.inl hR
        | inr hSome =>
          right
          by_cases hac : anc = cid
          · subst hac; simp [updateTask]
          · simp only [updateTask, hac, ite_false]; exact hSome
      unallocatedZeroUsed := fun t hNeR hNone => by
        by_cases htc : t = cid
        · subst htc; simp [updateTask] at hNone
        · simp only [updateTask, htc, ite_false] at hNone
          exact hInv.unallocatedZeroUsed t hNeR hNone
      completedNoOrphan := fun hComp => by rw [hRun] at hComp; nomatch hComp
    }
  | cancelAllChildren hRun =>
    have hLiveShrink : ∀ t, (t = rootTaskId ∨ cancelActiveChildren s.children t = some .active) → TaskLive s t := by
      intro t ht
      cases ht with
      | inl hR => exact Or.inl hR
      | inr hC => exact False.elim (cancelActiveChildren_ne_active s.children t hC)
    refine { hInv with
      rootNotChild := (cancelActiveChildren_none_iff s.children rootTaskId).mpr hInv.rootNotChild
      rootInLiveAncestors := fun t ht => hInv.rootInLiveAncestors t (hLiveShrink t ht)
      ancestorsAllocated := fun t anc ht hAnc => by
        cases hInv.ancestorsAllocated t anc (hLiveShrink t ht) hAnc with
        | inl hR => exact Or.inl hR
        | inr hSome =>
          right
          intro hNone
          exact hSome ((cancelActiveChildren_none_iff s.children anc).mp hNone)
      unallocatedZeroUsed := fun t hNeR hNone =>
        hInv.unallocatedZeroUsed t hNeR ((cancelActiveChildren_none_iff s.children t).mp hNone)
      completedNoOrphan := fun hComp => by rw [hRun] at hComp; nomatch hComp
    }
  | reserveForeign tid a hRun hLive hNoEv hNoInt hTreeBud =>
    have hRootIn : rootTaskId ∈ s.ancestors tid := hInv.rootInLiveAncestors tid hLive
    refine { hInv with
      unallocatedZeroUsed := fun t hNeRoot hNone => by
        have hNotIn : t ∉ s.ancestors tid := by
          intro hMem
          cases hInv.ancestorsAllocated tid t hLive hMem with
          | inl hR => exact hNeRoot hR
          | inr hSome => exact hSome hNone
        simp only [chargeAncestors, hNotIn, ite_false]
        exact hInv.unallocatedZeroUsed t hNeRoot hNone
      taskBudgetBounded := fun t => by
        by_cases hMem : t ∈ s.ancestors tid
        · simp only [chargeAncestors, hMem, ite_true]
          exact Nat.succ_le_of_lt (hTreeBud t hMem)
        · simp only [chargeAncestors, hMem, ite_false]
          exact hInv.taskBudgetBounded t
      totalCallsEqRootUsed := by
        simp only [chargeAncestors, hRootIn, ite_true]
        exact congrArg (· + 1) hInv.totalCallsEqRootUsed
      intentsLenEqTotal := by
        simp only [List.length]
        exact congrArg (· + 1) hInv.intentsLenEqTotal
      foreignZeroWithoutInt := fun x hx => by
        have hNe : x ≠ a := fun hxa => hx ⟨_, List.Mem.head _, hxa.symm⟩
        simp only [updateAddr, hNe, ite_false]
        exact hInv.foreignZeroWithoutInt x (fun ⟨i, hm, ha⟩ => hx ⟨i, List.Mem.tail _ hm, ha⟩)
      foreignAtMostOne := fun x => by
        by_cases hxa : x = a
        · subst hxa
          simp only [updateAddr, ite_true]
          rw [hInv.foreignZeroWithoutInt x hNoInt]
          exact Nat.le_refl 1
        · simp only [updateAddr, hxa, ite_false]
          exact hInv.foreignAtMostOne x
      completedNoOrphan := fun hComp => by rw [hRun] at hComp; nomatch hComp
    }
  | commitForeign a resHash hRun hNoEv hHasInt =>
    refine { hInv with
      uniqueEvents := fun e1 e2 h1 h2 ha => by
        cases h1 with
        | head =>
          cases h2 with
          | head => rfl
          | tail _ h2t => exact False.elim (hNoEv ⟨e2, h2t, ha.symm⟩)
        | tail _ h1t =>
          cases h2 with
          | head => exact False.elim (hNoEv ⟨e1, h1t, ha⟩)
          | tail _ h2t => exact hInv.uniqueEvents e1 e2 h1t h2t ha
      boardHasEvent := fun b e he =>
        let ⟨ev, hEvMem, hEvAddr⟩ := hInv.boardHasEvent b e he
        ⟨ev, List.Mem.tail _ hEvMem, hEvAddr⟩
      completedNoOrphan := fun hComp => by rw [hRun] at hComp; nomatch hComp
    }
  | reserveModel tid a r hRun hLive hNoEv hNoInt hTreeBud hRoleBud =>
    have hRootIn : rootTaskId ∈ s.ancestors tid := hInv.rootInLiveAncestors tid hLive
    refine { hInv with
      unallocatedZeroUsed := fun t hNeRoot hNone => by
        have hNotIn : t ∉ s.ancestors tid := by
          intro hMem
          cases hInv.ancestorsAllocated tid t hLive hMem with
          | inl hR => exact hNeRoot hR
          | inr hSome => exact hSome hNone
        simp only [chargeAncestors, hNotIn, ite_false]
        exact hInv.unallocatedZeroUsed t hNeRoot hNone
      taskBudgetBounded := fun t => by
        by_cases hMem : t ∈ s.ancestors tid
        · simp only [chargeAncestors, hMem, ite_true]
          exact Nat.succ_le_of_lt (hTreeBud t hMem)
        · simp only [chargeAncestors, hMem, ite_false]
          exact hInv.taskBudgetBounded t
      totalCallsEqRootUsed := by
        simp only [chargeAncestors, hRootIn, ite_true]
        exact congrArg (· + 1) hInv.totalCallsEqRootUsed
      intentsLenEqTotal := by
        simp only [List.length]
        exact congrArg (· + 1) hInv.intentsLenEqTotal
      roleBudgetBounded := fun r' => by
        by_cases hr : r' = r
        · subst hr
          simp only [updateRole, ite_true]
          exact Nat.succ_le_of_lt hRoleBud
        · simp only [updateRole, hr, ite_false]
          exact hInv.roleBudgetBounded r'
      foreignZeroWithoutInt := fun x hx =>
        hInv.foreignZeroWithoutInt x (fun ⟨i, hm, ha⟩ => hx ⟨i, List.Mem.tail _ hm, ha⟩)
      completedNoOrphan := fun hComp => by rw [hRun] at hComp; nomatch hComp
    }
  | retryModel tid a r hRun hLive hNoEv hHasModelInt hTreeBud hRoleBud =>
    have hRootIn : rootTaskId ∈ s.ancestors tid := hInv.rootInLiveAncestors tid hLive
    refine { hInv with
      unallocatedZeroUsed := fun t hNeRoot hNone => by
        have hNotIn : t ∉ s.ancestors tid := by
          intro hMem
          cases hInv.ancestorsAllocated tid t hLive hMem with
          | inl hR => exact hNeRoot hR
          | inr hSome => exact hSome hNone
        simp only [chargeAncestors, hNotIn, ite_false]
        exact hInv.unallocatedZeroUsed t hNeRoot hNone
      taskBudgetBounded := fun t => by
        by_cases hMem : t ∈ s.ancestors tid
        · simp only [chargeAncestors, hMem, ite_true]
          exact Nat.succ_le_of_lt (hTreeBud t hMem)
        · simp only [chargeAncestors, hMem, ite_false]
          exact hInv.taskBudgetBounded t
      totalCallsEqRootUsed := by
        simp only [chargeAncestors, hRootIn, ite_true]
        exact congrArg (· + 1) hInv.totalCallsEqRootUsed
      intentsLenEqTotal := by
        simp only [List.length]
        exact congrArg (· + 1) hInv.intentsLenEqTotal
      roleBudgetBounded := fun r' => by
        by_cases hr : r' = r
        · subst hr
          simp only [updateRole, ite_true]
          exact Nat.succ_le_of_lt hRoleBud
        · simp only [updateRole, hr, ite_false]
          exact hInv.roleBudgetBounded r'
      foreignZeroWithoutInt := fun x hx =>
        hInv.foreignZeroWithoutInt x (fun ⟨i, hm, ha⟩ => hx ⟨i, List.Mem.tail _ hm, ha⟩)
      completedNoOrphan := fun hComp => by rw [hRun] at hComp; nomatch hComp
    }
  | commitModel a resHash hRun hNoEv hHasInt =>
    refine { hInv with
      uniqueEvents := fun e1 e2 h1 h2 ha => by
        cases h1 with
        | head =>
          cases h2 with
          | head => rfl
          | tail _ h2t => exact False.elim (hNoEv ⟨e2, h2t, ha.symm⟩)
        | tail _ h1t =>
          cases h2 with
          | head => exact False.elim (hNoEv ⟨e1, h1t, ha⟩)
          | tail _ h2t => exact hInv.uniqueEvents e1 e2 h1t h2t ha
      boardHasEvent := fun b e he =>
        let ⟨ev, hEvMem, hEvAddr⟩ := hInv.boardHasEvent b e he
        ⟨ev, List.Mem.tail _ hEvMem, hEvAddr⟩
      completedNoOrphan := fun hComp => by rw [hRun] at hComp; nomatch hComp
    }
  | postBoard tid b eid a ph hRun hLive hNoEv hNoEntry =>
    have hNextPos : 1 ≤ s.boardNextSeq b := hInv.boardNextSeqPos b
    refine { hInv with
      uniqueEvents := fun e1 e2 h1 h2 ha => by
        cases h1 with
        | head =>
          cases h2 with
          | head => rfl
          | tail _ h2t => exact False.elim (hNoEv ⟨e2, h2t, ha.symm⟩)
        | tail _ h1t =>
          cases h2 with
          | head => exact False.elim (hNoEv ⟨e1, h1t, ha⟩)
          | tail _ h2t => exact hInv.uniqueEvents e1 e2 h1t h2t ha
      boardNextSeqPos := fun b' => by
        by_cases hbb : b' = b
        · subst hbb
          simp only [updateBoard, ite_true]
          exact Nat.le_trans (hInv.boardNextSeqPos b') (Nat.le_succ _)
        · simp only [updateBoard, hbb, ite_false]
          exact hInv.boardNextSeqPos b'
      boardSeqBounds := fun b' e he => by
        by_cases hbb : b' = b
        · subst hbb
          simp only [updateBoard, ite_true] at he ⊢
          rcases List.mem_append.mp he with hl | hr
          · have ⟨h1, h2⟩ := hInv.boardSeqBounds b' e hl
            exact ⟨h1, Nat.lt_succ_of_lt h2⟩
          · simp at hr
            subst hr
            exact ⟨hNextPos, Nat.lt_succ_self _⟩
        · simp only [updateBoard, hbb, ite_false] at he ⊢
          exact hInv.boardSeqBounds b' e he
      boardSeqIncreasing := fun b' => by
        by_cases hbb : b' = b
        · subst hbb
          simp only [updateBoard, ite_true]
          exact pairwise_append_singleton (hInv.boardSeqIncreasing b')
            (fun y hy => (hInv.boardSeqBounds b' y hy).2)
        · simp only [updateBoard, hbb, ite_false]
          exact hInv.boardSeqIncreasing b'
      boardUniqueEntryId := fun b' e1 e2 h1 h2 hId => by
        by_cases hbb : b' = b
        · subst hbb
          simp only [updateBoard, ite_true] at h1 h2
          rcases List.mem_append.mp h1 with h1l | h1r <;>
          rcases List.mem_append.mp h2 with h2l | h2r
          · exact hInv.boardUniqueEntryId b' e1 e2 h1l h2l hId
          · simp at h2r; subst h2r
            exact False.elim (hNoEntry e1 h1l hId)
          · simp at h1r; subst h1r
            exact False.elim (hNoEntry e2 h2l hId.symm)
          · simp at h1r h2r; rw [h1r, h2r]
        · simp only [updateBoard, hbb, ite_false] at h1 h2
          exact hInv.boardUniqueEntryId b' e1 e2 h1 h2 hId
      boardHasEvent := fun b' e he => by
        by_cases hbb : b' = b
        · subst hbb
          simp only [updateBoard, ite_true] at he
          rcases List.mem_append.mp he with hl | hr
          · let ⟨ev, hEvMem, hEvAddr⟩ := hInv.boardHasEvent b' e hl
            exact ⟨ev, List.Mem.tail _ hEvMem, hEvAddr⟩
          · simp at hr; subst hr
            exact ⟨_, List.Mem.head _, rfl⟩
        · simp only [updateBoard, hbb, ite_false] at he
          let ⟨ev, hEvMem, hEvAddr⟩ := hInv.boardHasEvent b' e he
          exact ⟨ev, List.Mem.tail _ hEvMem, hEvAddr⟩
      boardPairwisePostAddr := fun b' => by
        by_cases hbb : b' = b
        · subst hbb
          simp only [updateBoard, ite_true]
          exact pairwise_append_singleton (hInv.boardPairwisePostAddr b')
            (fun y hy => fun hEq => by
              have hEq' : y.postAddr = a := hEq
              exact hNoEv (hEq' ▸ hInv.boardHasEvent b' y hy))
        · simp only [updateBoard, hbb, ite_false]
          exact hInv.boardPairwisePostAddr b'
      completedNoOrphan := fun hComp => by rw [hRun] at hComp; nomatch hComp
    }
  | postBoardIdempotent tid b eid a existing hRun hLive hNoEv hExists =>
    refine { hInv with
      uniqueEvents := fun e1 e2 h1 h2 ha => by
        cases h1 with
        | head =>
          cases h2 with
          | head => rfl
          | tail _ h2t => exact False.elim (hNoEv ⟨e2, h2t, ha.symm⟩)
        | tail _ h1t =>
          cases h2 with
          | head => exact False.elim (hNoEv ⟨e1, h1t, ha⟩)
          | tail _ h2t => exact hInv.uniqueEvents e1 e2 h1t h2t ha
      boardHasEvent := fun b' e he =>
        let ⟨ev, hEvMem, hEvAddr⟩ := hInv.boardHasEvent b' e he
        ⟨ev, List.Mem.tail _ hEvMem, hEvAddr⟩
      completedNoOrphan := fun hComp => by rw [hRun] at hComp; nomatch hComp
    }
  | replayEvent ev hEv =>
    exact hInv
  | completeRoot _ =>
    have hLiveShrink : ∀ t, (t = rootTaskId ∨ cancelActiveChildren s.children t = some .active) → TaskLive s t := by
      intro t ht
      cases ht with
      | inl hR => exact Or.inl hR
      | inr hC => exact False.elim (cancelActiveChildren_ne_active s.children t hC)
    refine { hInv with
      rootNotChild := (cancelActiveChildren_none_iff s.children rootTaskId).mpr hInv.rootNotChild
      rootInLiveAncestors := fun t ht => hInv.rootInLiveAncestors t (hLiveShrink t ht)
      ancestorsAllocated := fun t anc ht hAnc => by
        cases hInv.ancestorsAllocated t anc (hLiveShrink t ht) hAnc with
        | inl hR => exact Or.inl hR
        | inr hSome =>
          right
          intro hNone
          exact hSome ((cancelActiveChildren_none_iff s.children anc).mp hNone)
      unallocatedZeroUsed := fun t hNeR hNone =>
        hInv.unallocatedZeroUsed t hNeR ((cancelActiveChildren_none_iff s.children t).mp hNone)
      completedNoOrphan := fun _ => cancelActiveChildren_no_orphan s.children
    }

private theorem swarmReachable_inv {rootMax : Nat} {roleMax : Role → Nat} {s : SwarmState}
    (hReach : SwarmReachable (initSwarmState rootMax roleMax) s) : SwarmInv s := by
  induction hReach with
  | refl => exact initSwarmState_inv rootMax roleMax
  | step _ hStep ih => exact step_preserves_swarmInv ih hStep

private theorem step_events_monotonic {s s' : SwarmState} {ev : SwarmEvent}
    (hStep : SwarmStep s s') (hEv : ev ∈ s.events) : ev ∈ s'.events := by
  cases hStep <;> first | exact hEv | exact List.Mem.tail _ hEv

private theorem step_board_prefix {s s' : SwarmState}
    (hStep : SwarmStep s s') (b : BoardName) :
    ∃ suffix, s'.board b = s.board b ++ suffix := by
  cases hStep with
  | postBoard tid b' eid a ph _ _ _ _ =>
    by_cases hbb : b = b'
    · subst hbb
      exact ⟨[{ seq := s.boardNextSeq b, entryId := eid, postAddr := a,
                 author := tid, payloadHash := ph }], by simp [updateBoard]⟩
    · exact ⟨[], by simp [updateBoard, hbb]⟩
  | _ => exact ⟨[], by simp⟩

private theorem step_board_filter_stable_on_committed {s s' : SwarmState} {ev : SwarmEvent}
    (hStep : SwarmStep s s') (hEv : ev ∈ s.events) (b : BoardName) :
    (s'.board b).filter (fun e => e.postAddr == ev.addr) =
    (s.board b).filter (fun e => e.postAddr == ev.addr) := by
  cases hStep with
  | postBoard tid b' eid a ph _ _ hNoEv _ =>
    by_cases hbb : b = b'
    · subst hbb
      have hNe : a ≠ ev.addr := fun hEq => hNoEv ⟨ev, hEv, hEq.symm⟩
      have hBeq : (a == ev.addr) = false := beq_false_of_ne hNe
      simp [updateBoard, List.filter_append, hBeq]
    · simp [updateBoard, hbb]
  | _ => rfl

/-! ### Mechanized Swarm Invariants S2, S3, S4, S6 -/

/-- Theorem S2: Across any multi-step trace with concurrent child tasks, every foreign
    endpoint at any address executes at most once, and committed event results are unique
    per address. -/
theorem parallel_foreign_at_most_once
    (hReach : SwarmReachable (initSwarmState rootMax roleMax) s) (a : EventAddr) :
    s.foreignExecs a ≤ 1 ∧
    (∀ e1 e2, e1 ∈ s.events → e2 ∈ s.events → e1.addr = e2.addr → e1 = e2) := by
  have inv := swarmReachable_inv hReach
  exact ⟨inv.foreignAtMostOne a, inv.uniqueEvents⟩

/-- Theorem S3: Budget conservation across arbitrary nested parent + child trees and
    per-role ceilings. Total calls across the entire tree never exceed root `maxCalls`,
    every task respects its attenuated sub-budget, and every role `r` respects
    `roleMaxCalls r`. -/
theorem swarm_budget_conservation
    (hReach : SwarmReachable (initSwarmState rootMax roleMax) s) :
    s.totalCalls ≤ s.rootMaxCalls ∧
    s.intents.length ≤ s.rootMaxCalls ∧
    (∀ t, s.taskUsed t ≤ s.taskMax t) ∧
    (∀ t, s.taskMax t ≤ s.rootMaxCalls) ∧
    (∀ r, s.roleUsed r ≤ s.roleMaxCalls r) := by
  have inv := swarmReachable_inv hReach
  have hTotal : s.totalCalls ≤ s.rootMaxCalls := by
    rw [inv.totalCallsEqRootUsed, ← inv.rootMaxUnchanged]
    exact inv.taskBudgetBounded rootTaskId
  refine ⟨hTotal, ?_, inv.taskBudgetBounded, inv.childMaxBounded, inv.roleBudgetBounded⟩
  rw [inv.intentsLenEqTotal]
  exact hTotal

private theorem reachable_trans {s1 s2 s3 : SwarmState}
    (h1 : SwarmReachable s1 s2) (h2 : SwarmReachable s2 s3) : SwarmReachable s1 s3 := by
  induction h2 with
  | refl => exact h1
  | step _ hStep ih => exact SwarmReachable.step ih hStep

private theorem reachable_board_prefix {s s' : SwarmState}
    (hMore : SwarmReachable s s') (b : BoardName) :
    ∃ suffix, s'.board b = s.board b ++ suffix := by
  induction hMore with
  | refl => exact ⟨[], by simp⟩
  | step _ hStep ih =>
    rcases ih with ⟨suf1, hEq1⟩
    rcases step_board_prefix hStep b with ⟨suf2, hEq2⟩
    exact ⟨suf1 ++ suf2, by rw [hEq2, hEq1, List.append_assoc]⟩

private theorem reachable_board_filter_stable {s s' : SwarmState} {ev : SwarmEvent}
    (hMore : SwarmReachable s s') (hEv : ev ∈ s.events) (b : BoardName) :
    ev ∈ s'.events ∧
    (s'.board b).filter (fun e => e.postAddr == ev.addr) =
    (s.board b).filter (fun e => e.postAddr == ev.addr) := by
  induction hMore with
  | refl => exact ⟨hEv, rfl⟩
  | step _ hStep ih =>
    exact ⟨step_events_monotonic hStep ih.1,
           (step_board_filter_stable_on_committed hStep ih.1 b).trans ih.2⟩

/-- Theorem S4: Typed append-only blackboard monotonicity, strict sequence ordering &
    uniqueness per board, and idempotent replay zero-duplication at any event address. -/
theorem board_append_only_monotonic
    (hInit : SwarmReachable (initSwarmState rootMax roleMax) s)
    (hMore : SwarmReachable s s')
    (b : BoardName) :
    (∀ e, e ∈ s.board b → e ∈ s'.board b) ∧
    (∃ suffix, s'.board b = s.board b ++ suffix) ∧
    (s'.board b).Pairwise (fun e1 e2 => e1.seq < e2.seq) ∧
    (∀ e1 e2, e1 ∈ s'.board b → e2 ∈ s'.board b → e1.seq = e2.seq → e1 = e2) ∧
    (∀ e1 e2, e1 ∈ s'.board b → e2 ∈ s'.board b → e1.entryId = e2.entryId → e1 = e2) ∧
    (∀ a, ((s'.board b).filter (fun e => e.postAddr == a)).length ≤ 1) ∧
    (∀ ev, ev ∈ s.events →
      SwarmStep s s ∧
      (s'.board b).filter (fun e => e.postAddr == ev.addr) =
      (s.board b).filter (fun e => e.postAddr == ev.addr)) := by
  have inv' := swarmReachable_inv (reachable_trans hInit hMore)
  have hPrefix := reachable_board_prefix hMore b
  have hMem : ∀ e, e ∈ s.board b → e ∈ s'.board b := by
    intro e he
    rcases hPrefix with ⟨suf, hEq⟩
    rw [hEq]
    exact List.mem_append_left suf he
  refine ⟨hMem, hPrefix, inv'.boardSeqIncreasing b,
    fun e1 e2 h1 h2 hSeq => eq_of_pairwise_lt (inv'.boardSeqIncreasing b) h1 h2 hSeq,
    inv'.boardUniqueEntryId b,
    fun a => filter_length_le_one_of_pairwise_ne (inv'.boardPairwisePostAddr b),
    fun ev hEv => ⟨SwarmStep.replayEvent s ev hEv, (reachable_board_filter_stable hMore hEv b).2⟩⟩

/-- Theorem S6: Structured TaskGroup zero-orphan guarantee.
    (1) Safety: in any reachable state where the root task is `.completed`, every spawned
        child in `s.children` is either `.awaited` or `.cancelled` (zero orphaned `.active`
        or un-reaped `.finished` children).
    (2) Unconditional scope-exit cancellation (`TaskGroup::close()`): from ANY reachable
        `.running` state—even with arbitrarily many un-awaited `.active` or `.finished`
        children—`completeRoot` transitions unconditionally to a reachable `.completed`
        state `s'` in which every `.awaited` child stays `.awaited`, every `.active` or
        `.finished` child becomes `.cancelled`, and zero orphans remain. -/
theorem taskgroup_zero_orphan
    (hReach : SwarmReachable (initSwarmState rootMax roleMax) s) :
    (s.rootPhase = .completed →
      ∀ cid st, s.children cid = some st → st = .awaited ∨ st = .cancelled) ∧
    (s.rootPhase = .running →
      ∃ s', SwarmStep s s' ∧
        SwarmReachable (initSwarmState rootMax roleMax) s' ∧
        s'.rootPhase = .completed ∧
        (∀ cid, s.children cid = some .awaited → s'.children cid = some .awaited) ∧
        (∀ cid, (s.children cid = some .active ∨ s.children cid = some .finished) →
          s'.children cid = some .cancelled) ∧
        (∀ cid st, s'.children cid = some st → st = .awaited ∨ st = .cancelled)) := by
  refine ⟨(swarmReachable_inv hReach).completedNoOrphan, ?_⟩
  intro hRun
  let s' : SwarmState := { s with children := cancelActiveChildren s.children, rootPhase := .completed }
  have hStep : SwarmStep s s' := SwarmStep.completeRoot s hRun
  have hReach' : SwarmReachable (initSwarmState rootMax roleMax) s' :=
    SwarmReachable.step hReach hStep
  refine ⟨s', hStep, hReach', rfl, ?_, ?_, (swarmReachable_inv hReach').completedNoOrphan rfl⟩
  · intro cid hAw
    simp [s', cancelActiveChildren, hAw]
  · intro cid hUnreaped
    cases hUnreaped with
    | inl hAct => simp [s', cancelActiveChildren, hAct]
    | inr hFin => simp [s', cancelActiveChildren, hFin]

#print axioms child_address_prefix_disjoint
#print axioms parallel_foreign_at_most_once
#print axioms swarm_budget_conservation
#print axioms board_append_only_monotonic
#print axioms dual_bilattice_laws
#print axioms taskgroup_zero_orphan

end PrimordialSwarm
