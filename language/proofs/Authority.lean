-- SPDX-License-Identifier: AGPL-3.0-or-later
import Init
namespace PrimordialAuthority
abbrev Effect := String
abbrev Resource := String
abbrev Grants := Effect → List Resource

def Granted (grants : Grants) (effect : Effect) (resource : Resource) : Prop :=
  resource ∈ grants effect ∨ "*" ∈ grants effect
instance (grants : Grants) (effect : Effect) (resource : Resource) :
    Decidable (Granted grants effect resource) := inferInstanceAs (Decidable (_ ∨ _))

def Admitted (declared : List Effect) (grants : Grants) (effect : Effect)
    (resource : Resource) : Prop := effect ∈ declared ∧ Granted grants effect resource
instance (declared : List Effect) (grants : Grants) (effect : Effect) (resource : Resource) :
    Decidable (Admitted declared grants effect resource) := inferInstanceAs (Decidable (_ ∧ _))

/-- No invocation token is produced when a requirement or host grant is missing. -/
def monitor (declared : List Effect) (grants : Grants) (effect : Effect)
    (resource : Resource) : Option (Effect × Resource) :=
  if Admitted declared grants effect resource then some (effect, resource) else none

theorem execution_requires_grant
    (h : monitor declared grants effect resource = some token) :
    effect ∈ declared ∧ Granted grants effect resource := by
  unfold monitor at h
  split at h
  next admitted => exact admitted
  next denied => contradiction

theorem ungranted_cannot_execute (h : ¬ Granted grants effect resource) :
    monitor declared grants effect resource = none := by
  unfold monitor
  split
  next admitted => exact False.elim (h admitted.2)
  next _ => rfl

/-- Exact shape of Capabilities.delegate: parent wildcard or child has no
wildcard and every requested named scope is included in the parent. -/
def DelegationAccepted (parent child : Grants) : Prop :=
  ∀ effect, "*" ∈ parent effect ∨
    ("*" ∉ child effect ∧ ∀ resource, resource ∈ child effect → resource ∈ parent effect)

theorem delegation_nonwidening (h : DelegationAccepted parent child)
    (hc : Granted child effect resource) : Granted parent effect resource := by
  cases h effect with
  | inl wildcard => exact Or.inr wildcard
  | inr named =>
    cases hc with
    | inl member => exact Or.inl (named.2 resource member)
    | inr wildcard => exact False.elim (named.1 wildcard)

inductive Descendant (root : Grants) : Grants → Prop where
  | root : Descendant root root
  | child : Descendant root parent → DelegationAccepted parent child → Descendant root child

theorem repeated_delegation_nonwidening (h : Descendant root child)
    (hc : Granted child effect resource) : Granted root effect resource := by
  induction h with
  | root => exact hc
  | child _ delegated ih => exact ih (delegation_nonwidening delegated hc)

theorem descendant_execution_requires_root_grant (hd : Descendant root child)
    (h : monitor declared child effect resource = some token) : Granted root effect resource :=
  repeated_delegation_nonwidening hd (execution_requires_grant h).2

#print axioms execution_requires_grant
#print axioms ungranted_cannot_execute
#print axioms delegation_nonwidening
#print axioms repeated_delegation_nonwidening
#print axioms descendant_execution_requires_root_grant

/-- Swarm scoped effects governed by per-resource attenuation profiles. -/
inductive SwarmEffect where
  | modelCall
  | boardRead
  | boardWrite
  deriving DecidableEq, Repr

def SwarmEffect.toEffect : SwarmEffect → Effect
  | .modelCall  => "model.call"
  | .boardRead  => "board.read"
  | .boardWrite => "board.write"

/-- Named child capability profile attenuating parent grants (`child_profiles`). -/
structure ChildProfile where
  name   : String
  grants : Grants

/-- A child profile is accepted under `parent` iff `DelegationAccepted parent profile.grants`. -/
def ProfileAdmitted (parent : Grants) (profile : ChildProfile) : Prop :=
  DelegationAccepted parent profile.grants

private theorem descendant_wildcard_requires_root_wildcard
    (hd : Descendant root child) (hStar : "*" ∈ child effect) :
    "*" ∈ root effect := by
  induction hd with
  | root => exact hStar
  | child _ hDel ih =>
    cases hDel effect with
    | inl hParentStar => exact ih hParentStar
    | inr hNoStar => exact False.elim (hNoStar.1 hStar)

/-- Attenuating per-role `model.call` / `board.read` / `board.write` grants to a child
    profile across any descendant chain never widens root host grants (including `*`
    wildcard rules): both direct grants and monitored executions require a root grant,
    and a child profile cannot fabricate a `*` wildcard absent from root. -/
theorem role_delegation_nonwidening
    (hd : Descendant root parent)
    (hProf : ProfileAdmitted parent profile)
    (eff : SwarmEffect)
    (resource : Resource) :
    (Granted profile.grants eff.toEffect resource → Granted root eff.toEffect resource) ∧
    (∀ declared token,
      monitor declared profile.grants eff.toEffect resource = some token →
      Granted root eff.toEffect resource) ∧
    ("*" ∈ profile.grants eff.toEffect → "*" ∈ root eff.toEffect) := by
  have hChildDesc : Descendant root profile.grants := Descendant.child hd hProf
  refine ⟨?_, ?_, ?_⟩
  · intro hc
    exact repeated_delegation_nonwidening hChildDesc hc
  · intro declared token hMon
    exact descendant_execution_requires_root_grant hChildDesc hMon
  · intro hStar
    exact descendant_wildcard_requires_root_wildcard hChildDesc hStar

/-- Three-valued epistemic knowledge axis for orthogonal absence observations. -/
inductive ObsKnowledge where
  | known
  | unknown
  | invalid
  deriving DecidableEq, Repr

/-- Three-valued storage durability axis for orthogonal absence observations. -/
inductive ObsStorage where
  | resident
  | recoverable
  | missing
  deriving DecidableEq, Repr

/-- Two-valued capability access axis for orthogonal absence observations. -/
inductive ObsAccess where
  | allowed
  | withheld
  deriving DecidableEq, Repr

/-- 18-element observation state returned by `board_observe` / `state_observe`. -/
structure ObsState where
  knowledge : ObsKnowledge
  storage   : ObsStorage
  access    : ObsAccess
  deriving DecidableEq, Repr

def ObsState.withheldState : ObsState :=
  { knowledge := .unknown, storage := .missing, access := .withheld }

/-- Model of a board or key-value store: each key/board either does not exist (`none`)
    or exists with a list of committed payload hashes (`some entries`). -/
abbrev BoardStore := Resource → Option (List Nat)

/-- Observational semantics of `board_observe`: capability grant is checked strictly
    before consulting `db`, returning `Unknown / Missing / Withheld` on denial. -/
def observeBoard (caps : Grants) (db : BoardStore) (k : Resource) : ObsState :=
  if Granted caps "board.read" k then
    match db k with
    | some (_ :: _) => { knowledge := .known, storage := .resident, access := .allowed }
    | _             => { knowledge := .unknown, storage := .missing, access := .allowed }
  else
    ObsState.withheldState

/-- Guarded runtime variant matching `state_observe` / `board_observe`: raises
    `E_PERMISSION` if `"board.read"` has no grants at all, otherwise returns `observeBoard`. -/
def observeBoardGuarded (caps : Grants) (db : BoardStore) (k : Resource) : Except String ObsState :=
  if caps "board.read" = [] then
    .error "E_PERMISSION"
  else
    .ok (observeBoard caps db k)

/-- Low-equivalence of two stores under `caps`: identical on all permitted keys,
    arbitrary (absent vs empty vs populated) on all unpermitted keys. -/
def StoreLowEquiv (caps : Grants) (db1 db2 : BoardStore) : Prop :=
  ∀ k, Granted caps "board.read" k → db1 k = db2 k

/-- Observational equivalence (noninterference) for `board_observe`:
    (1) For any two board/state stores `db1`, `db2` differing arbitrarily on an unpermitted
        key/board `k`, `observeBoard caps db1 k = observeBoard caps db2 k`, both return
        `Unknown / Missing / Withheld`, and `observeBoardGuarded` is likewise identical
        (zero existence side-channel).
    (2) Any two low-equivalent stores (`StoreLowEquiv caps db1 db2`) are observationally
        indistinguishable across every key `k`. -/
theorem board_withheld_no_oracle
    (caps : Grants) (db1 db2 : BoardStore) :
    (∀ k, ¬ Granted caps "board.read" k →
      observeBoard caps db1 k = observeBoard caps db2 k ∧
      observeBoard caps db1 k = ObsState.withheldState ∧
      observeBoardGuarded caps db1 k = observeBoardGuarded caps db2 k) ∧
    (StoreLowEquiv caps db1 db2 →
      ∀ k, observeBoard caps db1 k = observeBoard caps db2 k ∧
           observeBoardGuarded caps db1 k = observeBoardGuarded caps db2 k) := by
  constructor
  · intro k hDenied
    have hObs1 : observeBoard caps db1 k = ObsState.withheldState := by
      simp [observeBoard, hDenied]
    have hObs2 : observeBoard caps db2 k = ObsState.withheldState := by
      simp [observeBoard, hDenied]
    refine ⟨hObs1.trans hObs2.symm, hObs1, ?_⟩
    unfold observeBoardGuarded
    split
    · rfl
    · rw [hObs1, hObs2]
  · intro hLow k
    have hObs : observeBoard caps db1 k = observeBoard caps db2 k := by
      by_cases hG : Granted caps "board.read" k
      · simp [observeBoard, hG, hLow k hG]
      · simp [observeBoard, hG]
    refine ⟨hObs, ?_⟩
    unfold observeBoardGuarded
    split
    · rfl
    · rw [hObs]

#print axioms role_delegation_nonwidening
#print axioms board_withheld_no_oracle
end PrimordialAuthority
