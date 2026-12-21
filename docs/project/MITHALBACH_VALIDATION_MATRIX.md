# MITHALBACH Validation Matrix

| Evidence level | Meaning | Current use |
|---|---|---|
| S0 | Not investigated | BEM, converter/control dynamics, coupled losses and experimental validation |
| S1 | Investigated/specified | CMG kinematics, reference protocol and evidence boundaries |
| S2 | Mathematically formulated | Halbach metrics, prism models, CMG 2D solver |
| S3 | Implemented | Finite-prism, Halbach, CMG screening and recoil modules |
| S4 | Software tested | 494 full-suite tests and 2 targeted public-page asset tests passed; see `MITHALBACH_TEST_REPORT.md` |
| S5 | Independently numerically verified | Independent volume-integral, Newell high-precision checks and selected solver evidence |
| S6 | Benchmark validated | Limited idealized cuboid FEM; no complete CMG benchmark |
| S7 | Experimentally validated | No requirement has passed |
| S8 | Integrated/system validated | No requirement has passed |

Software tests establish S4 for software behavior only, not S5-S8 physical validity. The 2026-12-20 formula/API tests cover bounded software identities, not an actual wind turbine, generator, thermal assembly or deployed system. Public API parity is local to the same canonical engine; it does not establish hosted behavior. Historical 448/449/466/485 totals are retained only as prior checkpoints.
