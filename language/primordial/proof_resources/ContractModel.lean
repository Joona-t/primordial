-- SPDX-License-Identifier: AGPL-3.0-or-later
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
