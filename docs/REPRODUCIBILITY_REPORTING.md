# Reproducibility and Reporting

Use the `mithalbach report` command to combine JSON result artifacts into a Markdown research report and a machine-readable run manifest.

```powershell
mithalbach report --results results/A-validation.json results/B-transfer.json --out results/report.md --manifest-out results/run-manifest.json --revision YOUR_GIT_COMMIT --note "Validation run with predeclared distance bins"
```

The manifest records:
- UTC generation time;
- package, Python and NumPy versions;
- optional Git revision;
- SHA-256 hashes of the supplied result files;
- embedded source-data/configuration hashes found in the result payloads;
- evidence statuses, model names and data splits;
- user-supplied run notes.

The Markdown report includes selected metrics, warnings and interpretation limits. It is a reproducibility wrapper, not a second calculation engine.

A hash proves file identity relative to the recorded digest. It does not prove that the file contains accurate measurements, that metadata are truthful, or that the physical model is valid. Record the exact command, configuration, data split, solver, quadrature order, objective weights and random seed alongside each important run.
