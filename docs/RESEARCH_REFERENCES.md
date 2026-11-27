# Research references

1. Hemingway, D. J. (2026). "Geometric properties of the magnetic field outside a magnetized rectangular prism." *RAS Techniques and Instruments*, 5, rzag015. DOI: https://doi.org/10.1093/rasti/rzag015.
   - Provides the exterior 3D vector field in matrix form, B = (mu0 / 4pi) Q M, for arbitrary uniform magnetization and prism orientation.
   - The implementation in `src/mithalbach/prism_analytic.py` follows its vertex-sum geometry-tensor formulation.
   - The article discusses singularities in logarithmic terms near edge-aligned evaluation geometries; the implementation rejects detected singular cases.

2. James, B., Pollok, S., Frellsen, J., & Bjørk, R. (2026). "The magnetic scalar potential for a rectangular prism." *IEEE Transactions on Magnetics*, 62(1), 7000206. DOI: https://doi.org/10.1109/TMAG.2025.3632626.
   - Additional analytical treatment of the uniformly magnetized rectangular prism and its scalar potential.

## Use in this project
Published equations are a mathematical reference, not a substitute for implementation verification. MITHalbach retains a second numerical surface-quadrature implementation for cross-method checks. Neither method establishes the real magnet's magnetization uniformity or validates the measurement system.
