"""Reproducible Markdown reports and SHA-256 run manifests."""
from __future__ import annotations

import hashlib
import json
import platform
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import numpy as np


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _collect_hashes(value, prefix=""):
    found = []
    if isinstance(value, dict):
        for key, item in value.items():
            name = f"{prefix}.{key}" if prefix else key
            if key.endswith("_sha256") and isinstance(item, str):
                found.append({"field": name, "sha256": item})
            else:
                found.extend(_collect_hashes(item, name))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found.extend(_collect_hashes(item, f"{prefix}[{index}]"))
    return found


def _collect_warnings(value, prefix=""):
    found = []
    if isinstance(value, dict):
        for key, item in value.items():
            name = f"{prefix}.{key}" if prefix else key
            if "warning" in key.lower() and isinstance(item, str):
                found.append({"field": name, "text": item})
            else:
                found.extend(_collect_warnings(item, name))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found.extend(_collect_warnings(item, f"{prefix}[{index}]"))
    return found


def generate_report(result_paths, report_path, manifest_path,
                    code_revision=None, notes=None) -> dict:
    """Combine JSON result artifacts into a Markdown report and run manifest."""
    paths = [Path(item) for item in result_paths]
    if not paths:
        raise ValueError("At least one result JSON file is required")
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(path)

    loaded = []
    artifacts = []
    source_hashes = []
    warnings = []
    for path in paths:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError(f"Result file must contain a JSON object: {path}")
        loaded.append((path, payload))
        artifacts.append({
            "path": str(path),
            "sha256": _sha256(path),
            "evidence_status": payload.get("evidence_status", "UNSPECIFIED"),
            "model": payload.get("model"),
            "split": payload.get("split"),
        })
        source_hashes.extend(_collect_hashes(payload, path.name))
        warnings.extend(_collect_warnings(payload, path.name))

    generated = datetime.now(timezone.utc).isoformat()
    try:
        package_version = version("mithalbach-analysis-engine")
    except PackageNotFoundError:
        package_version = "unknown"

    manifest = {
        "schema_version": 1,
        "generated_at_utc": generated,
        "software": {
            "package": "mithalbach-analysis-engine",
            "package_version": package_version,
            "python_version": platform.python_version(),
            "numpy_version": np.__version__,
            "code_revision": code_revision,
        },
        "artifacts": artifacts,
        "embedded_source_hashes": source_hashes,
        "notes": notes or [],
        "limitations": [
            "A SHA-256 hash establishes file identity, not measurement accuracy or authenticity.",
            "The report summarizes supplied result files and does not independently validate their calculations.",
        ],
    }

    lines = [
        "# MITHalbach Research Run Report",
        "",
        f"Generated (UTC): {generated}",
        "",
        "## Software and provenance",
        "",
        f"- Package version: {package_version}",
        f"- Python: {platform.python_version()}",
        f"- NumPy: {np.__version__}",
        f"- Code revision: {code_revision or 'not supplied'}",
        "",
        "### Result artifacts",
        "",
    ]
    for artifact in artifacts:
        lines.extend([
            f"- {artifact['path']}",
            f"  - SHA-256: {artifact['sha256']}",
            f"  - Evidence status: {artifact['evidence_status']}",
            f"  - Model: {artifact['model'] or 'not specified'}",
            f"  - Split: {artifact['split'] or 'not specified'}",
        ])
    lines.extend(["", "## Results", ""])
    for path, payload in loaded:
        lines.extend([
            f"### {path.stem}",
            "",
            f"- Evidence status: {payload.get('evidence_status', 'UNSPECIFIED')}",
            f"- Model: {payload.get('model', 'not specified')}",
            f"- Split: {payload.get('split', 'not specified')}",
        ])
        for key in ("metrics", "summary_metrics", "prediction_uncertainty",
                    "target_gradient_metrics", "robustness_analysis",
                    "paired_difference", "information_criteria", "best_metrics",
                    "best_angles_rad", "optimized_angles_by_ring", "start_summaries"):
            if key in payload:
                lines.extend([
                    "", f"**{key.replace('_', ' ').title()}**", "",
                    "~~~json",
                    json.dumps(payload[key], indent=2, ensure_ascii=False, allow_nan=False),
                    "~~~",
                ])
        lines.append("")
    lines.extend(["## Warnings and interpretation limits", ""])
    if warnings:
        for item in warnings:
            lines.append(f"- {item['field']}: {item['text']}")
    else:
        lines.append("- No warning fields were found in the supplied result payloads.")
    lines.extend(["", "## Notes", ""])
    if notes:
        lines.extend([f"- {item}" for item in notes])
    else:
        lines.append("- No additional run notes supplied.")
    lines.extend([
        "",
        "## Evidence boundary",
        "",
        "This report is a reproducibility wrapper around the supplied JSON artifacts. "
        "It does not turn synthetic results into experimental evidence or independently "
        "establish the physical validity of a model.",
        "",
    ])

    report_target = Path(report_path)
    manifest_target = Path(manifest_path)
    report_target.parent.mkdir(parents=True, exist_ok=True)
    manifest_target.parent.mkdir(parents=True, exist_ok=True)
    report_target.write_text("\n".join(lines), encoding="utf-8")
    manifest_target.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return {
        "evidence_status": "REPRODUCIBILITY_REPORT_WRITTEN",
        "report_path": str(report_target),
        "manifest_path": str(manifest_target),
        "artifact_count": len(artifacts),
        "embedded_source_hash_count": len(source_hashes),
        "warning_count": len(warnings),
    }
