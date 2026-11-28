import unittest

import numpy as np

from mithalbach.prism import field
from mithalbach.resources import host_profile, plan_workload


class ResourcePlanningTests(unittest.TestCase):
    def test_surface_solver_plan_respects_memory_budget(self):
        plan = plan_workload(
            "surface_quadrature", point_count=5000, magnet_count=16,
            order=24, memory_budget_mb=64,
        )
        self.assertGreaterEqual(plan["recommended_point_batch_size"], 1)
        self.assertLessEqual(plan["estimated_peak_temporary_memory_mb"], 64)
        self.assertEqual(plan["evidence_status"], "HEURISTIC_RESOURCE_PLAN")

    def test_analytic_solver_recommends_external_chunking_when_needed(self):
        plan = plan_workload(
            "analytic", point_count=2_000_000, magnet_count=16,
            memory_budget_mb=1,
        )
        self.assertLess(plan["recommended_point_batch_size"], plan["point_count"])
        self.assertEqual(plan["batching_mode"], "external_point_chunking_required")
        self.assertFalse(plan["batching_applied_by_solver"])
        self.assertTrue(any("split points externally" in item for item in plan["warnings"]))

    def test_volume_solver_warns_for_high_order(self):
        plan = plan_workload(
            "volume_integral", point_count=100, magnet_count=16,
            order=32, memory_budget_mb=128,
        )
        self.assertEqual(plan["recommended_point_batch_size"], 1)
        self.assertTrue(any("cubically" in item for item in plan["warnings"]))

    def test_resource_plan_does_not_change_requested_resolution(self):
        plan = plan_workload(
            "surface_quadrature", point_count=2048, magnet_count=16,
            order=20, memory_budget_mb=32,
            monte_carlo_samples=50, optimizer_population=10,
            optimizer_generations=20,
        )
        self.assertEqual(plan["point_count"], 2048)
        self.assertEqual(plan["quadrature_order"], 20)
        self.assertEqual(plan["monte_carlo_samples"], 50)
        self.assertEqual(plan["optimizer_population"], 10)
        self.assertEqual(plan["optimizer_generations"], 20)

    def test_invalid_workload_inputs_rejected(self):
        with self.assertRaises(ValueError):
            plan_workload("fem", 100)
        with self.assertRaises(ValueError):
            plan_workload("analytic", 0)
        with self.assertRaises(ValueError):
            plan_workload("analytic", 10, memory_budget_mb=0)

    def test_host_profile_does_not_guess_ram(self):
        profile = host_profile(cpu_cores=4)
        self.assertIsNone(profile["total_ram_gib"])
        self.assertEqual(profile["ram_detection"], "not_detected_without_optional_dependency")

    def test_host_profile_accepts_explicit_machine_limits(self):
        profile = host_profile(total_ram_gib=8, cpu_cores=4)
        self.assertEqual(profile["total_ram_gib"], 8.0)
        self.assertEqual(profile["logical_cpu_count"], 4)


class SurfaceQuadratureBatchingTests(unittest.TestCase):
    def setUp(self):
        self.points = np.array([
            [0.02, 0.01, 0.03],
            [0.03, -0.02, 0.04],
            [-0.04, 0.01, 0.02],
            [0.01, 0.05, -0.03],
            [0.06, 0.02, 0.01],
        ])
        self.args = (
            self.points, np.zeros(3), np.array([0.01, 0.012, 0.008]),
            np.array([0.0, 0.0, 8e5]),
        )

    def test_batch_sizes_produce_identical_fields(self):
        reference = field(*self.args, order=12, point_batch_size=1)
        batched = field(*self.args, order=12, point_batch_size=3)
        memory_limited = field(*self.args, order=12, max_working_memory_mb=0.02)
        np.testing.assert_allclose(batched, reference, rtol=1e-13, atol=1e-15)
        np.testing.assert_allclose(memory_limited, reference, rtol=1e-13, atol=1e-15)

    def test_explicit_batch_size_validation(self):
        with self.assertRaises(ValueError):
            field(*self.args, order=12, point_batch_size=0)

    def test_too_small_memory_budget_rejected(self):
        with self.assertRaises(ValueError):
            field(*self.args, order=24, max_working_memory_mb=0.0001)


if __name__ == "__main__":
    unittest.main()
