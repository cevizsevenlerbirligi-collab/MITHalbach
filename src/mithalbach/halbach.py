"""Variable-angle Halbach ring geometry and cylindrical-region metrics."""
from __future__ import annotations

import numpy as np

from .halbach_metrics import calculate_region_metrics
from .multimagnet import validate_system, field as multi_magnet_field


def generate_ring(ring_id, count, radius_m, z_center_m, dimensions_m,
                  magnetization_magnitude_Am, magnetization_angles_rad=None,
                  pattern="custom", phase_rad=0.0):
    """Generate a ring of radially oriented rectangular magnets.

    Each magnet's local x-axis is radial, local y-axis tangential, and local
    z-axis axial. magnetization_angles_rad is measured from radial toward
    tangential in that local plane. For an ideal dipole-order Halbach pattern,
    the relative angle is phi_i + phase_rad.
    """
    ring_id = str(ring_id).strip()
    if not ring_id:
        raise ValueError("ring_id must be non-empty")
    if not isinstance(count, int) or count < 3:
        raise ValueError("count must be an integer >= 3")
    radius = float(radius_m)
    z_center = float(z_center_m)
    magnitude = float(magnetization_magnitude_Am)
    phase = float(phase_rad)
    dimensions = np.asarray(dimensions_m, dtype=float)
    if not np.isfinite(radius) or radius <= 0:
        raise ValueError("radius_m must be positive and finite")
    if not np.isfinite(z_center) or not np.isfinite(phase):
        raise ValueError("z_center_m and phase_rad must be finite")
    if not np.isfinite(magnitude) or magnitude <= 0:
        raise ValueError("magnetization_magnitude_Am must be positive and finite")
    if dimensions.shape != (3,) or not np.all(np.isfinite(dimensions)) or np.any(dimensions <= 0):
        raise ValueError("dimensions_m must contain three positive finite lengths")

    phi = 2.0 * np.pi * np.arange(count) / count + phase
    if pattern == "ideal_dipole_halbach":
        angles = np.mod(phi, 2.0 * np.pi)
    elif pattern == "custom":
        if magnetization_angles_rad is None:
            raise ValueError("custom pattern requires magnetization_angles_rad")
        angles = np.asarray(magnetization_angles_rad, dtype=float)
        if angles.shape != (count,) or not np.all(np.isfinite(angles)):
            raise ValueError("magnetization_angles_rad must be finite with shape (count,)")
    else:
        raise ValueError("pattern must be custom or ideal_dipole_halbach")

    magnets = []
    for index, (azimuth, magnetization_angle) in enumerate(zip(phi, angles)):
        radial = np.array([np.cos(azimuth), np.sin(azimuth), 0.0])
        tangential = np.array([-np.sin(azimuth), np.cos(azimuth), 0.0])
        axial = np.array([0.0, 0.0, 1.0])
        rotation = np.column_stack((radial, tangential, axial))
        magnetization = magnitude * (
            np.cos(magnetization_angle) * radial
            + np.sin(magnetization_angle) * tangential
        )
        magnets.append({
            "magnet_id": f"{ring_id}_{index:02d}",
            "center_m": [radius * np.cos(azimuth), radius * np.sin(azimuth), z_center],
            "dimensions_m": dimensions.tolist(),
            "magnetization_global_Am": magnetization.tolist(),
            "rotation_global_from_local": rotation.tolist(),
            "ring_id": ring_id,
            "azimuth_rad": float(azimuth),
            "magnetization_angle_from_radial_rad": float(magnetization_angle),
        })
    return magnets



def generate_system(rings):
    """Generate and validate a system from a list of ring specifications."""
    if not isinstance(rings, (list, tuple)) or len(rings) == 0:
        raise ValueError("rings must be a non-empty list or tuple")
    magnets = []
    for specification in rings:
        if not isinstance(specification, dict):
            raise ValueError("Each ring specification must be a dictionary")
        magnets.extend(generate_ring(**specification))
    return validate_system(magnets)

def cylindrical_grid(r_min_m, r_max_m, z_min_m, z_max_m,
                      n_r=8, n_phi=32, n_z=8):
    """Build cylindrical Gauss-Legendre/uniform-azimuth quadrature points.

    Returns global-frame points, volume weights and the exact region volume.
    """
    r_min, r_max = float(r_min_m), float(r_max_m)
    z_min, z_max = float(z_min_m), float(z_max_m)
    if not all(np.isfinite(v) for v in (r_min, r_max, z_min, z_max)):
        raise ValueError("Cylindrical region bounds must be finite")
    if r_min < 0 or r_max <= r_min or z_max <= z_min:
        raise ValueError("Require 0 <= r_min < r_max and z_min < z_max")
    if not isinstance(n_r, int) or n_r < 2:
        raise ValueError("n_r must be an integer >= 2")
    if not isinstance(n_phi, int) or n_phi < 4:
        raise ValueError("n_phi must be an integer >= 4")
    if not isinstance(n_z, int) or n_z < 2:
        raise ValueError("n_z must be an integer >= 2")

    nodes_r, weights_r = np.polynomial.legendre.leggauss(n_r)
    nodes_z, weights_z = np.polynomial.legendre.leggauss(n_z)
    radii = 0.5 * (r_max - r_min) * nodes_r + 0.5 * (r_max + r_min)
    radial_weights = 0.5 * (r_max - r_min) * weights_r * radii
    heights = 0.5 * (z_max - z_min) * nodes_z + 0.5 * (z_max + z_min)
    axial_weights = 0.5 * (z_max - z_min) * weights_z
    azimuths = 2.0 * np.pi * np.arange(n_phi) / n_phi
    azimuth_weight = 2.0 * np.pi / n_phi

    rr, pp, zz = np.meshgrid(radii, azimuths, heights, indexing="ij")
    points = np.column_stack((
        (rr * np.cos(pp)).ravel(),
        (rr * np.sin(pp)).ravel(),
        zz.ravel(),
    ))
    weights = (
        radial_weights[:, None, None]
        * np.full((1, n_phi, 1), azimuth_weight)
        * axial_weights[None, None, :]
    ).ravel()
    volume = np.pi * (r_max ** 2 - r_min ** 2) * (z_max - z_min)
    return points, weights, float(volume)



def calculate_field_gradient(points_global_m, magnets, solver="analytic",
                             order=16, step_m=1e-4):
    """Estimate G_ij = dB_i/dx_j by central finite differences."""
    points = np.asarray(points_global_m, dtype=float)
    step = float(step_m)
    if points.ndim != 2 or points.shape[1] != 3 or len(points) == 0 or not np.all(np.isfinite(points)):
        raise ValueError("points_global_m must be a non-empty finite (N, 3) array")
    if not np.isfinite(step) or step <= 0:
        raise ValueError("step_m must be positive and finite")
    gradient = np.empty((len(points), 3, 3), dtype=float)
    for axis in range(3):
        plus = points.copy()
        minus = points.copy()
        plus[:, axis] += step
        minus[:, axis] -= step
        combined = np.vstack((plus, minus))
        values = multi_magnet_field(combined, magnets, solver=solver, order=order)
        gradient[:, :, axis] = (values[:len(points)] - values[len(points):]) / (2.0 * step)
    return gradient

def evaluate_regions(magnets, target_region, leakage_region,
                     solver="analytic", order=16,
                     target_resolution=(8, 32, 8),
                     leakage_resolution=(8, 32, 8), gradient_step_m=None):
    """Evaluate target/leakage fields and volume-weighted Halbach metrics.

    Each region is a mapping with r_min_m, r_max_m, z_min_m, z_max_m.
    """
    validate_system(magnets)
    target_points, target_weights, target_volume = cylindrical_grid(
        **target_region, **{
            "n_r": target_resolution[0],
            "n_phi": target_resolution[1],
            "n_z": target_resolution[2],
        }
    )
    leakage_points, leakage_weights, leakage_volume = cylindrical_grid(
        **leakage_region, **{
            "n_r": leakage_resolution[0],
            "n_phi": leakage_resolution[1],
            "n_z": leakage_resolution[2],
        }
    )
    target_field = multi_magnet_field(target_points, magnets, solver=solver, order=order)
    leakage_field = multi_magnet_field(leakage_points, magnets, solver=solver, order=order)
    metrics = calculate_region_metrics(
        target_field, leakage_field, target_volume, leakage_volume,
        target_weights=target_weights, leakage_weights=leakage_weights,
    )
    gradient_metrics = None
    if gradient_step_m is not None:
        gradient = calculate_field_gradient(
            target_points, magnets, solver=solver, order=order, step_m=gradient_step_m
        )
        gradient_norm = np.linalg.norm(gradient, axis=(1, 2))
        gradient_metrics = {
            "finite_difference_step_m": float(gradient_step_m),
            "mean_frobenius_norm_T_per_m": float(np.mean(gradient_norm)),
            "p95_frobenius_norm_T_per_m": float(np.percentile(gradient_norm, 95)),
            "max_frobenius_norm_T_per_m": float(np.max(gradient_norm)),
            "mean_abs_dBz_dz_T_per_m": float(np.mean(np.abs(gradient[:, 2, 2]))),
            "max_abs_dBz_dz_T_per_m": float(np.max(np.abs(gradient[:, 2, 2]))),
            "n_points": int(len(target_points)),
        }
        gradient_samples = [
            {
                "point_m": point.tolist(),
                "frobenius_norm_T_per_m": float(norm),
                "dBz_dz_T_per_m": float(gradient_tensor[2, 2]),
            }
            for point, norm, gradient_tensor in zip(target_points, gradient_norm, gradient)
        ]
    else:
        gradient_samples = None
    return {
        "evidence_status": "SIMULATED_HALBACH_METRICS",
        "solver": solver,
        "magnet_ids": [item["magnet_id"] for item in magnets],
        "target_region": {
            **target_region, "volume_m3": target_volume,
            "n_points": int(len(target_points)),
        },
        "leakage_region": {
            **leakage_region, "volume_m3": leakage_volume,
            "n_points": int(len(leakage_points)),
        },
        "metrics": metrics,
        "target_gradient_metrics": gradient_metrics,
        "target_gradient_samples": gradient_samples,
        "warning": (
            "Simulation only. Results assume prescribed uniform magnetization and "
            "do not include mutual demagnetization, material nonlinearity or measured uncertainty."
        ),
    }
