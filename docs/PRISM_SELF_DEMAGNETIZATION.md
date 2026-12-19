# Cell-centred finite-prism self-demagnetization prototype

`mithalbach.prism_demagnetization.solve_prism_recoil_cells` solves a reversible linear-recoil approximation in a finite rectangular prism.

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

The implementation uses under-relaxation and stops only when the maximum relative update falls below the declared tolerance. Failure to converge raises an error; no partial result is returned.

## Verification strategy

- One-cell cubic prism: at its exact centre, symmetry gives the cubic centre demagnetizing factor (N=1/3). The one-cell solver result is checked against the corresponding closed-form recoil solution.
- A (2\times2\times2) cube checks symmetry across equivalent cells.
- Rigid rotation covariance checks the local/global coordinate transformation.
- A reverse applied field must reduce the solved magnetization.
- Cell-count limits and nonconvergence are explicit.

## Limitations and acceptance conditions

This is a cell-centred collocation discretization, not a continuous boundary-element solution. It needs systematic mesh refinement and surface-quadrature convergence checks before quantitative use. The single-easy-axis linear recoil law omits transverse susceptibility, anisotropy energy, hysteresis, irreversible knee, local temperature gradients, and thermal feedback. The model does not yet include mutual demagnetization between separate magnets, rotor motion, steel, gear PDE coupling or Maxwell-stress torque.

The solver's HcJ ratio is a screening indicator only. It cannot certify irreversible demagnetization safety.
