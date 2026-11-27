# MITHalbach
## Permanent-magnet field calibration, transferability and Halbach application

**Release increment:** MAE v0.2  
**Evidence status:** research design + software prototype. No physical validation is claimed.

MITHalbach asks whether a low-parameter physical field model calibrated on real magnet A predicts held-out A measurements and transfers to magnet B without refitting, within actual measurement-system uncertainty. Multi-magnet and variable-angle Halbach work are downstream applications.

## Scientific sequence
1. Characterize measurement system, specimens and coordinate frames.
2. Fit A calibration observations only.
3. Validate A on untouched positions.
4. Transfer frozen parameters to B without refitting.
5. Validate two-magnet vector superposition.
6. Only then apply the model to Halbach geometry and optimization.

## Models
- Point dipole: analytical far-field baseline.
- Uniform rectangular prism: finite-size model using magnetic surface-charge integration over six faces with Gauss-Legendre quadrature. Numerical, not closed-form. Check convergence for actual geometry and observation grid.
- The prism model assumes uniform magnetization; nonuniform material state, chamfers, sensor averaging and temperature dependence are not included automatically.

## Provenance
Metadata validation and SHA-256 manifests register raw-file identity. A checksum does not establish measurement accuracy or authenticity.

## Install and test
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
python -m pip install -e .
python -m unittest discover -s tests -v
```

Unit tests use synthetic inputs and establish software behavior only. No synthetic output is experimental evidence. B parameters are never refitted. Halbach optimization remains blocked until earlier validation gates pass.

See docs/DEVELOPMENT_STRATEGY.md, docs/RESEARCH_PROTOCOL.md, docs/METRICS.md and docs/ROADMAP.md.
