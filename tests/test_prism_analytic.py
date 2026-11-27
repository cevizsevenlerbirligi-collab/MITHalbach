import unittest
import numpy as np
from mithalbach.prism import field as quadrature_field
from mithalbach.prism_analytic import field as analytic_field, geometry_tensor

class AnalyticPrismTests(unittest.TestCase):
    def setUp(self):
        self.dims=np.array([.010,.012,.008])
        self.center=np.array([.003,-.002,.004])
        self.m=np.array([1.1e5,-2.2e5,7.5e5])
        self.points=self.center+np.array([[.021,.031,.043],[.0,.0,.020],[.031,-.022,.014]])

    def test_closed_form_matches_surface_quadrature(self):
        exact=analytic_field(self.points,self.center,self.dims,self.m)
        numerical=quadrature_field(self.points,self.center,self.dims,self.m,order=96)
        np.testing.assert_allclose(exact,numerical,rtol=2e-8,atol=5e-12)

    def test_geometry_tensor_is_symmetric_and_trace_free(self):
        q=geometry_tensor(np.array([.023,.027,.041]),self.dims)
        np.testing.assert_allclose(q,q.T,rtol=0,atol=1e-12)
        self.assertAlmostEqual(float(np.trace(q)),0.0,places=11)

    def test_field_is_linear_in_magnetization(self):
        a=analytic_field(self.points,self.center,self.dims,self.m)
        b=analytic_field(self.points,self.center,self.dims,2.5*self.m)
        np.testing.assert_allclose(b,2.5*a,rtol=1e-13,atol=1e-15)

    def test_rotation_covariance(self):
        angle=.37
        rot=np.array([[np.cos(angle),-np.sin(angle),0],
                      [np.sin(angle),np.cos(angle),0],[0,0,1]])
        base=analytic_field(self.points,self.center,self.dims,self.m)
        rotated=analytic_field(self.points@rot.T,self.center@rot.T,self.dims,
                               self.m@rot.T,rotation_global_from_local=rot)
        np.testing.assert_allclose(rotated,base@rot.T,rtol=1e-11,atol=1e-13)

    def test_interior_point_rejected(self):
        with self.assertRaises(ValueError):
            analytic_field(np.zeros((1,3)),np.zeros(3),self.dims,self.m)

if __name__=="__main__":
    unittest.main()
