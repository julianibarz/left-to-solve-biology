import Mathlib

/-!
# Statement: uniqueness of the self-similar profile for Smoluchowski coagulation

Smoluchowski's coagulation equation for the density `f` of particles of size `x` is

`∂_t f t x = (1/2) * ∫ y in (0, x), K y (x - y) * f t y * f t (x - y) - f t x * ∫ y in (0, ∞), K x y * f t y`.

For a kernel that is homogeneous of degree `lam`, a self-similar solution of mass `M` has the form
`f t x = t ^ (-(2 / (1 - lam))) * φ (x / t ^ (1 / (1 - lam)))` (the exponents are forced by the
degree `lam` of `K` and by the conservation of the mass `∫ x, x * f t x`), and `φ` solves the
profile equation

`2 * φ x + x * φ' x = -(1 - lam) * Q φ x`,   `∫ x in (0, ∞), x * φ x = M`,

where `Q φ x` is the right-hand side of the coagulation equation above.  It is stated here in its
standard weak (integrated) form (as in Fournier-Laurençot 2005, Escobedo-Mischler-Rodriguez Ricard
2005): multiplying by `x` and integrating over `(0, x)`, the gain and loss terms leave only the mass
flux across `x`, so for almost every `x > 0`

`x ^ 2 * φ x = (1 - lam) * ∫∫ { (y, z) | 0 < y < x, x - y < z }, y * K y z * φ y * φ z`.

(Review note, Dec 2026: an earlier version used Mathlib's `deriv φ`, which is `0` wherever `φ` is not
differentiable, with no differentiability required, so it also covered functions that are not
profiles. The weak form needs no derivative.)  The claim is that a
nonnegative profile of mass `M` is unique (up to equality almost everywhere) for
`K x y = x ^ α * y ^ β + x ^ β * y ^ α`, `-1 < β ≤ α < 1`, `α + β < 1`, which is open outside the
perturbative regimes and the solvable kernels.  The concrete first target of the problem, the
kernel `K x y = x ^ (1/2) * y ^ (-1/2) + x ^ (-1/2) * y ^ (1/2)` of homogeneity `0`, is the case
`α = 1/2`, `β = -1/2`.

`x ^ α` is the real power `Real.rpow`, which agrees with the usual power on positive arguments;
every integral in `coag` runs over positive arguments only, so no value at a nonpositive argument
enters.  Statement by @theopavlove (pull request #42); the weak form is from the second reading.  This file only states the claim: the body of `statement` is `sorry`, and a proof is the
`proofs/smoluchowski-self-similar-uniqueness.lean` file of this repository.
-/

namespace Bio.smoluchowski_self_similar_uniqueness

open MeasureTheory Set

/-- The homogeneous kernel `K x y = x ^ α * y ^ β + x ^ β * y ^ α`. -/
noncomputable def kernel (α β : ℝ) (x y : ℝ) : ℝ := x ^ α * y ^ β + x ^ β * y ^ α

/-- The pairs `(y, z)` whose coagulation moves mass across the size `x`: `0 < y < x < y + z`. -/
def crossing (x : ℝ) : Set (ℝ × ℝ) := {p | 0 < p.1 ∧ p.1 < x ∧ x - p.1 < p.2}

/-- The mass flux across `x`: `∫∫_{crossing x} y * K y z * φ y * φ z`. -/
noncomputable def flux (K : ℝ → ℝ → ℝ) (φ : ℝ → ℝ) (x : ℝ) : ℝ :=
  ∫ p in crossing x, p.1 * K p.1 p.2 * φ p.1 * φ p.2

/-- `IsProfile K lam M φ` says that `φ` is a nonnegative profile of mass `M` solving the weak form of
the self-similar profile equation of the Smoluchowski equation with kernel `K` and homogeneity degree
`lam` (see the header); the integrability condition makes the flux integral the intended one. -/
def IsProfile (K : ℝ → ℝ → ℝ) (lam M : ℝ) (φ : ℝ → ℝ) : Prop :=
  (∀ᵐ x ∂(volume.restrict (Ioi 0)), 0 ≤ φ x) ∧
  IntegrableOn (fun x => x * φ x) (Ioi 0) ∧
  (∫ x in Ioi 0, x * φ x) = M ∧
  (∀ᵐ x ∂(volume.restrict (Ioi 0)),
      IntegrableOn (fun p : ℝ × ℝ => p.1 * K p.1 p.2 * φ p.1 * φ p.2) (crossing x) ∧
      x ^ 2 * φ x = (1 - lam) * flux K φ x)

/-- **Uniqueness of the self-similar profile.** For `-1 < β ≤ α < 1` with `α + β < 1` and any mass
`M > 0`, two nonnegative profiles of mass `M` that solve the (weak) self-similar profile equation for the
kernel `K x y = x ^ α * y ^ β + x ^ β * y ^ α` agree almost everywhere on `(0, ∞)`. -/
theorem statement :
    ∀ (α β M : ℝ), -1 < β → β ≤ α → α < 1 → α + β < 1 → 0 < M →
      ∀ φ ψ : ℝ → ℝ,
        IsProfile (kernel α β) (α + β) M φ → IsProfile (kernel α β) (α + β) M ψ →
          φ =ᵐ[volume.restrict (Ioi 0)] ψ := by
  sorry

end Bio.smoluchowski_self_similar_uniqueness
