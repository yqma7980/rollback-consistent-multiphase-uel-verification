# Force-controlled native extension, frozen before native runs

Date: 2026-09-29. This is an authorized new constructed numerical experiment,
not a recovered historical defect, not a new constitutive algorithm.

## Question and separation

Does a deliberately reused rejected plastic candidate change accepted native
displacements/state when axial displacements are unknown, even if a local
derivative check of that used state passes? Does tangent substitution have a
separate detectable signature? The experiment does not test superiority over a
fully informed conventional workflow.

## Fixed design

Reuse the qualified E4 J2 kernel and UMAT byte-for-byte. E=210000 MPa,
nu=0.3, initial yield=250 MPa, hardening=2000 MPa. Unit cube in mm, one C3D8,
small displacement. All nodes have U2=U3=0; left nodes have U1=0; four right
U1 degrees of freedom are genuinely unknown. Equal right-node forces impose
total axial forces 100, 900, 50 N in three unit-duration ramp steps.
This is laterally constrained axial loading, not uniaxial stress.

A: correct ownership, consistent tangent. B: rejected-candidate reuse, consistent
tangent at USED. C: correct ownership, elastic tangent substitution. D: both.
P0 uses two half increments in step 2; P1 requests a full increment, with the
existing UMAT rejection predicate requesting half time on a nonzero trial.
Step 1 requests one increment; step 3 uses half increments. Default Abaqus
equilibrium controls; no convergence tuning by arm. Maximum 100 increments,
minimum increment 1e-6. Automatic cutbacks are recorded, not discarded.

One built-in J2 P0 qualification, eight A/B/C/D x P0/P1 jobs, fresh-process
A/P1 and B/P1 repeats: 11 planned attempts. Maximum 12 native attempts including
failures; at most one documented input/technical repair. Single CPU, each at
most 600 seconds, owned process tree only. No unbounded extensions.

## Independent reference and admission

Reuse the separate tensor/bisection constitutive reference. At each accepted
native step time solve sigma11(e11, committed reference state)=target traction
by a separate bracketed scalar root, with all other total strains zero. Commit
the reference candidate only after that root converges. Independent built-in
material provides a second implementation reference. No reference reads unsafe
native state. Qualification requires built-in and A/P0 completion and normalized
stress <=2e-5, axial-strain absolute error <=2e-7, alpha error <=2e-7 at every
accepted frame. Stress normalization max(250 MPa, norm(reference stress6)).

Every admitted frame must have all eight unique integration points and eight
nodes, finite S/E/U/RF, and PE/PEEQ or seven SDV fields. Complete native runs
must end every step at time 1. Native failures are retained and described as
such; never interpreted as a negative detection result. ODB precision retained.
Local derivative criterion unchanged: relative Frobenius error <=1e-5 at two
adjacent h in [1e-6,1e-7,1e-8]; abs(f_trial)>1 MPa smooth subset, others separate.
Near-yield calls do not establish derivative failure. A candidate returned by
UMAT is not automatically an accepted state.

## Outcomes and causal boundaries

Report accepted nodal displacement/strain, stress, alpha, left reaction versus
applied force, accepted increment counts, equilibrium iteration counts, cutbacks,
and trace ownership/derivative records. Solver iterations are not pure runtime
or Newton-order evidence. Report differences against reference and A within
matching load conditions, including zero/null findings. Complete-force residual
balance is checked separately from history correctness. No statistical inference.

For causal evidence distinguish matched recorded host inputs, rejected candidate
provenance, replay at restored committed state, and accepted ODB consequences.
State reuse is an intentionally constructed fault, not evidence that original
poromechanics CAP_REF or Abaqus itself is faulty. E4 all-prescribed results remain
separate. Historical 36/39, 13/13, 23/26 and negative Newton/common-radius results
remain untouched. No pooling denominators, no new superiority claims.

## Delivery

Preserve all attempts, protocol, input hashes, logs and inspection records locally.
Integrate only validated results into a new manuscript copy. No upload or release,
no submission, no M003 edits, no inferred author approval.
