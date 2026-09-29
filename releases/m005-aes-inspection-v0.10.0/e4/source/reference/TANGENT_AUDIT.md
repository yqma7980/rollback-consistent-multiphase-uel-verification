# Separate audit of the parent's analytic tangent

Requested after the independent reference module was written. This audit reads
`../src/j2core.for` but does not modify, import, compile or execute that source.
`j2_reference.py` does not depend on either the core or this audit. The core
qualifier must still exercise the compiled Fortran and native host separately.

Inspected core SHA-256:
`c6ce93664a27f411188e263bdde7b0f3bb3e2821e26414e84681e1c80eefa970`

## Engineering shear derivation

At fixed committed state, let `n=s_trial/q_trial`, `d=Delta_alpha`,
`beta=3G*d/q_trial`, and `P_eng` map engineering total strain to the six physical
components of its deviatoric tensor. Then:

```text
P_eng(normal block) = I_3 - ones(3,3)/3
P_eng(shear diagonal) = 1/2
CE = K Ivec Ivec^T + 2G P_eng, Ivec = [1,1,1,0,0,0]
dq_trial = 3G n^T d(eps_engineering)
CALG = CE - 2G beta P_eng - c n n^T
c = 3G [3G/(3G+H) - beta]
```

The normal and shear columns of `dq_trial` have the SAME prefactor `3G`:
for normal strain `ds=2G dev(d eps)`, while for engineering shear
`ds12=G d gamma12` and the double occurrence of `s12` in `s:s` restores the
same prefactor. Thus `n n^T` uses the six physical `n` components with NO
additional factor of two in its shear columns or rows.

Consequences for the inspected source:

- `CE(4,4)=CE(5,5)=CE(6,6)=G` is correct for engineering strain columns.
- The plastic normal update is `1.5*d*n_normal`; the plastic ENGINEERING shear
  update is `3*d*n_shear`. The source has this factor-of-two distinction.
- `PD=0.5` on a shear diagonal is correct.
- A plastic shear diagonal is `G*(1-beta)-c*n_i^2`.
- An off-diagonal involving shear is `-c*n_i*n_j`.
- The source `COEF=3G*(3G/(3G+H)-BETA)` agrees with the derivation.
- Symmetry in this stress/engineering-strain work-conjugate representation is
  expected. No asymmetric shear weight should be inserted into the outer product.

No mathematical shear-coefficient defect was found in the inspected expression.
This is not a claim about unseen adapters, state ownership or a compiled build.

## Numerical screen

Run `python -B audit_core_tangent.py` with an external 120-second timeout.
The audit transcribes ONLY the inspected tangent expression, guarded by the
whole-core source hash, and compares all six columns with central differences
of the independent tensor/bisection stress reference. The committed state is
copied afresh for EVERY plus/minus probe; no candidate state is committed.

The fixed case set contains mixed elasticity, hydrostatic elasticity, axial
plasticity, elastic unloading, axial reverse plasticity, multiaxial plasticity,
nonproportional plasticity from a nonzero committed state, and all three pure
shear planes in both signs. Each case uses `h={1e-6,1e-7,1e-8}`. The protocol
screen is relative Frobenius error `<=1e-5` at two adjacent h. As an extra shear
check, every individual column must also satisfy relative error `<=1e-5` at
the same two adjacent h. Branch changes disqualify the relevant smooth probe.
The axial yield boundary is explicitly reported separately and excluded from
the smooth-derivative screen.

Each run writes a unique `tangent_audit_<UTC>_<id>.json` here, including the
full analytic/finite-difference matrices, all column errors, branch checks,
fixed thresholds, frozen source hashes, failures and environment. The audit
must fail rather than silently approve a core source whose hash has changed.
This verifies the inspected mathematical expression against a separate code
path; it cannot establish compiled Fortran ABI, compiler semantics, adapter
ordering or host execution correctness. No research-result claim follows.
