"""Dependency-free SVG maps for coordinate-resolved magnetic-field gradients."""
from __future__ import annotations

import hashlib
import json
from html import escape
from pathlib import Path

import numpy as np


def _gradient_color(value, low, high):
    fraction = 0.5 if high <= low else (value - low) / (high - low)
    fraction = min(1.0, max(0.0, float(fraction)))
    start = np.array([35.0, 100.0, 170.0])
    end = np.array([190.0, 35.0, 45.0])
    rgb = np.rint(start + fraction * (end - start)).astype(int)
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def write_gradient_map(records, output_path, plane="xy", component="frobenius_norm",
                       width=1000, height=720):
    if plane not in {"xy", "xz", "yz"}:
        raise ValueError("plane must be xy, xz or yz")
    if component not in {"frobenius_norm", "dBz_dz"}:
        raise ValueError("component must be frobenius_norm or dBz_dz")
    if not isinstance(width, int) or not isinstance(height, int) or width < 500 or height < 400:
        raise ValueError("width must be >=500 and height >=400")
    if not isinstance(records, list) or not records:
        raise ValueError("records must be a non-empty list")

    axes = {"xy": (0, 1), "xz": (0, 2), "yz": (1, 2)}[plane]
    points, values = [], []
    for index, record in enumerate(records):
        point = np.asarray(record.get("point_m"), dtype=float)
        value = float(record.get(
            "frobenius_norm_T_per_m" if component == "frobenius_norm" else "dBz_dz_T_per_m"
        ))
        if point.shape != (3,) or not np.all(np.isfinite(point)) or not np.isfinite(value):
            raise ValueError("Each gradient record requires a finite 3D point and finite gradient")
        points.append(point)
        values.append(value)
    points = np.asarray(points)
    values = np.asarray(values)
    coordinates = points[:, axes]
    x_values, y_values = coordinates[:, 0], coordinates[:, 1]
    x_min, x_max = float(np.min(x_values)), float(np.max(x_values))
    y_min, y_max = float(np.min(y_values)), float(np.max(y_values))
    x_span = x_max - x_min or max(abs(x_min), 1e-3)
    y_span = y_max - y_min or max(abs(y_min), 1e-3)
    x_min, x_max = x_min - 0.05*x_span, x_max + 0.05*x_span
    y_min, y_max = y_min - 0.05*y_span, y_max + 0.05*y_span
    left, right, top, bottom = 90.0, width - 170.0, 65.0, height - 85.0
    plot_width, plot_height = right-left, bottom-top

    def project(x, y):
        return (
            left + (x-x_min)/(x_max-x_min)*plot_width,
            bottom - (y-y_min)/(y_max-y_min)*plot_height,
        )

    low, high = float(np.min(values)), float(np.max(values))
    circles = []
    for index, (x, y) in enumerate(coordinates):
        px, py = project(float(x), float(y))
        color = _gradient_color(float(values[index]), low, high)
        tooltip = escape(f"point={points[index].tolist()} | {component}={values[index]:.8g}")
        circles.append(
            f'<circle cx="{px:.3f}" cy="{py:.3f}" r="7" fill="{color}" '
            f'stroke="#222" stroke-width="0.8"><title>{tooltip}</title></circle>'
        )
    colorbar_x, colorbar_y = width-115.0, top+10.0
    colorbar_height = plot_height-20.0
    colorbar = []
    for index in range(50):
        fraction = index/49
        value = high-fraction*(high-low)
        y = colorbar_y+fraction*colorbar_height
        colorbar.append(
            f'<rect x="{colorbar_x:.1f}" y="{y:.1f}" width="18" '
            f'height="{colorbar_height/50+1:.2f}" fill="{_gradient_color(value, low, high)}"/>'
        )
    unit = "T/m"
    title = f"Target field-gradient map ({plane.upper()}, {component})"
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fff"/>',
        f'<text x="{width/2:.1f}" y="32" text-anchor="middle" font-family="sans-serif" font-size="22">{escape(title)}</text>',
        f'<rect x="{left}" y="{top}" width="{plot_width}" height="{plot_height}" fill="none" stroke="#333"/>',
        *circles, *colorbar,
        f'<text x="{(left+right)/2:.1f}" y="{height-28}" text-anchor="middle" font-family="sans-serif" font-size="16">{plane[0]} coordinate (m)</text>',
        f'<text x="24" y="{(top+bottom)/2:.1f}" transform="rotate(-90 24 {(top+bottom)/2:.1f})" text-anchor="middle" font-family="sans-serif" font-size="16">{plane[1]} coordinate (m)</text>',
        f'<text x="{colorbar_x+25:.1f}" y="{colorbar_y+8:.1f}" font-family="sans-serif" font-size="12">{high:.4g} {unit}</text>',
        f'<text x="{colorbar_x+25:.1f}" y="{colorbar_y+colorbar_height:.1f}" font-family="sans-serif" font-size="12">{low:.4g} {unit}</text>',
        f'<text x="{width-165}" y="{height-25}" font-family="sans-serif" font-size="12">N={len(records)}</text>',
        '</svg>',
    ]
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(svg), encoding="utf-8")
    return {
        "evidence_status": "FIELD_GRADIENT_MAP_RENDERED",
        "path": str(target),
        "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
        "plane": plane,
        "component": component,
        "n_points": len(records),
        "value_min": low,
        "value_max": high,
        "warning": "This is a 2D projection of discrete target-region quadrature points, not an interpolated continuous field map.",
    }


def write_gradient_map_from_result(result_path, output_path, plane="xy",
                                   component="frobenius_norm", width=1000, height=720):
    payload = json.loads(Path(result_path).read_text(encoding="utf-8"))
    records = payload.get("target_gradient_samples")
    if records is None:
        raise ValueError("Input result has no target_gradient_samples; evaluate with --gradient-step-m")
    return write_gradient_map(
        records, output_path, plane=plane, component=component,
        width=width, height=height,
    )
