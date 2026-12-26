-- SPDX-License-Identifier: AGPL-3.0-or-later
import Core
namespace Primordial

def exampleProgram : Program := [
  ⟨.int, .int, .var 0⟩,
  ⟨.bool, .text, .branch (.var 0) (.lit (.text "yes")) (.lit (.text "no"))⟩,
  ⟨.int, .int, .call 2 (.var 0)⟩,
  ⟨.bool, .text, .letE (.var 0) (.call 1 (.var 0))⟩,
  ⟨.bool, .text, .call 3 (.var 0)⟩]

theorem exampleProgram_typed : ProgramTyped exampleProgram := by
  intro name fn lookup
  cases name with
  | zero =>
    simp [exampleProgram] at lookup
    subst fn
    exact .var rfl
  | succ n =>
    cases n with
    | zero =>
      simp [exampleProgram] at lookup
      subst fn
      exact .branch (.var rfl) .lit .lit
    | succ n =>
      cases n with
      | zero =>
        simp [exampleProgram] at lookup
        subst fn
        exact .call rfl (.var rfl)
      | succ n =>
        cases n with
        | zero =>
          simp [exampleProgram] at lookup
          subst fn
          exact .letE (.var rfl) (.call (fn := ⟨.bool, .text, .branch (.var 0) (.lit (.text "yes")) (.lit (.text "no"))⟩) rfl (.var rfl))
        | succ n =>
          cases n with
          | zero =>
            simp [exampleProgram] at lookup
            subst fn
            exact .call (fn := ⟨.bool, .text, .letE (.var 0) (.call 1 (.var 0))⟩) rfl (.var rfl)
          | succ n => simp [exampleProgram] at lookup

theorem example_yes : eval 12 exampleProgram [] (.call 4 (.lit (.bool true))) = .value (.text "yes") := by decide
theorem example_no : eval 12 exampleProgram [] (.call 4 (.lit (.bool false))) = .value (.text "no") := by decide
theorem example_recursion_exhausts : eval 12 exampleProgram [] (.call 2 (.lit (.int 0))) = .exhausted := by decide
#print axioms exampleProgram_typed
#print axioms example_yes
#print axioms example_no
#print axioms example_recursion_exhausts
end Primordial
