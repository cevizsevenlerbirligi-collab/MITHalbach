"""Vector superposition for finite rectangular-prism magnet systems."""
from __future__ import annotations

import numpy as np

from .prism import field as surface_quadrature_field
from .prism_analytic import field as analytic_field
from .prism_volume import field as volume_integral_field

MAX_INTERACTION_MAGNETS = 64


def _rotation(value):
    if value is None:
        return np.eye(3)
    rotation = np.asarray(value, dtype=float)
    if rotation.shape != (3, 3) or not np.all(np.isfinite(rotation)):
        raise ValueError("rotation_global_from_local must be a finite 3x3 matrix")
    if (not np.allclose(rotation.T @ rotation, np.eye(3), atol=1e-8)
            or not np.isclose(np.linalg.det(rotation), 1.0, atol=1e-8)):
        raise ValueError("rotation_global_from_local must be proper orthonormal")
    return rotation


def _normalize_magnet(item):
    if not isinstance(item, dict):
        raise ValueError("Each magnet specification must be a dictionary")
    magnet_id = str(item.get("magnet_id", "")).strip()
    if not magnet_id:
        raise ValueError("Every magnet requires a non-empty magnet_id")
    center = np.asarray(item.get("center_m"), dtype=float)
    dimensions = np.asarray(item.get("dimensions_m"), dtype=float)
    magnetization = np.asarray(item.get("magnetization_global_Am"), dtype=float)
    if center.shape != (3,) or not np.all(np.isfinite(center)):
        raise ValueError(f"Invalid center_m for magnet {magnet_id}")
    if dimensions.shape != (3,) or not np.all(np.isfinite(dimensions)) or np.any(dimensions <= 0):
        raise ValueError(f"Invalid dimensions_m for magnet {magnet_id}")
    if magnetization.shape != (3,) or not np.all(np.isfinite(magnetization)):
        raise ValueError(f"Invalid magnetization_global_Am for magnet {magnet_id}")
    normalized = {
        "magnet_id": magnet_id,
        "center_m": center,
        "dimensions_m": dimensions,
        "magnetization_global_Am": magnetization,
        "rotation_global_from_local": _rotation(item.get("rotation_global_from_local")),
    }
    # Preserve ring-level provenance and magnet-specific angle metadata for
    # inspections and downstream optimization. These fields are not used by
    # the geometric overlap field and are therefore optional.
    optional_fields = (
        "ring_id",
        "azimuth_rad",
        "magnetization_angle_from_radial_rad",
        "rotor_phase_rad",
        "magnetization_pattern_phase_rad",
    )
    for field_name in optional_fields:
        if field_name in item:
            normalized[field_name] = item[field_name]
    return normalized


def _obb_overlap(a, b):
    """Separating-axis test for two oriented rectangular boxes; touching is allowed."""
    ra = a["rotation_global_from_local"]
    rb = b["rotation_global_from_local"]
    half_a = a["dimensions_m"] / 2.0
    half_b = b["dimensions_m"] / 2.0
    relative_rotation = ra.T @ rb
    absolute_rotation = np.abs(relative_rotation) + 1e-14
    translation = ra.T @ (b["center_m"] - a["center_m"])
    scale = max(float(np.max(a["dimensions_m"])), float(np.max(b["dimensions_m"])))
    tolerance = 1e-12 * scale

    for i in range(3):
        radius_b = float(np.sum(half_b * absolute_rotation[i, :]))
        if abs(translation[i]) >= half_a[i] + radius_b - tolerance:
            return False
    for j in range(3):
        projected_translation = abs(float(np.dot(translation, relative_rotation[:, j])))
        radius_a = float(np.sum(half_a * absolute_rotation[:, j]))
        if projected_translation >= half_b[j] + radius_a - tolerance:
            return False
    for i in range(3):
        for j in range(3):
            # A_i x B_j vanishes for parallel axes; that degenerate axis
            # cannot separate the boxes and must be skipped.
            if abs(relative_rotation[i, j]) >= 1.0 - 1e-12:
                continue
            radius_a = (
                half_a[(i + 1) % 3] * absolute_rotation[(i + 2) % 3, j]
                + half_a[(i + 2) % 3] * absolute_rotation[(i + 1) % 3, j]
            )
            radius_b = (
                half_b[(j + 1) % 3] * absolute_rotation[i, (j + 2) % 3]
                + half_b[(j + 2) % 3] * absolute_rotation[i, (j + 1) % 3]
            )
            projected_translation = abs(
                translation[(i + 2) % 3] * relative_rotation[(i + 1) % 3, j]
                - translation[(i + 1) % 3] * relative_rotation[(i + 2) % 3, j]
            )
            if projected_translation >= radius_a + radius_b - tolerance:
                return False
    return True


def validate_system(magnets, check_overlap=True) -> list[dict]:
    """Validate and normalize a finite-prism magnet system.

    Oriented-box overlap is rejected; face/edge touching is allowed within a
    scale-aware geometric tolerance.
    """
    if not isinstance(magnets, (list, tuple)) or len(magnets) == 0:
        raise ValueError("magnets must be a non-empty list or tuple")
    normalized = [_normalize_magnet(item) for item in magnets]
    ids = [item["magnet_id"] for item in normalized]
    if len(set(ids)) != len(ids):
        raise ValueError("magnet_id values must be unique")
    if check_overlap:
        for i in range(len(normalized)):
            for j in range(i + 1, len(normalized)):
                if _obb_overlap(normalized[i], normalized[j]):
                    raise ValueError(
                        f"Magnet volumes overlap: {normalized[i]['magnet_id']} and "
                        f"{normalized[j]['magnet_id']}"
                    )
    return normalized


def field_contributions(points_global_m, magnets, solver="analytic", order=16):
    """Return each magnet's field and their vector sum at identical global points."""
    points = np.asarray(points_global_m, dtype=float)
    if points.ndim != 2 or points.shape[1] != 3 or len(points) == 0 or not np.all(np.isfinite(points)):
        raise ValueError("points_global_m must be a non-empty finite (N, 3) array")
    normalized = validate_system(magnets)
    solvers = {
        "analytic": analytic_field,
        "surface_quadrature": surface_quadrature_field,
        "volume_integral": volume_integral_field,
    }
    if solver not in solvers:
        raise ValueError("solver must be analytic, surface_quadrature or volume_integral")
    contributions = {}
    total = np.zeros((len(points), 3), dtype=float)
    for magnet in normalized:
        contribution = solvers[solver](
            points, magnet["center_m"], magnet["dimensions_m"],
            magnet["magnetization_global_Am"],
            magnet["rotation_global_from_local"], order,
        ) if solver != "analytic" else solvers[solver](
            points, magnet["center_m"], magnet["dimensions_m"],
            magnet["magnetization_global_Am"],
            magnet["rotation_global_from_local"],
        )
        contributions[magnet["magnet_id"]] = contribution
        total += contribution
    return {
        "total_B_T": total,
        "contributions_B_T": contributions,
        "solver": solver,
        "magnet_ids": [item["magnet_id"] for item in normalized],
        "superposition": "vector_sum_of_single_magnet_fields",
        "physical_assumption": "Each prism has uniform magnetization; material interaction/demagnetization is not modeled.",
    }


def field_angle_gradients(points_global_m, magnets, solver="analytic", order=16):
    """Return exact dB/dtheta_i for each magnet's local in-plane angle.

    The prescribed-uniform-magnetization prism field is linear in M. For a
    magnet with local transverse components (Mx, My), dM/dtheta=(-My, Mx, 0).
    This derivative is evaluated by the same field solver, avoiding finite
    differences in angle. Any local axial magnetization component is held fixed.
    """
    points = np.asarray(points_global_m, dtype=float)
    if points.ndim != 2 or points.shape[1] != 3 or len(points) == 0 or not np.all(np.isfinite(points)):
        raise ValueError("points_global_m must be a non-empty finite (N, 3) array")
    normalized = validate_system(magnets)
    solvers = {
        "analytic": analytic_field,
        "surface_quadrature": surface_quadrature_field,
        "volume_integral": volume_integral_field,
    }
    if solver not in solvers:
        raise ValueError("solver must be analytic, surface_quadrature or volume_integral")

    gradients = {}
    angles = {}
    for magnet in normalized:
        rotation = magnet["rotation_global_from_local"]
        local_magnetization = rotation.T @ magnet["magnetization_global_Am"]
        transverse_magnitude = float(np.linalg.norm(local_magnetization[:2]))
        if transverse_magnitude <= np.finfo(float).tiny:
            raise ValueError(
                f"Magnet {magnet['magnet_id']} has no transverse magnetization; "
                "its local in-plane angle is undefined"
            )
        derivative_local = np.asarray([
            -local_magnetization[1], local_magnetization[0], 0.0
        ])
        derivative_global = rotation @ derivative_local
        evaluator = solvers[solver]
        if solver == "analytic":
            derivative_field = evaluator(
                points,
                magnet["center_m"],
                magnet["dimensions_m"],
                derivative_global,
                rotation,
            )
        else:
            derivative_field = evaluator(
                points,
                magnet["center_m"],
                magnet["dimensions_m"],
                derivative_global,
                rotation,
                order,
            )
        gradients[magnet["magnet_id"]] = derivative_field
        angles[magnet["magnet_id"]] = float(
            np.arctan2(local_magnetization[1], local_magnetization[0])
        )
    return {
        "dB_dtheta_T_per_rad": gradients,
        "local_magnetization_angles_rad": angles,
        "solver": solver,
        "magnet_ids": [item["magnet_id"] for item in normalized],
        "derivative": "exact_for_uniform_magnetization_linearity",
        "physical_assumption": (
            "Each prism has prescribed uniform magnetization; angle changes rotate "
            "only the local transverse magnetization while holding magnitude and "
            "local axial component fixed. Mutual demagnetization is not modeled."
        ),
    }


def field(points_global_m, magnets, solver="analytic", order=16):
    """Return total field [T] from a non-overlapping rectangular-prism system."""
    return field_contributions(points_global_m, magnets, solver, order)["total_B_T"]


def interaction_analysis(magnets, solver="analytic", order=16):
    """Report fixed-magnetization pair fields at each magnet's center.

    The calculation uses uniform prescribed magnetization and linear vector
    superposition. It does not model torque, interaction energy, magnetic
    permeability, or magnetization response.
    """
    if (not isinstance(magnets, (list, tuple))
            or not 1 <= len(magnets) <= MAX_INTERACTION_MAGNETS):
        raise ValueError(
            f"magnets must contain between 1 and {MAX_INTERACTION_MAGNETS} items"
        )
    normalized = validate_system(magnets)
    if solver != "analytic":
        raise ValueError("interaction analysis currently supports only analytic")
    if isinstance(order, bool) or not isinstance(order, int) or order < 4:
        raise ValueError("order must be an integer >= 4")

    individual = []
    pairwise = []
    for affected in normalized:
        affected_id = affected["magnet_id"]
        affected_center = np.asarray(affected["center_m"], dtype=float)
        affected_magnetization = np.asarray(
            affected["magnetization_global_Am"], dtype=float
        )
        magnetization_norm = float(np.linalg.norm(affected_magnetization))
        external_sources = []
        source_records = []
        for source in normalized:
            source_id = source["magnet_id"]
            if source_id == affected_id:
                continue
            source_field = None
            status = "COMPUTED"
            try:
                source_field = field(
                    affected_center[None, :],
                    [source],
                    solver="analytic",
                )[0]
                external_sources.append(source_field)
            except ValueError:
                status = "UNSUPPORTED_AT_TARGET_CENTER"
                source_field = None
            record = {
                "source_magnet_id": source_id,
                "affected_magnet_id": affected_id,
                "evaluation_location_m": affected_center.tolist(),
                "status": status,
                "field_T": (
                    source_field.tolist() if source_field is not None else None
                ),
                "magnitude_T": (
                    float(np.linalg.norm(source_field))
                    if source_field is not None
                    else None
                ),
            }
            source_records.append(record)
            pairwise.append(record)

        unsupported_count = sum(
            record["status"] != "COMPUTED" for record in source_records
        )
        if unsupported_count:
            external_field = None
            external_status = "PARTIAL_UNSUPPORTED"
            parallel_field = None
            transverse_field = None
        else:
            external_field = (
                np.sum(external_sources, axis=0)
                if external_sources
                else np.zeros(3, dtype=float)
            )
            external_status = "COMPUTED"
            if magnetization_norm > 0:
                direction = affected_magnetization / magnetization_norm
                parallel_field = float(np.dot(external_field, direction)) * direction
                transverse_field = external_field - parallel_field
            else:
                external_status = "ZERO_MAGNETIZATION"
                parallel_field = None
                transverse_field = None

        individual.append({
            "magnet_id": affected_id,
            "ring_id": affected.get("ring_id"),
            "center_m": affected_center.tolist(),
            "magnetization_global_Am": affected_magnetization.tolist(),
            "status": external_status,
            "external_field_at_center_T": (
                external_field.tolist() if external_field is not None else None
            ),
            "external_magnitude_T": (
                float(np.linalg.norm(external_field))
                if external_field is not None else None
            ),
            "parallel_external_field_T": (
                parallel_field.tolist() if parallel_field is not None else None
            ),
            "transverse_external_field_T": (
                transverse_field.tolist() if transverse_field is not None else None
            ),
            "unsupported_source_count": unsupported_count,
            "pair_count": len(source_records),
        })

    return {
        "evidence_status": "FIXED_MAGNETIZATION_INTERACTION_SIMULATION",
        "physical_assumption": (
            "Uniform prescribed magnetization and linear vector superposition; "
            "mutual demagnetization, torque, interaction energy and magnetization "
            "response are not modeled"
        ),
        "coordinate_frame": "global_cartesian",
        "units": {"position": "m", "field": "T"},
        "solver": "analytic",
        "n_magnets": len(normalized),
        "n_pair_records": len(pairwise),
        "individual_magnet_records": individual,
        "pairwise_records": pairwise,
        "torque_supported": False,
        "interaction_energy_supported": False,
        "magnetization_response_supported": False,
    }
