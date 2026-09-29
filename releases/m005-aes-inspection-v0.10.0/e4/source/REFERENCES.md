# Primary technical sources read for E4

- Abaqus 2025 UMAT official documentation: https://docs.software.vt.edu/abaqusv2025/English/SIMACAESUBRefMap/simasub-c-umat.htm . State variables at increment entry, candidate output, material tangent, PNEWDT, and single-element qualification. Local executable version is checked separately.
- Jeremy Bleyer, Numerical tours of continuum mechanics using FEniCS, von Mises plasticity: https://comet-fenics.readthedocs.io/en/latest/demo/2D_plasticity/vonMises_plasticity.py.html . Radial-return and consistent-tangent background; not evidence of E4 results. No code copied.
- PETSc SNESTestJacobian: https://petsc.org/main/manualpages/SNES/SNESTestJacobian/ . Conventional computed-versus-finite-difference Jacobian comparison; no inference that PETSc ignores state.

All accessed 2026-09-29. E4 is not a claim to invent these numerical ingredients.
