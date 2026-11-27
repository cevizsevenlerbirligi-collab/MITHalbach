# MITHalbach
## Permanent-magnet field calibration, transferability and Halbach application

**Release increment:** MAE v0.2 development  
**Evidence status:** research design + software prototype. No physical validation is claimed.

MITHalbach asks whether a low-parameter physical field model calibrated on real magnet A predicts held-out A measurements and transfers to magnet B without refitting, within the actual measurement-system uncertainty. Multi-magnet and variable-angle Halbach work are downstream applications.

## Scientific sequence
1. Characterize measurement system, specimens and coordinate frames.
2. Fit A calibration observations only.
3. Validate A on untouched positions.
4. Transfer frozen parameters to B without refitting.
5. Validate two-magnet vector superposition.
6. Only then apply the validated model to Halbach geometry and optimization.

## Models
- Point dipole: analytical far-field baseline.
- Rectangular prism, closed form: exterior vector field from the published geometry-tensor formulation; supports arbitrary uniform magnetization and prism orientation.
- Rectangular prism, numerical reference: six-face magnetic surface-charge integration with Gauss-Legendre quadrature. Used for cross-method checks and convergence diagnostics.
- Both prism methods assume uniform magnetization. Nonuniform material state, chamfers, sensor averaging and temperature dependence are not included automatically. The closed-form implementation rejects interior and detected singular edge/surface points.

## Provenance
Metadata validation and SHA-256 manifests register raw-file identity. A checksum does not establish measurement accuracy or authenticity.

## Install and test
```bash
python -m venv .venv
# Windows PowerShell:
.venv\\Scripts\\Activate.ps1
# macOS / Linux:
source .venv/bin/activate
python -m pip install -e .
python -m unittest discover -s tests -v
```

Unit tests use synthetic inputs and establish software behavior only. Cross-method agreement is a numerical implementation check, not experimental validation. No synthetic output is experimental evidence. B parameters are never refitted. Halbach optimization remains blocked until earlier validation gates pass.

See docs/DEVELOPMENT_STRATEGY.md, docs/RESEARCH_PROTOCOL.md, docs/METRICS.md, docs/ROADMAP.md and docs/RESEARCH_REFERENCES.md.
