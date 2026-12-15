"""Quadratic Maxwell-stress objectives from linear PM response fields."""
from __future__ import annotations

import math
import numpy as np

MU0 = 4.0e-7 * math.pi
TAU = 2.0 * math.pi


def build_maxwell_stress_quadratic_forms(
    basis_br_t: np.ndarray,
    basis_btheta_t: np.ndarray,
    theta_centers_rad: np.ndarray,
    airgap_radius_m: float,
    axial_length_m: float,
) -> dict:
    """Build symmetric torque and radial-force matrices from unit-PM responses.

    Basis arrays have shape (2*M, Ntheta), ordered [magnet_0_x, magnet_0_y,
    magnet_1_x, magnet_1_y, ...]. Each row is the air-gap field response to
    1 T remanence in that magnet's global x or y direction.

    For coefficient vector c=[Br_0 cos(a0), Br_0 sin(a0), ...], the fields
    are B_r=c@basis_br and B_theta=c@basis_btheta. The stress integrals become
    exact quadratic forms T=c.T@Q_T@c, Fx=c.T@Qx@c and Fy=c.T@Qy@c.
    """
    br_basis = np.asarray(basis_br_t, dtype=float)
    bt_basis = np.asarray(basis_btheta_t, dtype=float)
    theta = np.asarray(theta_centers_rad, dtype=float)
    radius = float(airgap_radius_m)
    length = float(axial_length_m)

    if br_basis.ndim != 2 or br_basis.shape[0] < 2 or br_basis.shape[0] % 2:
        raise ValueError("basis_br_t must have shape (2*M, Ntheta)")
    if bt_basis.shape != br_basis.shape:
        raise ValueError("radial and tangential basis arrays must have identical shape")
    if theta.ndim != 1 or theta.size != br_basis.shape[1] or theta.size < 8:
        raise ValueError("theta_centers_rad must match basis columns and contain >=8 cells")
    if not np.all(np.isfinite(br_basis)) or not np.all(np.isfinite(bt_basis)):
        raise ValueError("basis field arrays must be finite")
    if not np.all(np.isfinite(theta)):
        raise ValueError("theta_centers_rad must be finite")
    if not math.isfinite(radius) or radius <= 0 or not math.isfinite(length) or length <= 0:
        raise ValueError("air-gap radius and axial length must be positive and finite")

    theta_unwrapped = np.unwrap(theta)
    differences = np.diff(theta_unwrapped)
    dtheta = TAU / theta.size
    if not np.allclose(differences, dtheta, rtol=1e-8, atol=1e-10):
        raise ValueError("theta centers must be uniformly spaced over 2*pi")

    cos_theta = np.cos(theta)
    sin_theta = np.sin(theta)
    integration_weight = dtheta

    torque_matrix = (
        length * radius * radius / (2.0 * MU0) * integration_weight
        * (br_basis @ bt_basis.T + bt_basis @ br_basis.T)
    )
    force_x_matrix = (
        length * radius / MU0 * integration_weight
        * (
            0.5 * (br_basis * cos_theta) @ br_basis.T
            - 0.5 * (bt_basis * cos_theta) @ bt_basis.T
            - 0.5 * (br_basis * sin_theta) @ bt_basis.T
            - 0.5 * (bt_basis * sin_theta) @ br_basis.T
        )
    )
    force_y_matrix = (
        length * radius / MU0 * integration_weight
        * (
            0.5 * (br_basis * sin_theta) @ br_basis.T
            - 0.5 * (bt_basis * sin_theta) @ bt_basis.T
            + 0.5 * (br_basis * cos_theta) @ bt_basis.T
            + 0.5 * (bt_basis * cos_theta) @ br_basis.T
        )
    )

    torque_matrix = 0.5 * (torque_matrix + torque_matrix.T)
    force_x_matrix = 0.5 * (force_x_matrix + force_x_matrix.T)
    force_y_matrix = 0.5 * (force_y_matrix + force_y_matrix.T)

    return {
        "torque_matrix": torque_matrix,
        "force_x_matrix": force_x_matrix,
        "force_y_matrix": force_y_matrix,
        "coefficient_count": br_basis.shape[0],
        "magnet_count": br_basis.shape[0] // 2,
        "airgap_radius_m": radius,
        "axial_length_m": length,
        "theta_centers_rad": theta,
        "dtheta_rad": dtheta,
        "method": "linear_response_quadratic_maxwell_stress",
        "validity": "fixed_linear_permeability_and_fixed_geometry_only",
    }


def angles_to_coefficients(
    angles_rad: np.ndarray,
    remanence_t: np.ndarray | None = None,
) -> np.ndarray:
    """Convert one independent angle per magnet into interleaved x/y coefficients."""
    angles = np.asarray(angles_rad, dtype=float)
    if angles.ndim != 1 or angles.size == 0 or not np.all(np.isfinite(angles)):
        raise ValueError("angles_rad must be a non-empty finite 1D array")
    if remanence_t is None:
        magnitudes = np.ones_like(angles)
    else:
        magnitudes = np.asarray(remanence_t, dtype=float)
        if magnitudes.shape != angles.shape or not np.all(np.isfinite(magnitudes)):
            raise ValueError("remanence_t must match angles_rad and be finite")
        if np.any(magnitudes < 0):
            raise ValueError("remanence magnitudes cannot be negative")
    coefficients = np.empty(2 * angles.size, dtype=float)
    coefficients[0::2] = magnitudes * np.cos(angles)
    coefficients[1::2] = magnitudes * np.sin(angles)
    return coefficients


def combine_response_fields(
    coefficients: np.ndarray,
    basis_br_t: np.ndarray,
    basis_btheta_t: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Compose radial/tangential air-gap fields from a linear response basis."""
    c = np.asarray(coefficients, dtype=float)
    br_basis = np.asarray(basis_br_t, dtype=float)
    bt_basis = np.asarray(basis_btheta_t, dtype=float)
    if br_basis.ndim != 2 or bt_basis.shape != br_basis.shape:
        raise ValueError("basis field arrays must have identical 2D shapes")
    if c.shape != (br_basis.shape[0],) or not np.all(np.isfinite(c)):
        raise ValueError("coefficient vector length must match basis rows")
    return c @ br_basis, c @ bt_basis


def evaluate_quadratic_objective(
    coefficients: np.ndarray,
    matrix: np.ndarray,
) -> float:
    """Evaluate c.T Q c for a finite symmetric response matrix."""
    c = np.asarray(coefficients, dtype=float)
    q = np.asarray(matrix, dtype=float)
    if q.ndim != 2 or q.shape[0] != q.shape[1] or c.shape != (q.shape[0],):
        raise ValueError("matrix must be square and match coefficient vector")
    if not np.all(np.isfinite(q)) or not np.all(np.isfinite(c)):
        raise ValueError("matrix and coefficients must be finite")
    if not np.allclose(q, q.T, rtol=1e-9, atol=1e-10):
        raise ValueError("quadratic objective matrix must be symmetric")
    return float(c @ q @ c)


def angle_objective_and_gradient(
    angles_rad: np.ndarray,
    matrix: np.ndarray,
    remanence_t: np.ndarray | None = None,
) -> tuple[float, np.ndarray]:
    """Return c.T Q c and its exact derivative with respect to each magnet angle."""
    angles = np.asarray(angles_rad, dtype=float)
    coefficients = angles_to_coefficients(angles, remanence_t)
    q = np.asarray(matrix, dtype=float)
    if q.shape != (coefficients.size, coefficients.size):
        raise ValueError("quadratic matrix dimension must be twice the magnet count")
    if not np.all(np.isfinite(q)) or not np.allclose(q, q.T, rtol=1e-9, atol=1e-10):
        raise ValueError("quadratic matrix must be finite and symmetric")

    gradient_coefficients = 2.0 * (q @ coefficients)
    magnitudes = np.ones_like(angles) if remanence_t is None else np.asarray(remanence_t, dtype=float)
    gradient_angles = (
        -magnitudes * np.sin(angles) * gradient_coefficients[0::2]
        + magnitudes * np.cos(angles) * gradient_coefficients[1::2]
    )
    return float(coefficients @ q @ coefficients), gradient_angles
