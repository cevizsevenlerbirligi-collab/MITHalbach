# MITHALBACH Master Roadmap

Status date: 2026-12-20
Branch: `s12-platform-redesign-20261220`
Repository head when this record was created: `16a0f07ab6a29af4a5151052c95ab8fd0c4104a5`

## Stage 0 - Reference design and system geometry
Define the system boundary, coordinate systems, CMG topology, turbine, PMSG, power electronics, operating points and parameter registry.

## Stage 1 - Magnetic field model
Preserve and complete finite-prism, superposition, demagnetization, calibration, transfer, uncertainty and spatial-field capabilities.

## Stage 2 - Variable-angle Halbach optimization
Complete per-magnet angles, constraints, robust optimization, baseline comparison and independent verification.

## Stage 3 - Mechanical and torque model
Complete CMG geometry, kinematics, Maxwell-stress torque, torque-angle behavior, ripple, dynamics, power balance and mechanical losses.

## Stage 4 - Losses and thermal analysis
Create a loss registry and thermal network with temperature-dependent properties and explicit coupling.

## Stage 5 - Wind turbine model
Implement wind profiles, aerodynamic coefficients, blade geometry, BEM and benchmark validation.

## Stage 6 - Generator and electrical model
Implement PMSG dq behavior, rectifier, DC link, DC/DC converter and electrical loss accounting.

## Stage 7 - Power electronics and MPPT
Implement electrical loading, optimal-torque control, transient response, protection and operating limits.

## Stage 8 - System integration and optimization
Couple wind, turbine, CMG, generator, electronics, thermal state and control in reproducible time-domain scenarios.

## Stage 9 - Final verification and reporting
Produce independent verification, benchmark comparisons, uncertainty, reproducibility, limitation and evidence reports.

Current stage: Stage 1 foundation, with a bounded public web interface and calculation API implemented locally. The field workspace calls the finite-prism engine; the Halbach workspace performs one bounded local coordinate-search pass. This web surface does not complete the underlying scientific roadmap and is not deployed. Formula modules exist for wind, linear PMSG dq, MPPT reference and single-node thermal behavior; none is a complete validated subsystem. LOSS-001 has an implemented ownership registry and de-duplicating ledger. No experimental or integrated-system evidence is available. See `MITHALBACH_SCIENTIFIC_VERIFICATION.md`, `MITHALBACH_WEB_ARCHITECTURE.md` and `MITHALBACH_DEPLOYMENT_READINESS.md`.
