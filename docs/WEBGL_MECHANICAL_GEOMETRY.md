# MITHalbach WebGL Assembly — Geometry and Evidence Register

**Status:** visualization-grade parametric assembly; not release CAD and not structurally or electromagnetically validated.

## Coordinate system

- Global drivetrain axis: **X**.
- Rotor plane: **YZ**.
- Vertical: **Z**.
- All rotating components share the X axis.
- Scene coordinates are normalized visualization units. The CMG radial scale is anchored to the reference outer radius of 100 mm.

## CMG reference topology

| Parameter | Value | Evidence |
|---|---:|---|
| Inner rotor poles | 4 (2 pole pairs) | A — supplied reference topology |
| Outer rotor poles | 10 (5 pole pairs) | A — supplied reference topology |
| Modulator segments | 7 | A — supplied reference topology |
| Inner and outer working air gaps | 1 mm each | A — supplied reference scenario |
| Inner and outer PM radial thickness | 4 mm each | A — supplied reference scenario |
| Reference outer radius | 100 mm | A — supplied reference scenario |
| Modulator radial thickness | 8 mm | C — preliminary visualization assumption |
| Inner back-iron radial thickness | 6 mm | C — preliminary visualization assumption |
| Outer back-iron radial thickness | 7 mm | C — preliminary visualization assumption |
| Active axial length | 0.62 scene units (73.8 mm under radial normalization) | C — illustrative only; **not** the source's 1 m normalization |

The radial normalization is 0.0084 scene units per millimetre, mapping the 100 mm reference radius to 0.84 scene units. The preliminary radial stack is:

- Inner back iron: 69–75 mm.
- Inner PM sectors: 75–79 mm.
- Inner working air gap: 79–80 mm.
- Seven modulator pole sectors: 80–88 mm.
- Outer working air gap: 88–89 mm.
- Outer PM sectors: 89–93 mm.
- Outer back iron: 93–100 mm.

The PM sectors are curved annular-sector solids, not rectangular blocks. PMs seat against their respective back irons. Only the two specified working air gaps are modelled as 1 mm gaps. These preliminary radii and the modulator/back-iron thicknesses are Class C, not measurements from the cited paper.

## Kinematics

For a stationary modulator:

\[
\frac{\omega_i}{\omega_o}=-\frac{p_o}{p_i}=-\frac{5}{2}=-2.5
\]

The illustrative animation uses inner speed +0.46 and outer speed -0.184, preserving the ratio exactly. This is a kinematic visualization, not a torque or load simulation.

## Magnetization status

The scene records four inner and ten outer pole-position objects. Their absolute magnetization vectors, polarity assignment, and absolute angular phase are intentionally marked **unresolved**. Alternating visual colours must not be interpreted as a validated magnetization pattern. A field solver must not consume these magnets as fully specified until those vectors and phase conventions are established.

## Turbine rotor geometry

The rotor uses three twisted, tapered airfoil-like blade meshes at 120° spacing, cylindrical hub, distinct spinner, hub flanges, and a 12-fastener flange representation. Blade planform and twist values remain Class C visualization assumptions. They are not a certified aerodynamic blade design.

## Explicit limitations

- The 3D scene does not prove interference-free manufacture, fatigue life, bearing life, shaft critical speed, deflection, thermal limits, or magnetic saturation.
- The current bearing and generator detail is a visualization-level representation.
- No physical validation or FEA result is claimed.
- Next engineering inputs required: source-verified magnetization vectors and phase, actual target power/speed/torque, material B-H curves, shaft loads, bearing selection, blade design point, and manufacturing clearances.
