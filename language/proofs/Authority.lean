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
end PrimordialAuthority
