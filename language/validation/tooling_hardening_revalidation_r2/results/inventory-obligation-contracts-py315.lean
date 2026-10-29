import Init
namespace PrimordialContract
inductive V where
  | int (n : Int)
  | bool (b : Bool)
  | text (s : String)
  | unit
  | ok (value : V)
  | err (reason : String)
  | fault
  deriving DecidableEq, BEq, Repr

def checked (n : Int) : V :=
  if -9223372036854775808 ≤ n ∧ n ≤ 9223372036854775807 then .int n else .fault

def binary (op : Nat) (a b : V) : V := match op, a, b with
  | 0, .int x, .int y => checked (x + y)
  | 1, .int x, .int y => checked (x - y)
  | 2, .int x, .int y => checked (x * y)
  | 3, x, y => .bool (decide (x = y))
  | 4, x, y => .bool (decide (x ≠ y))
  | 5, .int x, .int y => .bool (decide (x < y))
  | 6, .int x, .int y => .bool (decide (x ≤ y))
  | 7, .int x, .int y => .bool (decide (x > y))
  | 8, .int x, .int y => .bool (decide (x ≥ y))
  | _, _, _ => .fault

def unary (op : Nat) (a : V) : V := match op, a with
  | 0, .int n => checked (-n)
  | 1, .bool b => .bool (!b)
  | _, _ => .fault

def select (condition : V) (yes no : Unit → V) : V := match condition with
  | .bool true => yes () | .bool false => no () | _ => .fault

def bind (value : V) (body : V → V) : V := match value with
  | .fault => .fault | other => body other

def both (a : V) (b : Unit → V) : V := match a with
  | .bool false => .bool false | .bool true => b () | _ => .fault

def either (a : V) (b : Unit → V) : V := match a with
  | .bool true => .bool true | .bool false => b () | _ => .fault

/-- Equality is exact over the generated value encoding, not an external oracle. -/
def satisfies (actual expected : V) : Bool :=
  match actual, expected with
  | .fault, _ => false | _, .fault => false | a, b => decide (a = b)
end PrimordialContract

namespace PrimordialContract
set_option linter.unusedVariables false
set_option maxRecDepth 4096
set_option maxHeartbeats 8000000
def f12 (v1 : V) (v2 : V) : V := (select (bind v2 (fun v3 => (bind (V.int (0 : Int)) (fun v4 => (binary 6 v3 v4))))) (fun _ => (bind (V.text (String.ofList [(Char.ofNat 113),(Char.ofNat 117),(Char.ofNat 97),(Char.ofNat 110),(Char.ofNat 116),(Char.ofNat 105),(Char.ofNat 116),(Char.ofNat 121),(Char.ofNat 32),(Char.ofNat 109),(Char.ofNat 117),(Char.ofNat 115),(Char.ofNat 116),(Char.ofNat 32),(Char.ofNat 98),(Char.ofNat 101),(Char.ofNat 32),(Char.ofNat 112),(Char.ofNat 111),(Char.ofNat 115),(Char.ofNat 105),(Char.ofNat 116),(Char.ofNat 105),(Char.ofNat 118),(Char.ofNat 101)])) (fun v5 => (match v5 with | .text s => .err s | _ => .fault)))) (fun _ => (select (bind v2 (fun v6 => (bind v1 (fun v7 => (binary 7 v6 v7))))) (fun _ => (bind (V.text (String.ofList [(Char.ofNat 105),(Char.ofNat 110),(Char.ofNat 115),(Char.ofNat 117),(Char.ofNat 102),(Char.ofNat 102),(Char.ofNat 105),(Char.ofNat 99),(Char.ofNat 105),(Char.ofNat 101),(Char.ofNat 110),(Char.ofNat 116),(Char.ofNat 32),(Char.ofNat 115),(Char.ofNat 116),(Char.ofNat 111),(Char.ofNat 99),(Char.ofNat 107)])) (fun v8 => (match v8 with | .text s => .err s | _ => .fault)))) (fun _ => (bind (bind v1 (fun v9 => (bind v2 (fun v10 => (binary 1 v9 v10))))) (fun v11 => (V.ok v11)))))))
def expected (x0 : V) (x1 : V) : V := (select (bind x1 (fun v12 => (bind (V.int (0 : Int)) (fun v13 => (binary 6 v12 v13))))) (fun _ => (V.err (String.ofList [(Char.ofNat 113),(Char.ofNat 117),(Char.ofNat 97),(Char.ofNat 110),(Char.ofNat 116),(Char.ofNat 105),(Char.ofNat 116),(Char.ofNat 121),(Char.ofNat 32),(Char.ofNat 109),(Char.ofNat 117),(Char.ofNat 115),(Char.ofNat 116),(Char.ofNat 32),(Char.ofNat 98),(Char.ofNat 101),(Char.ofNat 32),(Char.ofNat 112),(Char.ofNat 111),(Char.ofNat 115),(Char.ofNat 105),(Char.ofNat 116),(Char.ofNat 105),(Char.ofNat 118),(Char.ofNat 101)]))) (fun _ => (select (bind x1 (fun v14 => (bind x0 (fun v15 => (binary 7 v14 v15))))) (fun _ => (V.err (String.ofList [(Char.ofNat 105),(Char.ofNat 110),(Char.ofNat 115),(Char.ofNat 117),(Char.ofNat 102),(Char.ofNat 102),(Char.ofNat 105),(Char.ofNat 99),(Char.ofNat 105),(Char.ofNat 101),(Char.ofNat 110),(Char.ofNat 116),(Char.ofNat 32),(Char.ofNat 115),(Char.ofNat 116),(Char.ofNat 111),(Char.ofNat 99),(Char.ofNat 107)]))) (fun _ => (V.ok (bind x0 (fun v16 => (bind x1 (fun v17 => (binary 1 v16 v17))))))))))
def outputRefinement (result : V) : Bool := (match result with | .ok v => (match v with | .int n => decide ((0 : Int) ≤ n ∧ n ≤ (9223372036854775807 : Int)) | _ => false) | .err _ => true | _ => false)
theorem obligation_1 : (satisfies (f12 (V.int (0 : Int)) (V.int (-9223372036854775808 : Int))) (expected (V.int (0 : Int)) (V.int (-9223372036854775808 : Int))) && outputRefinement (f12 (V.int (0 : Int)) (V.int (-9223372036854775808 : Int)))) = true := by decide
#print axioms obligation_1
theorem obligation_2 : (satisfies (f12 (V.int (0 : Int)) (V.int (-1 : Int))) (expected (V.int (0 : Int)) (V.int (-1 : Int))) && outputRefinement (f12 (V.int (0 : Int)) (V.int (-1 : Int)))) = true := by decide
#print axioms obligation_2
theorem obligation_3 : (satisfies (f12 (V.int (0 : Int)) (V.int (0 : Int))) (expected (V.int (0 : Int)) (V.int (0 : Int))) && outputRefinement (f12 (V.int (0 : Int)) (V.int (0 : Int)))) = true := by decide
#print axioms obligation_3
theorem obligation_4 : (satisfies (f12 (V.int (0 : Int)) (V.int (1 : Int))) (expected (V.int (0 : Int)) (V.int (1 : Int))) && outputRefinement (f12 (V.int (0 : Int)) (V.int (1 : Int)))) = true := by decide
#print axioms obligation_4
theorem obligation_5 : (satisfies (f12 (V.int (0 : Int)) (V.int (2 : Int))) (expected (V.int (0 : Int)) (V.int (2 : Int))) && outputRefinement (f12 (V.int (0 : Int)) (V.int (2 : Int)))) = true := by decide
#print axioms obligation_5
theorem obligation_6 : (satisfies (f12 (V.int (0 : Int)) (V.int (6 : Int))) (expected (V.int (0 : Int)) (V.int (6 : Int))) && outputRefinement (f12 (V.int (0 : Int)) (V.int (6 : Int)))) = true := by decide
#print axioms obligation_6
theorem obligation_7 : (satisfies (f12 (V.int (0 : Int)) (V.int (9223372036854775807 : Int))) (expected (V.int (0 : Int)) (V.int (9223372036854775807 : Int))) && outputRefinement (f12 (V.int (0 : Int)) (V.int (9223372036854775807 : Int)))) = true := by decide
#print axioms obligation_7
theorem obligation_8 : (satisfies (f12 (V.int (1 : Int)) (V.int (-9223372036854775808 : Int))) (expected (V.int (1 : Int)) (V.int (-9223372036854775808 : Int))) && outputRefinement (f12 (V.int (1 : Int)) (V.int (-9223372036854775808 : Int)))) = true := by decide
#print axioms obligation_8
theorem obligation_9 : (satisfies (f12 (V.int (1 : Int)) (V.int (-1 : Int))) (expected (V.int (1 : Int)) (V.int (-1 : Int))) && outputRefinement (f12 (V.int (1 : Int)) (V.int (-1 : Int)))) = true := by decide
#print axioms obligation_9
theorem obligation_10 : (satisfies (f12 (V.int (1 : Int)) (V.int (0 : Int))) (expected (V.int (1 : Int)) (V.int (0 : Int))) && outputRefinement (f12 (V.int (1 : Int)) (V.int (0 : Int)))) = true := by decide
#print axioms obligation_10
theorem obligation_11 : (satisfies (f12 (V.int (1 : Int)) (V.int (1 : Int))) (expected (V.int (1 : Int)) (V.int (1 : Int))) && outputRefinement (f12 (V.int (1 : Int)) (V.int (1 : Int)))) = true := by decide
#print axioms obligation_11
theorem obligation_12 : (satisfies (f12 (V.int (1 : Int)) (V.int (2 : Int))) (expected (V.int (1 : Int)) (V.int (2 : Int))) && outputRefinement (f12 (V.int (1 : Int)) (V.int (2 : Int)))) = true := by decide
#print axioms obligation_12
theorem obligation_13 : (satisfies (f12 (V.int (1 : Int)) (V.int (6 : Int))) (expected (V.int (1 : Int)) (V.int (6 : Int))) && outputRefinement (f12 (V.int (1 : Int)) (V.int (6 : Int)))) = true := by decide
#print axioms obligation_13
theorem obligation_14 : (satisfies (f12 (V.int (1 : Int)) (V.int (9223372036854775807 : Int))) (expected (V.int (1 : Int)) (V.int (9223372036854775807 : Int))) && outputRefinement (f12 (V.int (1 : Int)) (V.int (9223372036854775807 : Int)))) = true := by decide
#print axioms obligation_14
theorem obligation_15 : (satisfies (f12 (V.int (2 : Int)) (V.int (-9223372036854775808 : Int))) (expected (V.int (2 : Int)) (V.int (-9223372036854775808 : Int))) && outputRefinement (f12 (V.int (2 : Int)) (V.int (-9223372036854775808 : Int)))) = true := by decide
#print axioms obligation_15
theorem obligation_16 : (satisfies (f12 (V.int (2 : Int)) (V.int (-1 : Int))) (expected (V.int (2 : Int)) (V.int (-1 : Int))) && outputRefinement (f12 (V.int (2 : Int)) (V.int (-1 : Int)))) = true := by decide
#print axioms obligation_16
theorem obligation_17 : (satisfies (f12 (V.int (2 : Int)) (V.int (0 : Int))) (expected (V.int (2 : Int)) (V.int (0 : Int))) && outputRefinement (f12 (V.int (2 : Int)) (V.int (0 : Int)))) = true := by decide
#print axioms obligation_17
theorem obligation_18 : (satisfies (f12 (V.int (2 : Int)) (V.int (1 : Int))) (expected (V.int (2 : Int)) (V.int (1 : Int))) && outputRefinement (f12 (V.int (2 : Int)) (V.int (1 : Int)))) = true := by decide
#print axioms obligation_18
theorem obligation_19 : (satisfies (f12 (V.int (2 : Int)) (V.int (2 : Int))) (expected (V.int (2 : Int)) (V.int (2 : Int))) && outputRefinement (f12 (V.int (2 : Int)) (V.int (2 : Int)))) = true := by decide
#print axioms obligation_19
theorem obligation_20 : (satisfies (f12 (V.int (2 : Int)) (V.int (6 : Int))) (expected (V.int (2 : Int)) (V.int (6 : Int))) && outputRefinement (f12 (V.int (2 : Int)) (V.int (6 : Int)))) = true := by decide
#print axioms obligation_20
theorem obligation_21 : (satisfies (f12 (V.int (2 : Int)) (V.int (9223372036854775807 : Int))) (expected (V.int (2 : Int)) (V.int (9223372036854775807 : Int))) && outputRefinement (f12 (V.int (2 : Int)) (V.int (9223372036854775807 : Int)))) = true := by decide
#print axioms obligation_21
theorem obligation_22 : (satisfies (f12 (V.int (5 : Int)) (V.int (-9223372036854775808 : Int))) (expected (V.int (5 : Int)) (V.int (-9223372036854775808 : Int))) && outputRefinement (f12 (V.int (5 : Int)) (V.int (-9223372036854775808 : Int)))) = true := by decide
#print axioms obligation_22
theorem obligation_23 : (satisfies (f12 (V.int (5 : Int)) (V.int (-1 : Int))) (expected (V.int (5 : Int)) (V.int (-1 : Int))) && outputRefinement (f12 (V.int (5 : Int)) (V.int (-1 : Int)))) = true := by decide
#print axioms obligation_23
theorem obligation_24 : (satisfies (f12 (V.int (5 : Int)) (V.int (0 : Int))) (expected (V.int (5 : Int)) (V.int (0 : Int))) && outputRefinement (f12 (V.int (5 : Int)) (V.int (0 : Int)))) = true := by decide
#print axioms obligation_24
theorem obligation_25 : (satisfies (f12 (V.int (5 : Int)) (V.int (1 : Int))) (expected (V.int (5 : Int)) (V.int (1 : Int))) && outputRefinement (f12 (V.int (5 : Int)) (V.int (1 : Int)))) = true := by decide
#print axioms obligation_25
theorem obligation_26 : (satisfies (f12 (V.int (5 : Int)) (V.int (2 : Int))) (expected (V.int (5 : Int)) (V.int (2 : Int))) && outputRefinement (f12 (V.int (5 : Int)) (V.int (2 : Int)))) = true := by decide
#print axioms obligation_26
theorem obligation_27 : (satisfies (f12 (V.int (5 : Int)) (V.int (6 : Int))) (expected (V.int (5 : Int)) (V.int (6 : Int))) && outputRefinement (f12 (V.int (5 : Int)) (V.int (6 : Int)))) = true := by decide
#print axioms obligation_27
theorem obligation_28 : (satisfies (f12 (V.int (5 : Int)) (V.int (9223372036854775807 : Int))) (expected (V.int (5 : Int)) (V.int (9223372036854775807 : Int))) && outputRefinement (f12 (V.int (5 : Int)) (V.int (9223372036854775807 : Int)))) = true := by decide
#print axioms obligation_28
theorem obligation_29 : (satisfies (f12 (V.int (9223372036854775807 : Int)) (V.int (-9223372036854775808 : Int))) (expected (V.int (9223372036854775807 : Int)) (V.int (-9223372036854775808 : Int))) && outputRefinement (f12 (V.int (9223372036854775807 : Int)) (V.int (-9223372036854775808 : Int)))) = true := by decide
#print axioms obligation_29
theorem obligation_30 : (satisfies (f12 (V.int (9223372036854775807 : Int)) (V.int (-1 : Int))) (expected (V.int (9223372036854775807 : Int)) (V.int (-1 : Int))) && outputRefinement (f12 (V.int (9223372036854775807 : Int)) (V.int (-1 : Int)))) = true := by decide
#print axioms obligation_30
theorem obligation_31 : (satisfies (f12 (V.int (9223372036854775807 : Int)) (V.int (0 : Int))) (expected (V.int (9223372036854775807 : Int)) (V.int (0 : Int))) && outputRefinement (f12 (V.int (9223372036854775807 : Int)) (V.int (0 : Int)))) = true := by decide
#print axioms obligation_31
theorem obligation_32 : (satisfies (f12 (V.int (9223372036854775807 : Int)) (V.int (1 : Int))) (expected (V.int (9223372036854775807 : Int)) (V.int (1 : Int))) && outputRefinement (f12 (V.int (9223372036854775807 : Int)) (V.int (1 : Int)))) = true := by decide
#print axioms obligation_32
theorem obligation_33 : (satisfies (f12 (V.int (9223372036854775807 : Int)) (V.int (2 : Int))) (expected (V.int (9223372036854775807 : Int)) (V.int (2 : Int))) && outputRefinement (f12 (V.int (9223372036854775807 : Int)) (V.int (2 : Int)))) = true := by decide
#print axioms obligation_33
theorem obligation_34 : (satisfies (f12 (V.int (9223372036854775807 : Int)) (V.int (6 : Int))) (expected (V.int (9223372036854775807 : Int)) (V.int (6 : Int))) && outputRefinement (f12 (V.int (9223372036854775807 : Int)) (V.int (6 : Int)))) = true := by decide
#print axioms obligation_34
theorem obligation_35 : (satisfies (f12 (V.int (9223372036854775807 : Int)) (V.int (9223372036854775807 : Int))) (expected (V.int (9223372036854775807 : Int)) (V.int (9223372036854775807 : Int))) && outputRefinement (f12 (V.int (9223372036854775807 : Int)) (V.int (9223372036854775807 : Int)))) = true := by decide
#print axioms obligation_35
end PrimordialContract
