"""Deterministic low-discrepancy multi-start angle optimization."""
from __future__ import annotations

import math

import numpy as np

from .angle_optimization import (
    _magnets_with_angle_offsets,
    _wrap_angle,
    optimize_field_match_angles,
)
from .multimagnet import validate_system


def _first_primes(count: int) -> list[int]:
    primes: list[int] = []
    candidate = 2
    while len(primes) < count:
        is_prime = True
        for divisor in primes:
            if divisor * divisor > candidate:
                break
            if candidate % divisor == 0:
                is_prime = False
                break
        if is_prime:
            primes.append(candidate)
        candidate += 1
    return primes


def _radical_inverse(index: int, base: int) -> float:
    value = 0.0
    factor = 1.0 / base
    remaining = index
    while remaining:
        remaining, digit = divmod(remaining, base)
        value += digit * factor
        factor /= base
    return value


def optimize_field_match_angles_multistart(
    points_global_m,
    magnets,
    target_field_T,
    *,
    n_starts=8,
    **optimizer_options,
) -> dict[str, object]:
    """Run deterministic Halton-sequence starts and return the best local fit.

    The first start is the supplied magnet configuration. Remaining starts
    sample independent angle offsets in [-pi, pi) using a deterministic
    low-discrepancy Halton sequence. Every start runs the same single-start
    Armijo optimizer. This improves basin exploration but does not certify a
    global optimum.
    """
    if (
        isinstance(n_starts, bool)
        or not isinstance(n_starts, (int, np.integer))
        or n_starts <= 0
    ):
        raise ValueError("n_starts must be a positive integer")
    n_starts = int(n_starts)

    normalized = validate_system(magnets)
    magnet_ids = [item["magnet_id"] for item in normalized]
    primes = _first_primes(len(magnet_ids))
    run_results = []

    for start_index in range(n_starts):
        if start_index == 0:
            start_offsets = {magnet_id: 0.0 for magnet_id in magnet_ids}
        else:
            sequence_index = start_index
            start_offsets = {
                magnet_id: (
                    2.0 * math.pi * _radical_inverse(sequence_index, primes[dimension])
                    - math.pi
                )
                for dimension, magnet_id in enumerate(magnet_ids)
            }
        start_magnets = _magnets_with_angle_offsets(normalized, start_offsets)
        result = optimize_field_match_angles(
            points_global_m,
            start_magnets,
            target_field_T,
            **optimizer_options,
        )
        absolute_offsets = {
            magnet_id: _wrap_angle(
                start_offsets[magnet_id] + result["angle_offsets_rad"][magnet_id]
            )
            for magnet_id in magnet_ids
        }
        run_results.append({
            "start_index": start_index,
            "start_angle_offsets_rad": dict(start_offsets),
            "final_angle_offsets_rad": absolute_offsets,
            "initial_objective_T2": result["initial_objective_T2"],
            "final_objective_T2": result["final_objective_T2"],
            "iterations": result["iterations"],
            "converged": result["converged"],
            "stop_reason": result["stop_reason"],
            "optimized_magnets": result["optimized_magnets"],
            "objective_history_T2": result["objective_history_T2"],
        })

    best = min(
        run_results,
        key=lambda item: (item["final_objective_T2"], item["start_index"]),
    )
    return {
        "optimized_magnets": best["optimized_magnets"],
        "angle_offsets_rad": best["final_angle_offsets_rad"],
        "initial_objective_T2": best["initial_objective_T2"],
        "final_objective_T2": best["final_objective_T2"],
        "best_start_index": best["start_index"],
        "n_starts": n_starts,
        "runs": [
            {key: value for key, value in item.items() if key not in ("optimized_magnets", "objective_history_T2")}
            for item in run_results
        ],
        "global_optimum_guaranteed": False,
        "optimizer": "deterministic_halton_multistart_armijo",
        "objective_kind": "weighted_vector_field_mismatch_not_torque_or_efficiency",
    }
