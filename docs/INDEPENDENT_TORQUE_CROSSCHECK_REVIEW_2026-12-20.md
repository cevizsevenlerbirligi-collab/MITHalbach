# Day 4 independent torque cross-check — execution review

**Software branch:** `s09-independent-torque-crosscheck`  
**Exact commit executed:** `bf3c40edafc8a2d7b0ca9918c7e73471313fa6bd`  
**Environment:** Windows 11; CPython 3.12.10; NumPy 2.5.5  
**Execution:** user-provided PowerShell transcript, 2026-12-20  
**Runner SHA-256:** `ec0122361eb8d64ef32dbb95a8b86c28963934b30f69f60587c5202cb3b5cb33`  
**Solver SHA-256:** `d6242b77b05246a8ad9162a155e5fa8532c8245210c85ad995cc9f85dd53f274`

## Decision

**CONDITIONAL PASS for fine-grid post-processing consistency; coarse-grid agreement fails the practical consistency screen.**

The script executed successfully and generated all nine comparisons. All three PCG solves converged. The maximum production-versus-independent relative difference was:

| Mesh | Maximum relative difference |
|---|---:|
| 64×128 | 14.156531% |
| 128×256 | 0.2798088% |
| 256×512 | 0.00380882% |

The maximum discrepancy decreases by factors of approximately 50.6 and 73.5 on successive joint refinements. Across the finest mesh, the production and independent contour-mean torques are:

- Production mean: 0.022277286979557238 Nm
- Independent mean: 0.02227728655103133 Nm
- Absolute mean difference: 4.2853e-10 Nm
- Relative mean difference: 1.9236e-8

The finest-mesh independent contour spread is approximately 0.004734%, compared with 0.002306% for the production path. The near-identical means are encouraging, but do not erase the nonzero contour spread or the larger pointwise discrepancy at the innermost contour.

## Interpretation

1. **Coarse mesh:** 14.16% maximum disagreement is material. The 64×128 result must not be used for quantitative torque reporting.
2. **Intermediate mesh:** disagreement falls to 0.280%; still much larger than the finest result.
3. **Fine mesh:** maximum disagreement is 0.00381%, and the contour-mean torque agrees to about 2e-8 relative. This is strong evidence that the two post-processing paths approach a common result for this synthetic case.
4. The PCG residuals (approximately 9e-10) establish convergence of the algebraic iterations to their configured tolerance, not accuracy of the physical field.
5. Both post-processing paths use the same discrete (A_z) solution. This is not an independent PDE solver, FEM comparison, literature validation, or experiment.

## Gate disposition

- Windows execution: PASS for the exact commit and script.
- All nine values finite and positive: PASS by inspection of the generated JSON.
- PCG convergence: PASS for all three meshes.
- Discrepancy decreases under refinement: PASS.
- Fine-grid post-processing consistency: CONDITIONAL PASS.
- Coarse-grid quantitative reliability: FAIL.
- Independent PDE validation: OPEN.
- Physical magnetic-gear validation: OPEN.
- Experimental validation: unavailable / not claimed.

Do not infer a torque rating or efficiency gain from the synthetic 0.022277 Nm result. Its geometry is two idealized 90-degree sectors, not the literature coaxial-gear topology.

## Important model-scope correction

The cross-check geometry contains one inner annular sector and one outer annular sector. It is a synthetic numerical test fixture. It is not the 4-pole / 10-pole / 7-tooth coaxial magnetic-gear reference described in `docs/CMG_REFERENCE_BASELINE_PHASE0.md`. Therefore this cross-check qualifies the numerical post-processing path only; it does not qualify the actual CMG geometry.

## Next action

Freeze and audit the literature-anchored CMG reference geometry separately. Then run radial-only and angular-only convergence on that geometry, followed by outer-boundary sensitivity and stress-contour invariance. Rotor-phase/kinematic sweeps must not be interpreted as gear operation until the synchronous trajectory and both rotor torques are checked.
