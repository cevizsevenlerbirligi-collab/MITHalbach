import math
import unittest

from mithalbach.magnetization_fourier import (
    MagnetizationSegment,
    compute_magnetization_fourier_coefficients,
    ring_magnets_to_segments,
    rotate_magnetization_segments,
)


class MagnetizationFourierTests(unittest.TestCase):
    def test_global_fixed_vector_projection(self):
        segment = MagnetizationSegment(0.0, math.pi, math.pi / 2, 1.0)
        result = compute_magnetization_fourier_coefficients(
            [segment], [1], frame="global_vector_fixed"
        )
        coeff = result["harmonic_coefficients"][1]
        self.assertAlmostEqual(coeff["a_n_Am"], 0.0, places=12)
        self.assertAlmostEqual(coeff["b_n_Am"], 0.5, places=12)
        self.assertAlmostEqual(coeff["d_n_Am"], 0.5, places=12)
        self.assertAlmostEqual(coeff["e_n_Am"], 0.0, places=12)

    def test_local_radial_segment_coefficients(self):
        segment = MagnetizationSegment(0.0, math.pi, 0.0, 1.0)
        result = compute_magnetization_fourier_coefficients(
            [segment], [1], frame="local_components_constant"
        )
        coeff = result["harmonic_coefficients"][1]
        self.assertAlmostEqual(coeff["a_n_Am"], 0.0, places=12)
        self.assertAlmostEqual(coeff["b_n_Am"], 2.0 / math.pi, places=12)
        self.assertAlmostEqual(coeff["d_n_Am"], 0.0, places=12)
        self.assertAlmostEqual(coeff["e_n_Am"], 0.0, places=12)

    def test_independent_segment_angles_change_fourier_coefficients(self):
        baseline = [
            MagnetizationSegment(0.0, math.pi, 0.0, 1.0),
            MagnetizationSegment(math.pi, 2 * math.pi, math.pi, 1.0),
        ]
        changed = [
            MagnetizationSegment(0.0, math.pi, 0.0, 1.0),
            MagnetizationSegment(math.pi, 2 * math.pi, math.pi / 2, 1.0),
        ]
        b = compute_magnetization_fourier_coefficients(
            baseline, [1, 3], frame="local_components_constant"
        )
        c = compute_magnetization_fourier_coefficients(
            changed, [1, 3], frame="local_components_constant"
        )
        self.assertNotAlmostEqual(
            b["harmonic_coefficients"][1]["b_n_Am"],
            c["harmonic_coefficients"][1]["b_n_Am"],
        )

    def test_ring_prisms_convert_to_wrapped_angular_segments(self):
        magnets = []
        for i in range(4):
            angle = i * math.pi / 2
            magnets.append({
                "magnet_id": f"M{i}",
                "center_m": [math.cos(angle), math.sin(angle), 0.0],
                "dimensions_m": [0.1, 0.2, 0.1],
                "magnetization_global_Am": [
                    800000 * math.cos(angle),
                    800000 * math.sin(angle),
                    0.0,
                ],
            })
        segments = ring_magnets_to_segments(magnets)
        self.assertEqual(len(segments), 5)
        total_coverage = sum(s.end_angle_rad - s.start_angle_rad for s in segments)
        expected = 4 * 2 * math.atan(0.1)
        self.assertAlmostEqual(total_coverage, expected)
        result = compute_magnetization_fourier_coefficients(segments, [1, 3, 5])
        self.assertEqual(result["segment_count"], 5)

    def test_rotor_rotation_updates_global_vector_and_wraps(self):
        segment = MagnetizationSegment(5.5, 6.0, 1.2, 100.0, "M0")
        rotated = rotate_magnetization_segments([segment], 0.5, "global_vector_fixed")
        self.assertEqual(len(rotated), 2)
        self.assertAlmostEqual(rotated[0].start_angle_rad, 0.0)
        self.assertAlmostEqual(rotated[0].end_angle_rad, 0.21681469282041377)
        self.assertAlmostEqual(rotated[1].start_angle_rad, 6.0)
        self.assertAlmostEqual(rotated[1].end_angle_rad, 2 * math.pi)
        for item in rotated:
            self.assertAlmostEqual(item.orientation_angle_rad, 1.7)
            self.assertEqual(item.segment_id, "M0")

    def test_rotor_local_magnetization_angle_stays_local(self):
        segment = MagnetizationSegment(0.2, 0.8, math.pi / 3, 100.0, "M1")
        rotated = rotate_magnetization_segments(
            [segment], math.pi / 4, "local_components_constant"
        )
        self.assertEqual(len(rotated), 1)
        self.assertAlmostEqual(rotated[0].start_angle_rad, 0.2 + math.pi / 4)
        self.assertAlmostEqual(rotated[0].orientation_angle_rad, math.pi / 3)

    def test_overlapping_segments_and_axial_magnetization_are_rejected(self):
        overlap = [
            MagnetizationSegment(0.0, 1.0, 0.0, 1.0),
            MagnetizationSegment(0.5, 1.5, 0.0, 1.0),
        ]
        with self.assertRaises(ValueError):
            compute_magnetization_fourier_coefficients(overlap, [1])
        with self.assertRaises(ValueError):
            ring_magnets_to_segments([{
                "center_m": [1.0, 0.0, 0.0],
                "dimensions_m": [0.1, 0.2, 0.1],
                "magnetization_global_Am": [1.0, 0.0, 1.0],
            }])


if __name__ == "__main__":
    unittest.main()
