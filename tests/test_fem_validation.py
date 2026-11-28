import unittest
import numpy as np
from mithalbach.fem_validation import evaluate_mesh_refinement


class FemMeshRefinementTests(unittest.TestCase):
    def setUp(self):
        self.points = np.array([[.021,.003,.007],[.027,-.004,.011],[-.019,.008,.013]])
        self.reference = np.array([[.10,.02,.03],[.04,-.01,.02],[-.02,.03,.01]])

    def levels(self, errors=(2e-4, 1e-5, 2e-6)):
        return [
            {"name": f"L{i}", "characteristic_size_m": size,
             "points_m": self.points.tolist(),
             "predicted_B_T": (self.reference + error).tolist()}
            for i, (size, error) in enumerate(zip((.004,.002,.001), errors))
        ]

    def evaluate(self, levels=None, **overrides):
        options = {"mesh_levels": self.levels() if levels is None else levels,
                   "analytic_B_T": self.reference.tolist(),
                   "analytic_points_m": self.points.tolist(),
                   "relative_permeability": 1.0,
                   "max_mesh_change_relative": 1e-3,
                   "max_analytic_relative_error": 1e-2,
                   "absolute_tolerance_T": 1e-7}
        options.update(overrides)
        return evaluate_mesh_refinement(**options)

    def test_converged_levels_and_analytic_benchmark_pass(self):
        result = self.evaluate()
        self.assertEqual(result["overall_gate"], "PASS")
        self.assertEqual(result["mesh_convergence_gate"]["status"], "PASS")
        self.assertEqual(result["analytic_benchmark_gate"]["status"], "PASS")
        self.assertEqual(len(result["adjacent_refinement_changes"]), 2)

    def test_mesh_nonconvergence_fails(self):
        result = self.evaluate(self.levels((1e-3,1e-3,8e-4)),
                               max_mesh_change_relative=1e-5,
                               max_analytic_relative_error=1.0)
        self.assertEqual(result["mesh_convergence_gate"]["status"], "FAIL")

    def test_analytic_disagreement_fails_despite_mesh_convergence(self):
        result = self.evaluate(self.levels((.02,.02001,.020001)),
                               max_mesh_change_relative=1e-3,
                               max_analytic_relative_error=1e-3)
        self.assertEqual(result["mesh_convergence_gate"]["status"], "PASS")
        self.assertEqual(result["analytic_benchmark_gate"]["status"], "FAIL")

    def test_requires_three_levels(self):
        with self.assertRaisesRegex(ValueError, "at least three"):
            self.evaluate(self.levels()[:2])

    def test_requires_strictly_refined_mesh_sizes(self):
        levels = self.levels()
        levels[2]["characteristic_size_m"] = levels[1]["characteristic_size_m"]
        with self.assertRaisesRegex(ValueError, "strictly decrease"):
            self.evaluate(levels)

    def test_rejects_coordinate_mismatch(self):
        levels = self.levels()
        levels[1]["points_m"][0][0] += 1e-5
        with self.assertRaisesRegex(ValueError, "identical global"):
            self.evaluate(levels)

    def test_rejects_analytic_coordinate_mismatch(self):
        bad_points = self.points.copy()
        bad_points[0, 0] += 1e-5
        with self.assertRaisesRegex(ValueError, "same global sample coordinates"):
            self.evaluate(analytic_points_m=bad_points.tolist())

    def test_rejects_nonunit_permeability_for_uniform_prism_benchmark(self):
        with self.assertRaisesRegex(ValueError, "requires relative_permeability=1.0"):
            self.evaluate(relative_permeability=1.05)

    def test_rejects_field_shape_mismatch(self):
        levels = self.levels()
        levels[1]["predicted_B_T"] = [[.1,.2,.3]]
        with self.assertRaisesRegex(ValueError, "counts must match"):
            self.evaluate(levels)

    def test_rejects_nonfinite_fields(self):
        levels = self.levels()
        levels[0]["predicted_B_T"][0][0] = float("nan")
        with self.assertRaisesRegex(ValueError, "finite"):
            self.evaluate(levels)

    def test_thresholds_are_explicit_and_validated(self):
        with self.assertRaisesRegex(ValueError, "positive and finite"):
            self.evaluate(absolute_tolerance_T=0.0)
        with self.assertRaisesRegex(ValueError, "non-negative and finite"):
            self.evaluate(max_mesh_change_relative=-1.0)

    def test_rejects_missing_mesh_size_as_clear_validation_error(self):
        levels = self.levels()
        levels[1]["characteristic_size_m"] = None
        with self.assertRaisesRegex(ValueError, "characteristic_size_m must be numeric"):
            self.evaluate(levels)

    def test_relative_error_uses_absolute_floor_near_zero(self):
        reference = np.zeros((3, 3))
        levels = [
            {"name": f"L{i}", "characteristic_size_m": size,
             "points_m": self.points.tolist(),
             "predicted_B_T": np.full((3, 3), 1e-8).tolist()}
            for i, size in enumerate((.004, .002, .001))
        ]
        result = evaluate_mesh_refinement(
            levels, reference, analytic_points_m=self.points.tolist(), relative_permeability=1.0,
            max_mesh_change_relative=0.0,
            max_analytic_relative_error=0.0, absolute_tolerance_T=1e-7)
        self.assertLess(result["analytic_benchmark_gate"]["max_relative_vector_error"], 1.0)

    def test_zero_reference_field_uses_absolute_tolerance(self):
        reference = np.zeros((3,3))
        levels = [{"name":f"L{i}", "characteristic_size_m":size,
                   "points_m":self.points.tolist(),
                   "predicted_B_T":np.full((3,3),value).tolist()}
                  for i,(size,value) in enumerate(((.004,1e-5),(.002,2e-7),(.001,1e-8)))]
        result = evaluate_mesh_refinement(
            levels, reference, analytic_points_m=self.points.tolist(), relative_permeability=1.0,
            max_mesh_change_relative=1e-3,
            max_analytic_relative_error=0.0, absolute_tolerance_T=1e-7)
        self.assertEqual(result["analytic_benchmark_gate"]["status"], "PASS")


if __name__ == "__main__":
    unittest.main()
