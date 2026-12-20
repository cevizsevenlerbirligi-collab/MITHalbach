"""Volume-averaged, self-consistent recoil solve for a finite rectangular prism.

The primary interaction operator is Newell's analytical volume-averaged
rectangular-prism demagnetization tensor. A separate surface-charge
point-collocation calculation is retained as a diagnostic, not as the
constitutive field used by the solver.
"""
from __future__ import annotations

import math
import numpy as np

from .dipole import MU0
from .material import PermanentMagnetMaterial
from .prism import field as prism_field
from .newell_demagnetization import build_newell_prism_mesh_tensor, newell_prism_block


def _proper_rotation(value):
    rotation = np.asarray(value, dtype=float)
    if rotation.shape != (3, 3) or not np.all(np.isfinite(rotation)):
        raise ValueError("rotation_global_from_local must be finite 3x3")
    if (not np.allclose(rotation.T @ rotation, np.eye(3), atol=1e-8)
            or not np.isclose(np.linalg.det(rotation), 1.0, atol=1e-8)):
        raise ValueError("rotation_global_from_local must be proper orthonormal")
    return rotation


def solve_prism_recoil_cells(
    material: PermanentMagnetMaterial,
    center_global_m,
    dimensions_m,
    *,
    easy_axis_local=(0.0, 0.0, 1.0),
    rotation_global_from_local=None,
    external_field_global_A_per_m=(0.0, 0.0, 0.0),
    temperature_K: float,
    subdivisions=(2, 2, 2),
    quadrature_order: int = 12,
    tolerance: float = 1e-7,
    max_iterations: int = 100,
    relaxation: float = 0.8,
    max_cells: int = 64,
) -> dict[str, object]:
    """Solve the reversible recoil law using Newell volume-averaged interactions.

    Each cell carries a uniform magnetization vector constrained to the common
    easy axis. The constitutive field is the average over the receiving cell,
    assembled from Newell's analytical prism interaction blocks. A separate
    surface-charge point-field evaluation is reported as a discretization
    diagnostic only; it does not drive the constitutive update.

    This is a piecewise-uniform Galerkin/method-of-moments discretization, not
    a continuous nonlinear FEM/BEM solution or a hysteresis model.
    """
    center = np.asarray(center_global_m, dtype=float)
    dimensions = np.asarray(dimensions_m, dtype=float)
    easy_local = np.asarray(easy_axis_local, dtype=float)
    external = np.asarray(external_field_global_A_per_m, dtype=float)
    if center.shape != (3,) or not np.all(np.isfinite(center)):
        raise ValueError("center_global_m must be a finite 3-vector")
    if dimensions.shape != (3,) or not np.all(np.isfinite(dimensions)) or np.any(dimensions <= 0):
        raise ValueError("dimensions_m must contain three positive finite lengths")
    if easy_local.shape != (3,) or not np.all(np.isfinite(easy_local)):
        raise ValueError("easy_axis_local must be a finite 3-vector")
    easy_norm = float(np.linalg.norm(easy_local))
    if easy_norm <= 0:
        raise ValueError("easy_axis_local must be non-zero")
    easy_local = easy_local / easy_norm
    if external.shape != (3,) or not np.all(np.isfinite(external)):
        raise ValueError("external_field_global_A_per_m must be a finite 3-vector")

    if (not isinstance(subdivisions, (tuple, list)) or len(subdivisions) != 3
            or any(isinstance(n, bool) or not isinstance(n, int) or n < 1 for n in subdivisions)):
        raise ValueError("subdivisions must contain three positive integers")
    counts = np.asarray(subdivisions, dtype=int)
    cell_count = int(np.prod(counts))
    if isinstance(max_cells, bool) or not isinstance(max_cells, int) or max_cells < 1:
        raise ValueError("max_cells must be a positive integer")
    if max_cells > 64:
        raise ValueError("max_cells cannot exceed the laptop-safe hard cap of 64")
    if cell_count > max_cells:
        raise ValueError(f"cell count {cell_count} exceeds max_cells={max_cells}")
    if isinstance(quadrature_order, bool) or not isinstance(quadrature_order, int) or quadrature_order < 4:
        raise ValueError("quadrature_order must be an integer >= 4")
    if isinstance(max_iterations, bool) or not isinstance(max_iterations, int) or max_iterations < 1:
        raise ValueError("max_iterations must be a positive integer")
    tolerance = float(tolerance)
    relaxation = float(relaxation)
    if not math.isfinite(tolerance) or not 0 < tolerance < 1:
        raise ValueError("tolerance must be finite and between 0 and 1")
    if not math.isfinite(relaxation) or not 0 < relaxation <= 1:
        raise ValueError("relaxation must be finite and in (0,1]")

    rotation = np.eye(3) if rotation_global_from_local is None else _proper_rotation(
        rotation_global_from_local
    )
    easy_global = rotation @ easy_local
    cell_dimensions = dimensions / counts
    axes = [(np.arange(n, dtype=float) + 0.5) / n - 0.5 for n in counts]
    gx, gy, gz = np.meshgrid(*axes, indexing="ij")
    local_centres = np.column_stack((gx.ravel(), gy.ravel(), gz.ravel())) * dimensions
    centres = center + local_centres @ rotation.T

    br = material.br_at_temperature(temperature_K)
    chi_recoil = material.mu_recoil - 1.0
    h_external_parallel = float(np.dot(external, easy_global))
    initial_m = br / MU0 + chi_recoil * h_external_parallel
    magnetization = np.full(cell_count, initial_m, dtype=float)
    history = []

    newell_result = build_newell_prism_mesh_tensor(
        dimensions,
        subdivisions,
        rotation_global_from_local=rotation,
        max_cells=max_cells,
    )
    interaction_tensor = np.asarray(
        newell_result["interaction_tensor"], dtype=np.float64
    )
    # N maps source-cell M to minus the receiving-cell averaged H.
    interaction_matrix = -np.einsum(
        "a,ijab,b->ij", easy_global, interaction_tensor, easy_global,
        optimize=True,
    )
    cell_centres_from_tensor = np.asarray(
        newell_result["cell_centres_global_m"], dtype=np.float64
    )
    if not np.allclose(
        centres, center[None, :] + cell_centres_from_tensor,
        rtol=0.0, atol=1e-13,
    ):
        raise RuntimeError("Newell tensor cell centres disagree with solver mesh")

    def evaluate_internal_h(current_m):
        magnetization_vectors = current_m[:, None] * easy_global[None, :]
        h_demag_average = -np.einsum(
            "ijab,jb->ia", interaction_tensor, magnetization_vectors,
            optimize=True,
        )
        return h_demag_average + external[None, :]

    def evaluate_point_collocation_h(current_m):
        # Independent diagnostic only. This field is evaluated at cell centres
        # and must not be substituted for the receiving-cell volume average.
        total_b = np.zeros((cell_count, 3), dtype=np.float64)
        for source_index in range(cell_count):
            total_b += prism_field(
                centres,
                centres[source_index],
                cell_dimensions,
                current_m[source_index] * easy_global,
                rotation_global_from_local=rotation,
                order=quadrature_order,
            )
        return (
            total_b / MU0
            - current_m[:, None] * easy_global[None, :]
            + external[None, :]
        )

    converged = False
    relative_constitutive_residual_history = []
    for iteration in range(1, max_iterations + 1):
        h_parallel = (
            interaction_matrix @ magnetization + h_external_parallel
        )
        target_m = br / MU0 + chi_recoil * h_parallel
        constitutive_defect = target_m - magnetization
        constitutive_scale = max(1.0, float(np.max(np.abs(target_m))))
        relative_constitutive_residual = (
            float(np.max(np.abs(constitutive_defect))) / constitutive_scale
        )
        relative_constitutive_residual_history.append(
            relative_constitutive_residual
        )

        # Convergence is defined by the constitutive fixed-point residual,
        # not by the under-relaxed update. Otherwise a tiny relaxation factor
        # could falsely report convergence while the physical equation remains
        # materially unsatisfied.
        if relative_constitutive_residual <= tolerance:
            converged = True
            break

        updated = magnetization + relaxation * constitutive_defect
        delta = float(np.max(np.abs(updated - magnetization)))
        scale = max(1.0, float(np.max(np.abs(updated))))
        history.append(delta / scale)
        magnetization = updated

    if not converged:
        raise RuntimeError(
            f"prism recoil iteration did not converge in {max_iterations} iterations; "
            "last relative constitutive residual="
            f"{relative_constitutive_residual_history[-1]:.6g}"
        )

    h_internal = evaluate_internal_h(magnetization)
    h_parallel = h_internal @ easy_global
    matrix_reconstructed_h_parallel = (
        interaction_matrix @ magnetization + h_external_parallel
    )
    interaction_matrix_field_residual = float(
        np.max(np.abs(h_parallel - matrix_reconstructed_h_parallel))
    )
    field_scale = max(1.0, float(np.max(np.abs(h_parallel))))
    relative_interaction_matrix_field_residual = (
        interaction_matrix_field_residual / field_scale
    )
    if relative_interaction_matrix_field_residual > max(tolerance, 1e-12):
        raise RuntimeError(
            "Newell tensor contraction disagrees with its projected scalar "
            "interaction matrix: relative residual="
            f"{relative_interaction_matrix_field_residual:.6g}"
        )
    h_point_collocation = evaluate_point_collocation_h(magnetization)
    point_vs_volume_average = h_point_collocation - h_internal
    point_vs_volume_average_rms = float(
        np.sqrt(np.mean(np.sum(point_vs_volume_average**2, axis=1)))
    )
    volume_average_h_rms = float(
        np.sqrt(np.mean(np.sum(h_internal**2, axis=1)))
    )

    constitutive_target = br / MU0 + chi_recoil * h_parallel
    constitutive_residual = magnetization - constitutive_target
    final_relative_constitutive_residual = (
        float(np.max(np.abs(constitutive_residual)))
        / max(1.0, float(np.max(np.abs(constitutive_target))))
    )
    if final_relative_constitutive_residual > tolerance:
        raise RuntimeError(
            "final direct-field constitutive residual exceeds tolerance: "
            f"{final_relative_constitutive_residual:.6g} > {tolerance:.6g}"
        )

    # Algebraically independent solve of the same Newell-defined linear
    # system. This checks iteration/relaxation bookkeeping, not the tensor kernel.
    system_matrix = np.eye(cell_count) - chi_recoil * interaction_matrix
    right_hand_side = np.full(
        cell_count, br / MU0 + chi_recoil * h_external_parallel, dtype=float
    )
    direct_magnetization = np.linalg.solve(system_matrix, right_hand_side)
    direct_system_residual = (
        system_matrix @ direct_magnetization - right_hand_side
    )
    fixed_point_operator = chi_recoil * interaction_matrix
    fixed_point_spectral_radius = float(
        np.max(np.abs(np.linalg.eigvals(fixed_point_operator)))
    )
    relaxed_iteration_matrix = (
        (1.0 - relaxation) * np.eye(cell_count)
        + relaxation * fixed_point_operator
    )
    relaxed_iteration_spectral_radius = float(
        np.max(np.abs(np.linalg.eigvals(relaxed_iteration_matrix)))
    )
    system_condition_number = float(np.linalg.cond(system_matrix))

    a, b, c = cell_dimensions
    dimension_norm = np.sqrt(a*a + b*b + c*c)
    exact_point_centre_factors = np.asarray([
        (2.0 / np.pi) * np.arctan((b*c) / (a*dimension_norm)),
        (2.0 / np.pi) * np.arctan((a*c) / (b*dimension_norm)),
        (2.0 / np.pi) * np.arctan((a*b) / (c*dimension_norm)),
    ])
    exact_volume_average_self_tensor = newell_prism_block(
        np.zeros(3, dtype=np.float64), cell_dimensions
    )
    exact_volume_average_self_factor = float(
        easy_local @ exact_volume_average_self_tensor @ easy_local
    )
    self_factor_diagonal_error = float(
        np.max(np.abs(
            np.diag(interaction_matrix) + exact_volume_average_self_factor
        ))
    )
    reciprocity_max_abs_defect = float(
        np.max(np.abs(interaction_matrix - interaction_matrix.T))
    )
    symmetric_interaction_eigenvalues = np.linalg.eigvalsh(
        0.5 * (interaction_matrix + interaction_matrix.T)
    )
    # Physical discrete magnetostatic energy for the Newell volume-averaged
    # operator and piecewise-uniform cell magnetization:
    # E_demag = (mu0/2) sum_i V_i M_i . sum_j(N_ij M_j).
    # All cells have equal volume and the exact Newell operator is reciprocal.
    symmetric_interaction = 0.5 * (interaction_matrix + interaction_matrix.T)
    cell_volume = float(np.prod(cell_dimensions))
    magnetization_vectors = magnetization[:, None] * easy_global[None, :]
    demagnetizing_energy_J = float(
        0.5 * MU0 * cell_volume * np.einsum(
            "ia,ijab,jb->", magnetization_vectors,
            interaction_tensor, magnetization_vectors, optimize=True
        )
    )
    demagnetizing_energy_density_J_per_m3 = (
        demagnetizing_energy_J / float(np.prod(dimensions))
    )
    scalar_operator_energy_J = float(
        -0.5 * MU0 * cell_volume
        * magnetization @ symmetric_interaction @ magnetization
    )
    energy_formulation_difference_J = abs(
        demagnetizing_energy_J - scalar_operator_energy_J
    )
    magnetization_vectors = magnetization[:, None] * easy_global[None, :]
    b_internal = MU0 * (h_internal + magnetization_vectors)

    hcj_min = material.hcj_min_at_temperature(temperature_K) if material.hcJ_min_A_per_m is not None else None
    reverse_ratio = (
        float(np.max(np.maximum(0.0, -h_parallel)) / hcj_min)
        if hcj_min is not None else None
    )
    return {
        "cell_centres_global_m": centres.tolist(),
        "cell_dimensions_m": cell_dimensions.tolist(),
        "subdivisions": [int(n) for n in counts],
        "cell_count": cell_count,
        "easy_axis_global": easy_global.tolist(),
        "cell_magnetization_parallel_A_per_m": magnetization.tolist(),
        "cell_H_internal_parallel_A_per_m": h_parallel.tolist(),
        "cell_B_internal_global_T": b_internal.tolist(),
        "magnetization_min_A_per_m": float(np.min(magnetization)),
        "magnetization_max_A_per_m": float(np.max(magnetization)),
        "max_constitutive_residual_A_per_m": float(np.max(np.abs(constitutive_residual))),
        "iterations": iteration,
        "final_relative_change": history[-1] if history else 0.0,
        "relative_constitutive_residual_history": relative_constitutive_residual_history,
        "final_relative_constitutive_residual": final_relative_constitutive_residual,
        "linear_system_diagnostic": {
            "direct_solution_max_abs_M_difference_A_per_m": float(
                np.max(np.abs(magnetization - direct_magnetization))
            ),
            "direct_solution_max_abs_system_residual_A_per_m": float(
                np.max(np.abs(direct_system_residual))
            ),
            "interaction_matrix_vs_tensor_contraction_max_abs_residual_A_per_m": interaction_matrix_field_residual,
            "interaction_matrix_vs_tensor_contraction_relative_residual": relative_interaction_matrix_field_residual,
            "system_condition_number_2": system_condition_number,
            "unrelaxed_fixed_point_spectral_radius": fixed_point_spectral_radius,
            "relaxed_iteration_spectral_radius": relaxed_iteration_spectral_radius,
            "max_abs_reciprocity_defect": reciprocity_max_abs_defect,
            "symmetric_interaction_min_eigenvalue": float(
                np.min(symmetric_interaction_eigenvalues)
            ),
            "symmetric_interaction_max_eigenvalue": float(
                np.max(symmetric_interaction_eigenvalues)
            ),
            "full_vector_operator_min_eigenvalue": newell_result["symmetric_operator_min_eigenvalue"],
            "full_vector_operator_max_eigenvalue": newell_result["symmetric_operator_max_eigenvalue"],
            "cell_volume_m3": cell_volume,
            "demagnetizing_energy_J": demagnetizing_energy_J,
            "demagnetizing_energy_density_J_per_m3": demagnetizing_energy_density_J_per_m3,
            "scalar_projection_energy_J": scalar_operator_energy_J,
            "energy_formulation_absolute_difference_J": energy_formulation_difference_J,
            "energy_interpretation": (
                "PHYSICAL_DISCRETE_MAGNETOSTATIC_ENERGY_FOR_THE_PIECEWISE_UNIFORM "
                "MODEL: derived from Newell's reciprocal volume-averaged prism operator"
            ),
            "analytic_axis_projected_self_factor_expected_A_per_m_per_A_per_m": float(-exact_volume_average_self_factor),
            "point_centre_axis_projected_self_factor_reference": float(
                np.dot(exact_point_centre_factors, easy_local*easy_local)
            ),
            "point_vs_volume_average_H_rms_A_per_m": point_vs_volume_average_rms,
            "volume_average_H_rms_A_per_m": volume_average_h_rms,
            "point_vs_volume_average_relative_rms": (
                point_vs_volume_average_rms / volume_average_h_rms
                if volume_average_h_rms > 0 else None
            ),
            "max_abs_diagonal_self_factor_error": self_factor_diagonal_error,
            "scope": "Newell analytical volume-averaged Galerkin interaction operator; independent MagTense comparison is performed by the validation harness",
        },
        "convergence_history": history,
        "quadrature_order": quadrature_order,
        "quadrature_order_scope": "POINT_FIELD_DIAGNOSTIC_ONLY; NOT_USED_BY_NEWELL_CONSTITUTIVE_OPERATOR",
        "temperature_K": float(temperature_K),
        "reverse_internal_field_to_HcJ_min_ratio": reverse_ratio,
        "irreversible_demagnetization_assessment": (
            "NOT_PREDICTED; HcJ ratio is a screening indicator only"
            if hcj_min is not None else
            "NOT_PREDICTED; HcJ lower-bound data unavailable"
        ),
        "assumptions": [
            "uniform material grade and temperature in all cells",
            "equal-size parallel cuboid cells with one common local-to-global rotation",
            "magnetization is constrained to one common local easy axis",
            "linear reversible recoil law only",
            "piecewise-uniform sub-prism magnetization with Newell receiver-volume-averaged interactions",
            "external applied field is spatially uniform over the prism",
            "no explicit separate-magnet mutual demagnetization; other magnets may only enter through the prescribed uniform external field",
            "no hysteresis knee, irreversible demagnetization or thermal feedback",
        ],
        "interaction_method": "NEWELL_1993_ANALYTICAL_VOLUME_AVERAGED_WITH_FAR_FIELD_ASYMPTOTIC",
        "evidence_status": "SIMULATED_VOLUME_AVERAGED_PRISM_RECOIL",
    }
