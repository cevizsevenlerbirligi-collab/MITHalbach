# Finite-prism self-demagnetization and recoil solver

<aside>
The original point-collocation formulation documented in the historical sections below has been superseded as the constitutive solver by the Newell analytical volume-averaged operator. The current implementation and its limits are described in **Production solver upgraded to Newell volume-averaged interactions** near the end of this document. Point-centre formulas remain useful only for the separate point-field diagnostic.
</aside>

`mithalbach.prism_demagnetization.solve_prism_recoil_cells` now solves the reversible linear-recoil approximation using Newell's analytical receiver-volume-averaged interaction tensor.

## Discrete field equation

The magnet volume is partitioned into (N) rectangular sub-prisms. Each cell (j) has scalar magnetization (M_j) along a shared easy axis (hat e). The existing finite-prism surface-charge kernel evaluates the field from every source cell at all target cell centres:

[
mathbf B_i=\sum_{j=1}^{N}\mathbf B_{j\to i}.
]

At a target cell centre, the source-cell kernel includes the target cell's own (\mu_0\mathbf M_i) contribution. Therefore:

[
mathbf H_{int,i}=\frac{\mathbf B_i}{\mu_0}-M_i\hat e+\mathbf H_{ext}.
]

Projecting onto the easy axis and applying the C06 reversible recoil law:

[
M_i^{(k+1)}=\frac{B_r(T)}{\mu_0}
+(\mu_{rec}-1)\hat e\cdot\mathbf H_{int,i}^{(k)}.
]

The implementation uses under-relaxation, but convergence is assessed from the **constitutive fixed-point residual**, not from the size of the relaxed numerical step. Define

\[
r_i=M_i-\left[\frac{B_r(T)}{\mu_0}
 +(\mu_{rec}-1)\hat{\mathbf e}\cdot\mathbf H_{int,i}\right].
\]

The reported stopping metric is

\[
\epsilon_r=
\frac{\max_i|r_i|}
{\max\left(1,\max_i|M_i^{target}|\right)}.
\]

The solver stops only when \(\epsilon_r\leq\texttt{tolerance}\). This distinction matters: reducing the relaxation factor can make an update arbitrarily small without making the constitutive equation true. The output retains the relative update history for diagnostics and separately reports the constitutive-residual history and final residual. Failure to satisfy the residual criterion raises an error; no partial result is returned.

## Verification strategy

- One-cell cubic prism: at its exact centre, symmetry gives the cubic centre demagnetizing factor (N=1/3). The one-cell solver result is checked against the corresponding closed-form recoil solution.
- A (2\times2\times2) cube checks symmetry across equivalent cells.
- Rigid rotation covariance checks the local/global coordinate transformation.
- A reverse applied field must reduce the solved magnetization.
- Cell-count limits and nonconvergence are explicit.

## Limitations and acceptance conditions

This is a cell-centred collocation discretization, not a continuous boundary-element solution. It needs systematic mesh refinement and surface-quadrature convergence checks before quantitative use. The single-easy-axis linear recoil law omits transverse susceptibility, anisotropy energy, hysteresis, irreversible knee, local temperature gradients, and thermal feedback. The model does not yet include mutual demagnetization between separate magnets, rotor motion, steel, gear PDE coupling or Maxwell-stress torque.

The solver's HcJ ratio is a screening indicator only. It cannot certify irreversible demagnetization safety.


## Exact centre reference for a non-cubic cell

For a single uniformly magnetized rectangular prism with side lengths
\(a,b,c\), the centre demagnetizing factors are

\[
N_x=\frac{2}{\pi}\tan^{-1}\!\left(
\frac{bc}{a\sqrt{a^2+b^2+c^2}}\right),
\quad
N_y=\frac{2}{\pi}\tan^{-1}\!\left(
\frac{ac}{b\sqrt{a^2+b^2+c^2}}\right),
\quad
N_z=\frac{2}{\pi}\tan^{-1}\!\left(
\frac{ab}{c\sqrt{a^2+b^2+c^2}}\right).
\]

The factors sum to one. For magnetization along local z, the exact centre
self-field is \(H_{d,z}=-N_z M_z\). Regression tests now compare thin and
elongated one-cell prisms with the corresponding linear-recoil solution.


## Linear-system interpretation and fixed-point conditioning

For a fixed geometry, prescribed common easy axis, and the linear recoil law,
the discrete field operator is linear in the cell magnetizations. Define
\(A_{ij}\) as the easy-axis component of the demagnetizing field at target
cell \(i\) produced by unit scalar magnetization in source cell \(j\),
with the source cell's own \(+\mathbf M\) induction contribution removed
at its own centre. Then

\[
H_{\parallel,i}=H_{ext,\parallel}+\sum_j A_{ij}M_j,
\]

and the constitutive equations can be written

\[
\left[I-(\mu_{rec}-1)A\right]\mathbf M
=\frac{B_r(T)}{\mu_0}\mathbf 1
 +(\mu_{rec}-1)H_{ext,\parallel}\mathbf 1.
\]

This makes clear that the model is a finite-dimensional linear fixed-point
problem once the geometry and quadrature-defined interaction matrix are fixed.
The iterative solver is an implementation choice, not a nonlinear material
law. The implementation now constructs this matrix once, uses matrix-vector
products during under-relaxed iteration, and independently solves the same
discrete linear system with a direct dense solve. It reports the maximum
magnetization difference, direct-system residual, 2-norm condition number,
and spectral radius of the unrelaxed fixed-point operator
\((\mu_{rec}-1)A\).

This direct solve is an algebraic cross-check of iteration, relaxation and
residual bookkeeping. Both paths use the same quadrature-defined interaction
matrix, so it does **not** independently validate the surface-charge kernel,
the MagTense implementation, or the continuous magnet. A spectral radius
below one is sufficient for convergence of the unrelaxed fixed-point
iteration; under-relaxation changes the iteration matrix to
\((1-\lambda)I+\lambda(\mu_{rec}-1)A\), where \(\lambda\) is the relaxation
factor. The spectral radius is reported as a diagnostic, not as a universal
acceptance criterion for the under-relaxed iteration.


## Reciprocity and analytic self-interaction diagnostics

The solver reports the maximum matrix reciprocity defect
\(\max_{ij}|A_{ij}-A_{ji}|\), the eigenvalue range of the symmetric part,
and the diagonal self-interaction error against the exact rectangular-prism
centre tensor projected onto the configured local easy axis,
\(-[N_x e_x^2+N_y e_y^2+N_z e_z^2]\). It also reports the spectral radius of the actual
under-relaxed iteration matrix
\((1-\lambda)I+\lambda(\mu_{rec}-1)A\).

All cells in the current uniform subdivision have equal volume and share one
easy axis. Magnetostatic reciprocity therefore requires a symmetric
cell-interaction matrix in the continuum; the measured defect is a numerical
quadrature diagnostic. For unequal cell volumes, the correct reciprocity
condition is volume-weighted, \(V_i A_{ij}=V_j A_{ji}\), not plain symmetry.
The symmetric-part eigenvalues are diagnostic only: point-collocation does
not automatically preserve a variationally consistent energy discretization.


## Direct field reconstruction versus interaction-matrix assembly

After convergence, the solver now evaluates the total prism field again by
direct source-cell superposition and independently reconstructs the easy-axis
field from the preassembled interaction matrix:

[
H_{parallel}^{direct}
=hat ecdotleft(sum_jmathbf H_{j	o i}+mathbf H_{ext}ight),
qquad
H_{parallel}^{matrix}=Amathbf M+H_{ext,parallel}mathbf 1.
]

The solver reports the maximum absolute and relative difference between
these two paths and rejects the result if the relative discrepancy exceeds
the requested tolerance. It also rejects a final constitutive residual above
the same tolerance.

This check detects bookkeeping errors between matrix assembly and final
field reconstruction. It is not an independent kernel validation: both
paths use the same MITHalbach finite-prism quadrature kernel.

## Volume-averaged vector interaction tensor prototype

A stronger finite-volume reference is implemented in src/mithalbach/volume_averaged_demagnetization.py. It builds the full vector block tensor N[i,j,a,b], where the receiving-cell volume average obeys

    H_demag_average[i,a] = -sum_j,b N[i,j,a,b] * M[j,b].

Each source prism is evaluated for three independent global unit magnetization vectors. The field is integrated over each receiving cell with tensor-product Gauss-Legendre quadrature. Source-prism surface integration and receiver-volume integration have separate orders. The self-source +M induction term returned by prism.field is removed only for quadrature points inside that source cell.

The returned diagnostics include:
- full 3x3 self and mutual interaction blocks;
- block reciprocity defect N_ij - transpose(N_ji);
- self-block symmetry defect;
- trace range of the self blocks (magnetometric trace should be 1);
- minimum eigenvalue of the globally symmetrized 3N x 3N operator.

This is a numerical receiver-volume-averaged operator using the current surface-charge quadrature kernel. It is not the exact Newell closed-form mutual tensor and must not be described as such. Its purpose is to provide a better finite-volume formulation and a route to vector magnetization, while MagTense tile_type=8 remains the independent analytical reference.

New regression tests cover a cubic self cell, a non-cubic self cell, two-cell reciprocity, global rotation covariance, and invalid inputs. They are registered in the dedicated MagTense validation workflow.

Acceptance remains open until quadrature refinement demonstrates stability of the full tensor, the MagTense tile_type=8 comparison executes, and the mesh-refinement sequence verifies convergence.
## Production solver upgraded to Newell volume-averaged interactions

The primary recoil interaction operator is now Newell's analytical volume-averaged rectangular-prism tensor, implemented in src/mithalbach/newell_demagnetization.py. The previous point-collocation solver is no longer the constitutive path.

For receiving cell i and source cell j:

    H_demag_average[i] = -sum_j N_ij @ M_j

where each N_ij is a full 3x3 block. The cells are equal-size parallel cuboids with a common orientation, so the standard 27-point Newell second-difference formula applies. A geometry-dependent far-field expansion is used beyond the cancellation switch distance to avoid cancellation in the exact second differences.

The recoil iteration now uses the receiving-cell averaged field. B_internal is reported as the cell-volume-averaged induction mu0*(H_average + M_i). The old surface-charge point field remains a separate diagnostic and is never substituted into the constitutive update.

The discrete demagnetizing energy is now derived from the reciprocal Newell operator:

    E_demag = (mu0/2) * Vcell * sum_ij M_i dot (N_ij @ M_j)

An independent scalar-projection form, -mu0*Vcell/2 * m.T @ K @ m, is evaluated as an internal consistency check. Raw reciprocity defect, eigenvalue bounds and energy-formulation difference remain separately reported.

Limits: uniform cell sizes and common cell orientation are required by this Newell mesh builder; cells are piecewise uniformly magnetized; the constitutive law remains a scalar reversible recoil law constrained to one easy axis. Hysteresis, irreversible demagnetization, transverse magnetization rotation, thermal feedback and soft-steel coupling are outside this solver.

New tests: tests/test_newell_demagnetization.py covers cube and non-cube self tensors, mutual trace-free blocks, parity/symmetry, far-field dipole limit, global rotation covariance, positive-semidefinite energy operator, and 70-digit mpmath references. tests/test_prism_demagnetization.py now validates the Newell-backed recoil solution and energy consistency.

Do not describe this as a continuous-domain FEM/BEM solution. It is an analytical-kernel, piecewise-uniform Galerkin/method-of-moments discretization.
The Newell regression suite also assembles the maximum supported 4x4x4 (64-cell) mesh and checks block reciprocity, self-block trace, self-block symmetry and the sign of the full vector energy operator. This protects the actual laptop-safe production cap rather than validating only tiny meshes.
### Explicit applicability limits of the current Newell recoil solver

- All subcells must be equal-size, parallel rectangular cuboids with one common local-to-global rotation.
- The magnetization in every cell is constrained to one common easy-axis direction; transverse rotation is not solved.
- The constitutive law is reversible linear recoil only. No hysteresis knee, irreversible demagnetization, thermal feedback or soft-steel nonlinearity is included.
- The applied external field is spatially uniform across the prism. Separate neighbouring magnets are not explicitly included in this single-prism recoil solve; they can only be represented by a prescribed uniform applied field.
- The solver's output induction is cell-volume-averaged, not a point value at the cell centre.

These restrictions are deliberate. The Newell near-field operator is analytical for the ideal cuboid cell geometry; a high-precision-checked far-field expansion is used beyond the cancellation threshold. The constitutive and system-level physics remain reduced.
### Retired numerical volume-quadrature prototype

src/mithalbach/volume_averaged_demagnetization.py is retained only as an experimental diagnostic. It averages the surface-charge point-field kernel over receiving-cell quadrature points. Near the source-cell surfaces this nested quadrature converges slowly and produces a measurable self-tensor trace deficit at practical orders. It is not used by solve_prism_recoil_cells and must not be used as a constitutive operator or as an acceptance reference. The corresponding tests now assert its known limitations rather than falsely asserting trace-one accuracy.

Newell's analytical volume-averaged tensor is the production interaction method; MagTense get_demag_tensor(obs_size=...) is the independent analytical cross-check.
A regression test now runs the same Newell recoil problem with point-field diagnostic quadrature orders 8 and 24. The cell magnetization and volume-averaged internal induction must remain unchanged. This verifies that the legacy surface quadrature is strictly diagnostic and cannot silently influence the constitutive solution.