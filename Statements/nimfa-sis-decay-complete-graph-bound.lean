import Mathlib

/-!
# NIMFA complete-graph decay bound, formal statement

In the N-intertwined mean-field approximation of SIS epidemics on a graph with
adjacency matrix `A` (curing rate normalised to `1`, effective infection rate `τ`),
the states `v i t` (probability that node `i` is infected at time `t`) solve

`v i ' (t) = -v i t + τ * (1 - v i t) * ∑ j, A i j * v j t`,

and `y t = (∑ i, v i t) / n` is the mean infected fraction. The threshold is
`τ_c = 1 / λ₁(A)`, where `λ₁(A)` is the largest eigenvalue of `A`; the condition
`τ ≤ τ_c` is used here in its Rayleigh-quotient form
`τ * (x ⬝ᵥ A *ᵥ x) ≤ x ⬝ᵥ x` for all vectors `x`, which for symmetric `A` is
equivalent to `τ * λ₁(A) ≤ 1`.

Persoons-Sensi-Prasse-Van Mieghem, Conjecture 1, asserts that at its own threshold,
from the all-infected state `u`, every graph decays at least as fast as the complete
graph `K_N`, for which `y t = 1 / (1 + t)`. The statement below is that conjecture
(with the monotonicity-in-`τ` half of the conjecture included, i.e. for every
sub-threshold `τ`), quantified over all solution trajectories of the system with
initial state `u`. An adjacency matrix is taken as a symmetric `0`-`1` matrix with
zero diagonal.

The trajectory is required to solve the system on `[0, ∞)` only (derivative within
`Set.Ici 0`). An earlier version required `HasDerivAt` at every real `t`. Backwards from
`v 0 = 1` the solution leaves `[0, 1]` and, on a graph with an edge, blows up in finite
negative time (on `K_N`, `w' = -w * (1 + τ * (N - 1) * (w - 1))`), so for every such graph
no trajectory existed and that statement held vacuously.

Statement by @gabriellignelli (pull request #76), with the derivative packaging of
@ChaloupeMusic's pull request #19; changed only in that packaging.
-/

namespace Bio
namespace nimfa_sis_decay_complete_graph_bound

theorem statement :
    ∀ (n : ℕ) (hn : 0 < n) (A : Matrix (Fin n) (Fin n) ℝ), A.IsSymm →
      (∀ i, A i i = 0) → (∀ i j, A i j = 0 ∨ A i j = 1) →
      ∀ τ : ℝ, 0 ≤ τ → (∀ x : Fin n → ℝ, τ * (∑ i, x i * ∑ j, A i j * x j) ≤ ∑ i, x i * x i) →
      ∀ v : ℝ → Fin n → ℝ,
        (∀ t i, 0 ≤ t → HasDerivWithinAt (fun s => v s i)
          (-(v t i) + τ * (1 - v t i) * ∑ j, A i j * v t j) (Set.Ici 0) t) →
        (∀ i, v 0 i = 1) →
        ∀ t : ℝ, 0 ≤ t → (∑ i, v t i) / n ≤ 1 / (1 + t) := by
  sorry

end nimfa_sis_decay_complete_graph_bound
end Bio
