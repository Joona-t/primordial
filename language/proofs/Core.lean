-- SPDX-License-Identifier: AGPL-3.0-or-later
import Init

/- Untyped syntax: well-formedness is a separate proposition, not baked into Expr. -/
namespace Primordial
inductive Ty where
  | int | bool | text | unit
  deriving DecidableEq, Repr
inductive Value where
  | int (n : Int)
  | bool (b : Bool)
  | text (s : String)
  | unit
  deriving DecidableEq, Repr

def valueTy : Value → Ty
  | .int _ => .int | .bool _ => .bool | .text _ => .text | .unit => .unit
inductive Expr where
  | lit (v : Value)
  | var (index : Nat)
  | letE (rhs body : Expr)
  | branch (condition yes no : Expr)
  | call (name : Nat) (arg : Expr)
  deriving Repr
structure Function where
  parameter : Ty
  result : Ty
  body : Expr
abbrev Program := List Function

inductive Typed (p : Program) : List Ty → Expr → Ty → Prop where
  | lit : Typed p ctx (.lit v) (valueTy v)
  | var : ctx[index]? = some ty → Typed p ctx (.var index) ty
  | letE : Typed p ctx rhs argTy → Typed p (argTy :: ctx) body ty →
      Typed p ctx (.letE rhs body) ty
  | branch : Typed p ctx condition .bool → Typed p ctx yes ty →
      Typed p ctx no ty → Typed p ctx (.branch condition yes no) ty
  | call : p[name]? = some fn → Typed p ctx arg fn.parameter →
      Typed p ctx (.call name arg) fn.result

def ProgramTyped (p : Program) : Prop :=
  ∀ (name : Nat) (fn : Function), p[name]? = some fn → Typed p [fn.parameter] fn.body fn.result

def EnvironmentTyped (ctx : List Ty) (env : List Value) : Prop :=
  ∀ (i : Nat) (ty : Ty), ctx[i]? = some ty → ∃ v, env[i]? = some v ∧ valueTy v = ty

/-- Substitution of a typed value into the newest lexical binder. -/
theorem substitution_environment (h : EnvironmentTyped ctx env) (hv : valueTy v = ty) :
    EnvironmentTyped (ty :: ctx) (v :: env) := by
  intro i t hi
  cases i with
  | zero =>
    simp only [List.getElem?_cons_zero, Option.some.injEq] at hi
    exact ⟨v, rfl, hv.trans hi⟩
  | succ i =>
    simp only [List.getElem?_cons_succ] at hi ⊢
    exact h i t hi

theorem empty_environment : EnvironmentTyped [] [] := by
  intro i t h
  simp at h

theorem parameter_substitution (hv : valueTy v = ty) : EnvironmentTyped [ty] [v] :=
  substitution_environment empty_environment hv

inductive Result where
  | value (v : Value)
  | exhausted
  | stuck
  deriving DecidableEq, Repr

/-- Fuel bounds evaluation derivation depth. It does not assert runtime counter parity. -/
def eval : Nat → Program → List Value → Expr → Result
  | 0, _, _, _ => .exhausted
  | _ + 1, _, _, .lit v => .value v
  | _ + 1, _, env, .var i => match env[i]? with
      | some v => .value v | none => .stuck
  | fuel + 1, p, env, .letE rhs body => match eval fuel p env rhs with
      | .value v => eval fuel p (v :: env) body
      | .exhausted => .exhausted | .stuck => .stuck
  | fuel + 1, p, env, .branch condition yes no => match eval fuel p env condition with
      | .value (.bool true) => eval fuel p env yes
      | .value (.bool false) => eval fuel p env no
      | .exhausted => .exhausted | _ => .stuck
  | fuel + 1, p, env, .call name arg => match p[name]? with
      | none => .stuck
      | some fn => match eval fuel p env arg with
        | .value v => eval fuel p [v] fn.body
        | .exhausted => .exhausted | .stuck => .stuck

inductive Safe (ty : Ty) : Result → Prop where
  | exhausted : Safe ty .exhausted
  | value : valueTy v = ty → Safe ty (.value v)

/-- Type-safe fuel evaluation: a typed program cannot hit missing-variable,
missing-function or non-boolean-branch errors. Recursion may exhaust fuel. -/
theorem typed_evaluation_safety (fuel : Nat) (hp : ProgramTyped p)
    (he : EnvironmentTyped ctx env) (ht : Typed p ctx e ty) :
    Safe ty (eval fuel p env e) := by
  induction fuel generalizing ctx env e ty with
  | zero => exact .exhausted
  | succ fuel ih =>
    cases ht with
    | lit => exact .value rfl
    | var h =>
      obtain ⟨v, henv, hv⟩ := he _ _ h
      simp only [eval, henv]
      exact .value hv
    | @letE ctx rhs argTy body ty ha hb =>
      have sa := ih he ha
      cases hresult : eval fuel p env rhs with
      | exhausted => simp only [eval, hresult]; exact .exhausted
      | stuck => rw [hresult] at sa; cases sa
      | value v =>
        rw [hresult] at sa
        cases sa with
        | value hv =>
          simp only [eval, hresult]
          exact ih (substitution_environment he hv) hb
    | @branch ctx condition yes ty no hc hy hn =>
      have sc := ih he hc
      cases hresult : eval fuel p env condition with
      | exhausted => simp only [eval, hresult]; exact .exhausted
      | stuck => rw [hresult] at sc; cases sc
      | value v =>
        rw [hresult] at sc
        cases sc with
        | value hv =>
          cases v with
          | int n => contradiction
          | text s => contradiction
          | unit => contradiction
          | bool b =>
            cases b with
            | false => simp only [eval, hresult]; exact ih he hn
            | true => simp only [eval, hresult]; exact ih he hy
    | @call name fn ctx arg lookup ha =>
      have sa := ih he ha
      cases hresult : eval fuel p env arg with
      | exhausted => simp only [eval, lookup, hresult]; exact .exhausted
      | stuck => rw [hresult] at sa; cases sa
      | value v =>
        rw [hresult] at sa
        cases sa with
        | value hv =>
          simp only [eval, lookup, hresult]
          exact ih (parameter_substitution hv) (hp _ _ lookup)

theorem no_stuck (fuel : Nat) (hp : ProgramTyped p)
    (he : EnvironmentTyped ctx env) (ht : Typed p ctx e ty) :
    eval fuel p env e ≠ .stuck := by
  intro h
  have hs := typed_evaluation_safety fuel hp he ht
  rw [h] at hs
  cases hs

/-- A successful result retains the source judgement's type. -/
theorem result_preservation (hp : ProgramTyped p) (he : EnvironmentTyped ctx env)
    (ht : Typed p ctx e ty) (h : eval fuel p env e = .value v) : valueTy v = ty := by
  have hs := typed_evaluation_safety fuel hp he ht
  rw [h] at hs
  cases hs with
  | value hv => exact hv

#print axioms substitution_environment
#print axioms parameter_substitution
#print axioms typed_evaluation_safety
#print axioms no_stuck
#print axioms result_preservation
end Primordial
