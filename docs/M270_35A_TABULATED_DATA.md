# M270-35A tabulated material data in the analysis engine

The `mithalbach.steel_data` module reads the research-roadmap dataset for Dems et al. (2020). It preserves the two published laser-cut toroidal sample geometries as distinct records.

- `load_m270_35a_dataset(mapping)` loads the explicit JSON mapping.
- `h_at_b(sample_id, B_T)` returns piecewise-linear H(B).
- `b_at_h(sample_id, H_A_per_m)` returns the inverse piecewise-linear B(H).
- `loss_at(sample_id, frequency_Hz, B_T)` interpolates loss versus B at one exact published frequency.

No extrapolation, frequency interpolation, sample substitution, missing-value filling or invented uncertainty is permitted. The interpolation is a data-access convenience, not a full nonlinear material solver. It is not yet coupled to the polar magnetic-gear PDE, Maxwell-stress torque or thermal solver.

The data are published measurements on two toroidal samples, not measurements of MITHalbach hardware.
