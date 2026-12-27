import Mathlib

/-!
Formal statement of the biology problem
multitype-final-size-detailed-balance-k3: Interior maximisers of
the multitype SIR final size under detailed balance
(Bizzotto, Ball and Britton, Conjecture 3.1, `k = 3`).
https://lefttosolve.com/biology/p/multitype-final-size-detailed-balance-k3

Source: A. Bizzotto, F. Ball and T. Britton, "Bounds on R0 and
final epidemic size when the next-generation matrix M is only
partially known", arXiv:2602.23885v2 (March 2026).  This statement
formalises the first target named in the problem text: three
types (`k = 3`) with `A = {1, 2, 3}`, so `|A| = 3`.  The general
conjecture for arbitrary `k` and `A` is not stated here.

Definitions from the paper, specialised to `k = 3`.  Types are
`Fin 3`; `pi i > 0` are community fractions with `sum pi = 1`;
`M i j ≥ 0` is a next-generation matrix satisfying detailed
balance `pi i * M i j = pi j * M j i` and having the given row
sums `sum_j M i j = r i`.  The admissible set `M^DB_{pi,r}` of
the paper is `AdmissibleDB` below.  The final attack fractions
`tau` solve `1 - tau j = exp (- sum_i pi i * tau i * M i j / pi j)`
(equation (3) of the paper; under detailed balance this equals
`exp (- sum_i tau i * M j i)`, equation (12) there), and
`taubar = sum_j pi j * tau j`.

Packaging decisions, for reviewer scrutiny:

* The paper takes `tau` to be the (unique positive, when
  `R0 > 1`) solution of the final-size equations, and the problem
  text says "largest solution".  Here `IsFinalSize pi M tau`
  says that `tau` lies in `[0, 1]^3`, solves the equations, and
  is the componentwise greatest such solution (the greatest
  fixed point of the monotone final-size map, which exists by
  Knaster-Tarski; existence is not asserted in the statement).
  Quantifying over this predicate chooses the same `tau` as the
  paper's major-outbreak final size in every case, including the
  boundary cases, without asserting existence or uniqueness.
* "Maximiser ... lies in the interior of `M^DB_{pi,r}(A)`": for
  `|A| = 3 = k` the subset `M^DB_{pi,r}(A)` equals the whole
  admissible set (the defining condition `m_ij = 0` for
  `i, j` outside `A` is empty), and "interior" is the relative
  interior in the affine subspace cut out by detailed balance
  and the row-sum constraints (the ordinary interior in the
  space of `3 × 3` matrices is empty there).  For this
  polytope the relative interior is exactly the admissible
  matrices with every entry strictly positive: the only
  inequalities are `m_ij ≥ 0`, and points with all entries
  positive exist, for instance from the symmetric matrix with
  entries `pi i * r i * pi j * r j / (sum_l pi l * r l)`.  The
  statement therefore uses "maximal `taubar` over admissible
  matrices" plus "`M i j > 0` for all `i, j`" as the interior
  maximiser hypothesis.  Maximality is stated conditionally
  (every admissible competitor, with whichever final size it
  has in the sense above, has no larger `taubar`); existence of
  a maximiser is not asserted.
* The conclusions are those of Conjecture 3.1 specialised to
  `A = {1, 2, 3}`: every `tau i` is positive, and there is a
  common `c > 0` with `1 / (1 - tau i) - r i = c` for all `i`
  (the quantities `f_i` of the paper).  Clause (ii) of
  Theorem 3.7 of the paper, concerning types outside `A`, is
  vacuous when `A` is everything and is not repeated.
* "`taubar` equals the bound `tau*` of Theorem 3.5" is packaged
  in `IsTauStar`: if every `r i ≤ 1` then `tau* = 0`; otherwise
  there is a `lambda > 0` satisfying equation (11) of the paper
  (with `[x]_+ = max x 0`) and `tau*` is the displayed sum of
  positive parts.  The paper asserts that this `lambda` is the
  unique positive solution when some `r i > 1`; uniqueness is
  not asserted here, only that the `lambda` delivered by the
  conclusion satisfies (11) and gives the value of `taubar`.
* Hypothesis `∃ i, 1 < r i` (added in review, Dec 2026). Without it
  the statement is false: if every `r i ≤ 1`, every admissible `M`
  has spectral radius at most `1`, so every final size is `0`; then
  any admissible `M` with all entries positive (e.g. `pi = (1/3, 1/3, 1/3)`,
  every `M i j = 1/6`, `r = (1/2, 1/2, 1/2)`) is an interior maximiser
  and the conclusion `0 < tau i` fails. The paper's Conjecture 3.1 avoids
  this only through `A = ∅`, which is not the case `|A| = 3` stated here.

Statement by @dreadloop (pull request #49); the added hypothesis is from the
second reading.
-/

namespace Bio.multitype_final_size_detailed_balance_k3

/-- The admissible set for three types: nonnegative entries,
detailed balance with respect to `pi`, and row sums `r`. -/
def AdmissibleDB (pi r : Fin 3 → ℝ) (M : Fin 3 → Fin 3 → ℝ) : Prop :=
  (∀ i j : Fin 3, 0 ≤ M i j) ∧
    (∀ i j : Fin 3, pi i * M i j = pi j * M j i) ∧
    (∀ i : Fin 3, ∑ j : Fin 3, M i j = r i)

/-- The final-size equations for three types (equation (3) of
Bizzotto, Ball and Britton 2026). -/
def FinalSizeEq (pi : Fin 3 → ℝ) (M : Fin 3 → Fin 3 → ℝ)
    (tau : Fin 3 → ℝ) : Prop :=
  ∀ j : Fin 3, 1 - tau j =
    Real.exp (-(∑ i : Fin 3, pi i * tau i * M i j / pi j))

/-- The final-size vector: a solution in `[0, 1]^3` that is
componentwise at least as large as every other solution in
`[0, 1]^3` (the largest solution, as in the problem text). -/
def IsFinalSize (pi : Fin 3 → ℝ) (M : Fin 3 → Fin 3 → ℝ)
    (tau : Fin 3 → ℝ) : Prop :=
  (∀ j : Fin 3, 0 ≤ tau j ∧ tau j ≤ 1) ∧ FinalSizeEq pi M tau ∧
    ∀ x : Fin 3 → ℝ, (∀ j : Fin 3, 0 ≤ x j ∧ x j ≤ 1) →
      FinalSizeEq pi M x → ∀ j : Fin 3, x j ≤ tau j

/-- Equation (11) of Theorem 3.5 of Bizzotto, Ball and Britton
2026, with `[x]_+` written as `max x 0`. -/
def TauStarEq (pi r : Fin 3 → ℝ) (lam : ℝ) : Prop :=
  (∑ i : Fin 3, pi i * max (Real.log ((1 + lam * r i) / lam)) 0) =
    ∑ i : Fin 3, r i * pi i * max (1 - lam / (1 + lam * r i)) 0

/-- `s` is the bound `tau*` of Theorem 3.5: `0` when every
row sum is at most `1`, and otherwise the sum of positive
parts at some `lambda > 0` satisfying equation (11). -/
def IsTauStar (pi r : Fin 3 → ℝ) (s : ℝ) : Prop :=
  ((∀ i : Fin 3, r i ≤ 1) → s = 0) ∧
    ((∃ i : Fin 3, 1 < r i) → ∃ lam : ℝ, 0 < lam ∧ TauStarEq pi r lam ∧
      s = ∑ i : Fin 3, pi i * max (1 - lam / (1 + lam * r i)) 0)

theorem statement :
    ∀ (pi r : Fin 3 → ℝ), (∀ i : Fin 3, 0 < pi i) →
      (∑ i : Fin 3, pi i) = 1 → (∀ i : Fin 3, 0 < r i) → (∃ i : Fin 3, 1 < r i) →
      ∀ (M : Fin 3 → Fin 3 → ℝ), AdmissibleDB pi r M →
      ∀ tau : Fin 3 → ℝ, IsFinalSize pi M tau →
      (∀ (M' : Fin 3 → Fin 3 → ℝ) (tau' : Fin 3 → ℝ),
        AdmissibleDB pi r M' → IsFinalSize pi M' tau' →
        (∑ j : Fin 3, pi j * tau' j) ≤ ∑ j : Fin 3, pi j * tau j) →
      (∀ i j : Fin 3, 0 < M i j) →
      (∀ i : Fin 3, 0 < tau i) ∧
        (∃ c : ℝ, 0 < c ∧ ∀ i : Fin 3, 1 / (1 - tau i) - r i = c) ∧
        IsTauStar pi r (∑ j : Fin 3, pi j * tau j) := by
  sorry

end Bio.multitype_final_size_detailed_balance_k3
