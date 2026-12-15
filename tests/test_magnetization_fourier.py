import math
import unittest

from mithalbach.magnetization_fourier import (
    MagnetizationSegment,
    compute_magnetization_fourier_coefficients,
    ring_magnets_to_segments,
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
