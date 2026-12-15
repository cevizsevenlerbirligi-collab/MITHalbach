import unittest

import numpy as np

from mithalbach.constrained_angle_optimizer import _evaluate, optimize_magnetization_angles


class ConstrainedAngleOptimizerTests(unittest.TestCase):
    def setUp(self):
        torque = np.diag([2.0, 1.0, 2.0, 1.0])
        zero = np.zeros((4, 4))
        self.forms = [{
            "torque_matrix": torque,
            "force_x_matrix": zero,
            "force_y_matrix": zero,
        }]

    def test_optimizer_increases_mean_torque_with_analytic_gradient(self):
        result = optimize_magnetization_angles(
            self.forms,
            initial_angles_rad=[1.2, 1.0],
            remanence_t=[1.0, 1.0],
            angle_bounds_rad=np.array([[0.0, np.pi / 2], [0.0, np.pi / 2]]),
            maximum_torque_ripple=0.05,
            maximum_radial_force_n=1.0,
            max_iterations=500,
        )
        self.assertGreater(result["mean_torque_Nm"], 2.0)
        self.assertLess(np.max(result["angles_rad"]), 0.02)
        self.assertTrue(result["feasible"])
        self.assertFalse(result["global_optimality_claim"])

    def test_optimizer_respects_independent_angle_bounds(self):
        result = optimize_magnetization_angles(
            self.forms,
            initial_angles_rad=[-3.0, 3.0],
            remanence_t=[1.0, 1.0],
            angle_bounds_rad=np.array([[0.2, 0.8], [-0.4, 0.4]]),
            maximum_torque_ripple=0.05,
            maximum_radial_force_n=1.0,
            max_iterations=20,
        )
        self.assertGreaterEqual(result["angles_rad"][0], 0.2)
        self.assertLessEqual(result["angles_rad"][0], 0.8)
        self.assertGreaterEqual(result["angles_rad"][1], -0.4)
        self.assertLessEqual(result["angles_rad"][1], 0.4)

    def test_projected_gradient_recognizes_active_upper_bound(self):
        torque = np.diag([1.0, 2.0, 1.0, 2.0])
        zero = np.zeros((4, 4))
        forms = [{
            "torque_matrix": torque,
            "force_x_matrix": zero,
            "force_y_matrix": zero,
        }]
        result = optimize_magnetization_angles(
            forms,
            initial_angles_rad=[0.2, 0.2],
            remanence_t=[1.0, 1.0],
            angle_bounds_rad=np.array([[0.0, 0.4], [0.0, 0.4]]),
            maximum_torque_ripple=0.05,
            maximum_radial_force_n=1.0,
            max_iterations=100,
        )
        np.testing.assert_allclose(result["angles_rad"], [0.4, 0.4], atol=1e-5)
        self.assertTrue(result["converged"])

    def test_optimizer_handles_multiple_rotor_positions(self):
        second = dict(self.forms[0])
        second["torque_matrix"] = np.diag([1.8, 1.0, 1.8, 1.0])
        result = optimize_magnetization_angles(
            [self.forms[0], second],
            initial_angles_rad=[0.7, 0.9],
            remanence_t=[1.0, 1.0],
            angle_bounds_rad=np.array([[-1.0, 1.0], [-1.0, 1.0]]),
            maximum_torque_ripple=0.2,
            maximum_radial_force_n=1.0,
            max_iterations=100,
        )
        self.assertEqual(len(result["torque_by_position_Nm"]), 2)
        self.assertEqual(len(result["force_by_position_N"]), 2)

    def test_penalized_ripple_and_force_gradient_matches_finite_difference(self):
        rng = np.random.default_rng(8128)
        forms = []
        for scale in (1.0, 0.92):
            q_t = np.diag([2.0, 0.6, 1.8, 0.5]) * scale
            q_t += 0.02 * (lambda a: a + a.T)(rng.normal(size=(4, 4)))
            qx = 0.03 * rng.normal(size=(4, 4))
            qx = 0.5 * (qx + qx.T)
            qy = 0.03 * rng.normal(size=(4, 4))
            qy = 0.5 * (qy + qy.T)
            forms.append({
                "torque_matrix": q_t,
                "force_x_matrix": qx,
                "force_y_matrix": qy,
            })
        angles = np.array([0.43, -0.61])
        remanence = np.array([1.1, 0.85])
        kwargs = dict(
            ripple_limit=0.001,
            force_limit=0.001,
            torque_scale=2.0,
            ripple_penalty=3.0,
            force_penalty=4.0,
        )
        current = _evaluate(angles, remanence, forms, **kwargs)
        self.assertGreater(current["torque_ripple_coefficient"], kwargs["ripple_limit"])
        self.assertGreater(current["maximum_radial_force_N"], kwargs["force_limit"])
        numerical = np.zeros_like(angles)
        step = 1e-6
        for index in range(len(angles)):
            plus = angles.copy()
            minus = angles.copy()
            plus[index] += step
            minus[index] -= step
            fp = _evaluate(plus, remanence, forms, **kwargs)["objective"]
            fm = _evaluate(minus, remanence, forms, **kwargs)["objective"]
            numerical[index] = (fp - fm) / (2 * step)
        np.testing.assert_allclose(
            current["gradient"], numerical, rtol=2e-4, atol=2e-4
        )

    def test_invalid_form_dimension_is_rejected(self):
        bad = [{
            "torque_matrix": np.eye(3),
            "force_x_matrix": np.eye(3),
            "force_y_matrix": np.eye(3),
        }]
        with self.assertRaises(ValueError):
            optimize_magnetization_angles(
                bad, [0.0, 0.0], [1.0, 1.0], np.array([[-1, 1], [-1, 1]]),
                maximum_torque_ripple=0.1, maximum_radial_force_n=1.0,
            )


if __name__ == "__main__":
    unittest.main()
