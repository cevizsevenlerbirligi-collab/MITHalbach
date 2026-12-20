import unittest
import numpy as np
from mithalbach.dipole import field as dipole_field
from mithalbach.prism import field,convergence_report
class PrismTests(unittest.TestCase):
    def test_far_field_dipole_limit(self):
        dims=np.array([.01,.012,.008]); m=np.array([0.,0.,8e5]); p=np.array([[0.,0.,.5]])
        finite=field(p,np.zeros(3),dims,m,order=32)
        dipole=dipole_field(p,np.zeros(3),m*np.prod(dims))
        np.testing.assert_allclose(finite,dipole,rtol=2e-3,atol=1e-12)
    def test_center_field_finite(self):
        b=field(np.zeros((1,3)),np.zeros(3),np.array([.01]*3),np.array([0.,0.,8e5]),order=20)
        self.assertTrue(np.all(np.isfinite(b))); self.assertGreater(b[0,2],0)
    def test_high_order_quadrature_converges_for_adjacent_cell_centres(self):
        dimensions = np.array([0.020, 0.010, 0.005])
        subdivisions = np.array([2, 2, 2])
        cell_dimensions = dimensions / subdivisions
        axes = [
            (np.arange(n, dtype=float) + 0.5) / n - 0.5
            for n in subdivisions
        ]
        gx, gy, gz = np.meshgrid(*axes, indexing="ij")
        centres = np.column_stack((gx.ravel(), gy.ravel(), gz.ravel())) * dimensions
        magnetization = np.array([0.0, 0.0, 8.0e5])

        fields = {}
        for order in (48, 64):
            total_b = np.zeros((len(centres), 3))
            for source_centre in centres:
                total_b += field(
                    centres, source_centre, cell_dimensions,
                    magnetization, order=order,
                )
            fields[order] = total_b / (4.0e-7 * np.pi) - magnetization

        difference = fields[64] - fields[48]
        rms_difference = float(
            np.sqrt(np.mean(np.sum(difference * difference, axis=1)))
        )
        reference_rms = float(
            np.sqrt(np.mean(np.sum(fields[64] * fields[64], axis=1)))
        )
        self.assertLess(rms_difference / reference_rms, 1e-9)

    def test_surface_rejected(self):
        with self.assertRaises(ValueError):
            field(np.array([[.005,0,0]]),np.zeros(3),np.array([.01]*3),np.array([0.,0.,8e5]))
    def test_convergence_report(self):
        r=convergence_report(np.array([[.02,.01,.03]]),np.zeros(3),np.array([.01]*3),
          np.array([0.,0.,8e5]),orders=(8,12,16))
        self.assertEqual(len(r["comparisons"]),2)
if __name__=="__main__": unittest.main()
