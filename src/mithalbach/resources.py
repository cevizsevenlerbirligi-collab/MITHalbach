"""Transparent workload estimates for memory-constrained virtual-lab runs.

Estimates guide batching and warn about expensive runs. They never silently
lower physical resolution, quadrature order, sample counts or search coverage.
"""
from __future__ import annotations

import math
import os
import platform


def _positive_int(value, name):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer")
    return value


def plan_workload(solver, point_count, magnet_count=1, order=16,
                  memory_budget_mb=128.0, monte_carlo_samples=1,
                  optimizer_population=1, optimizer_generations=1):
    """Estimate workload and safe observation batching for a field calculation."""
    if solver not in {"analytic", "surface_quadrature", "volume_integral"}:
        raise ValueError("solver must be analytic, surface_quadrature or volume_integral")
    point_count = _positive_int(point_count, "point_count")
    magnet_count = _positive_int(magnet_count, "magnet_count")
    order = _positive_int(order, "order")
    monte_carlo_samples = _positive_int(monte_carlo_samples, "monte_carlo_samples")
    optimizer_population = _positive_int(optimizer_population, "optimizer_population")
    optimizer_generations = _positive_int(optimizer_generations, "optimizer_generations")
    budget = float(memory_budget_mb)
    if not math.isfinite(budget) or budget <= 0:
        raise ValueError("memory_budget_mb must be positive and finite")

    if solver == "surface_quadrature":
        bytes_per_point = 96 * order * order
        batch_size = max(1, int(budget * 1024 * 1024 // bytes_per_point))
        batch_size = min(point_count, batch_size)
        peak_estimate = batch_size * bytes_per_point
        batching_mode = "internal_memory_bounded_point_batches"
        batching_applied_by_solver = True
        operation_proxy = 6 * point_count * order * order * magnet_count
    elif solver == "volume_integral":
        bytes_per_point = 64 * order ** 3
        batch_size = 1
        peak_estimate = bytes_per_point
        batching_mode = "internal_one_point_at_a_time_loop"
        batching_applied_by_solver = True
        operation_proxy = point_count * order ** 3 * magnet_count
    else:
        bytes_per_point = 128
        batch_size = min(point_count, max(1, int(budget * 1024 * 1024 // bytes_per_point)))
        peak_estimate = batch_size * bytes_per_point
        batching_mode = "external_point_chunking_required" if batch_size < point_count else "vectorized_single_batch"
        batching_applied_by_solver = False
        operation_proxy = point_count * magnet_count

    optimizer_evaluations = optimizer_population * optimizer_generations
    repeated_runs = monte_carlo_samples * optimizer_evaluations
    total_operation_proxy = operation_proxy * repeated_runs
    warnings = []
    if peak_estimate > budget * 1024 * 1024:
        warnings.append(
            "Even the minimum/recommended batch exceeds the requested memory budget; "
            "reduce quadrature order or increase the budget."
        )
    if solver == "analytic" and batch_size < point_count:
        warnings.append(
            "The analytic solver currently vectorizes the full point set; split points "
            "externally into batches no larger than recommended_point_batch_size."
        )
    if total_operation_proxy >= 1_000_000_000:
        warnings.append("Very large operation proxy. Run a small pilot before the full workload.")
    if solver == "volume_integral" and order >= 32:
        warnings.append(
            "Volume-integral cost grows cubically with quadrature order; use it as a "
            "verification solver on modest point sets rather than a dense production grid."
        )

    return {
        "schema_version": 1,
        "evidence_status": "HEURISTIC_RESOURCE_PLAN",
        "solver": solver,
        "point_count": point_count,
        "magnet_count": magnet_count,
        "quadrature_order": order,
        "memory_budget_mb": budget,
        "estimated_peak_temporary_memory_mb": peak_estimate / (1024 * 1024),
        "recommended_point_batch_size": batch_size,
        "batching_mode": batching_mode,
        "batching_applied_by_solver": batching_applied_by_solver,
        "field_operation_proxy_per_run": int(operation_proxy),
        "monte_carlo_samples": monte_carlo_samples,
        "optimizer_population": optimizer_population,
        "optimizer_generations": optimizer_generations,
        "estimated_optimizer_evaluations": int(optimizer_evaluations),
        "combined_repetition_count": int(repeated_runs),
        "combined_operation_proxy": int(total_operation_proxy),
        "warnings": warnings,
        "policy": (
            "No scientific resolution or sample count is changed automatically. "
            "Batching is a memory-control mechanism; numerical settings remain explicit."
        ),
        "estimate_limitations": (
            "Memory and operation estimates are approximate and exclude Python, NumPy, "
            "input arrays, allocator overhead and operating-system usage."
        ),
    }


def host_profile(total_ram_gib=None, cpu_cores=None):
    """Return a small host profile; RAM is reported only when supplied."""
    if total_ram_gib is not None:
        total_ram_gib = float(total_ram_gib)
        if not math.isfinite(total_ram_gib) or total_ram_gib <= 0:
            raise ValueError("total_ram_gib must be positive and finite")
    if cpu_cores is None:
        cpu_cores = os.cpu_count()
    if cpu_cores is not None:
        cpu_cores = _positive_int(cpu_cores, "cpu_cores")
    return {
        "evidence_status": "HOST_PROFILE",
        "platform": platform.system(),
        "processor": platform.processor() or "unknown",
        "logical_cpu_count": cpu_cores,
        "total_ram_gib": total_ram_gib,
        "ram_detection": "user_supplied" if total_ram_gib is not None else "not_detected_without_optional_dependency",
        "recommendation": (
            "Set a conservative explicit memory budget and pilot the workload. "
            "Do not infer available RAM from total installed RAM."
        ),
    }
