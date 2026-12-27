import Mathlib

/-!
# Hu-Hwang-Wang cutoff conjecture, formal statement

Adaptive combinatorial group testing (Dorfman screening): a population of `n` items
contains exactly `d` defectives. A test is any subset of the items; it is positive iff
it contains a defective. An adaptive strategy is a binary decision tree whose internal
nodes are tests, the positive branch being taken iff the test meets the defective set.
The strategy must identify the defective set exactly, for every possible defective set
of size `d`. Its cost is the worst-case number of tests (the depth of the tree), and
`M d n` is the least cost of a correct strategy (the minimax number of tests).

The Hu-Hwang-Wang conjecture asserts that individual testing is optimal, in the strong
sense `M d n = n - 1`, whenever `0 < d < n ≤ 3d`. Individual testing always gives
`M d n ≤ n - 1`; the content of the conjecture is the lower bound.

This file states the problem page's MAIN TARGET, not the full conjecture: for some
rational constant `c > 21/8` (beyond the Du-Hwang ratio, valid for every `d ≥ 1`),
`M d n = n - 1` whenever `0 < d < n` and `n ≤ c * d`. A proof names its `c` as the
witness; the full conjecture is the case `c = 3`.

Statement by @gabriellignelli (pull request #55, which states the full conjecture);
the main-target form is from the second reading. The strategy model is unchanged.
-/

namespace Bio
namespace group_testing_hu_hwang_wang_cutoff

/-- A strategy for adaptive group testing on `n` items: at each internal node, test
the subset `s`; go left (`pos`) when the test is positive, i.e. when `s` meets the
defective set, and go right (`neg`) otherwise. A leaf outputs a guessed defective set. -/
inductive Tree (n : ℕ) where
  | leaf (D : Finset (Fin n))
  | node (s : Finset (Fin n)) (pos neg : Tree n)

namespace Tree

/-- The worst-case number of tests of a strategy. -/
def depth {n : ℕ} : Tree n → ℕ
  | leaf _ => 0
  | node _ t f => 1 + max t.depth f.depth

/-- The output of a strategy when the defective set is `D`: follow the branch dictated
by the test outcomes (`s` is positive iff it meets `D`). -/
def run {n : ℕ} (D : Finset (Fin n)) : Tree n → Finset (Fin n)
  | leaf D' => D'
  | node s t f => if s ∩ D = ∅ then f.run D else t.run D

end Tree

/-- A strategy is correct for `d` defectives when it outputs exactly the defective set,
for every defective set of cardinality `d`. -/
def Correct {n : ℕ} (d : ℕ) (T : Tree n) : Prop :=
  ∀ D : Finset (Fin n), D.card = d → T.run D = D

/-- The minimax number of tests: the least depth of a correct strategy for `d`
defectives among `n` items (the infimum of the achievable depths). -/
noncomputable def M (d n : ℕ) : ℕ :=
  sInf {k | ∃ T : Tree n, Correct d T ∧ T.depth ≤ k}

theorem statement :
    ∃ c : ℚ, 21 / 8 < c ∧
      ∀ d n : ℕ, 0 < d → d < n → (n : ℚ) ≤ c * d → M d n = n - 1 := by
  sorry

end group_testing_hu_hwang_wang_cutoff
end Bio
