import math
import tempfile
import unittest
from pathlib import Path

from mithalbach.fem_case import MU0, write_cuboid_getdp_case


class CuboidFemCaseGenerationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_generates_consistent_physical_groups_and_linear_recoil_model(self):
        result = write_cuboid_getdp_case(
            self.root,
            dimensions_m=(0.01, 0.01, 0.01),
            center_m=(0.0, 0.0, 0.0),
            remanence_vector_T=(1.45, 0.0, 0.0),
            relative_permeability=1.0,
            air_padding_m=0.05,
            magnet_mesh_size_m=0.001,
            air_mesh_size_m=0.005,
            near_mesh_size_m=0.002,
            element_order=2,
        )
        geo = (self.root / "cuboid.geo").read_text(encoding="utf-8")
        pro = (self.root / "cuboid.pro").read_text(encoding="utf-8")
        self.assertIn('Physical Volume("Magnet", 1)', geo)
        self.assertIn('Physical Volume("Air", 2)', geo)
        self.assertIn('Physical Surface("OuterBoundary", 3)', geo)
        self.assertIn("xMinFaces() = Surface In BoundingBox", geo)
        self.assertIn("zMaxFaces() = Surface In BoundingBox", geo)
        self.assertIn("outerFaces() += zMaxFaces();", geo)
        self.assertNotIn("outerFaces() = Boundary", geo)
        self.assertIn("BooleanFragments", geo)
        self.assertIn("Field[1] = Distance;", geo)
        self.assertIn("Field[2] = Threshold;", geo)
        self.assertIn("Field[3] = Box;", geo)
        self.assertIn("Field[4] = Min;", geo)
        self.assertIn("Background Field = 4;", geo)
        self.assertIn("Mesh.ElementOrder = 2;", geo)
        self.assertEqual(result["element_order"], 2)
        self.assertIn("magnetFaces() += magZMax();", geo)
        self.assertEqual(result["mesh_refinement_strategy"]["type"], "Gmsh Distance + Threshold + Box background fields")
        self.assertLessEqual(result["mesh_sizes_m"]["magnet"], result["mesh_sizes_m"]["near_air"])
        self.assertIn("modelDim = 3;", pro)
        self.assertIn("Vol_Mag = Region[{1, 2}];", pro)
        self.assertIn("Vol_M_Mag = Region[1];", pro)
        self.assertIn('Include "Lib_Magnetostatics_a_phi.pro";', pro)
        expected_hc = -1.45 / MU0
        self.assertIn(f"Vector[{expected_hc:.17g}, 0, 0]", pro)
        self.assertEqual(result["evidence_status"], "FEM_MODEL_DECK_GENERATED_UNEXECUTED")
        self.assertGreater(result["geometry_selection_tolerance_m"], 1e-7)
        self.assertAlmostEqual(result["effective_hc_vector_A_per_m"][0], expected_hc)

    def test_non_axis_aligned_rotation_is_explicitly_rejected(self):
        with self.assertRaisesRegex(ValueError, "axis-aligned cuboids only"):
            write_cuboid_getdp_case(
                self.root,
                rotation_global_from_local=[[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]],
            )

    def test_negative_zero_remanence_components_are_normalized(self):
        write_cuboid_getdp_case(
            self.root, remanence_vector_T=(1.45, -0.0, 0.0)
        )
        pro = (self.root / "cuboid.pro").read_text(encoding="utf-8")
        self.assertIn("Vector[-1153873.3374162412, 0, 0]", pro)
        self.assertNotIn("-0,", pro)

    def test_invalid_dimensions_and_material_values_rejected(self):
        with self.assertRaises(ValueError):
            write_cuboid_getdp_case(self.root, dimensions_m=(0.01, 0.0, 0.01))
        with self.assertRaises(ValueError):
            write_cuboid_getdp_case(self.root, remanence_vector_T=(0.0, 0.0, 0.0))
        with self.assertRaises(ValueError):
            write_cuboid_getdp_case(self.root, relative_permeability=0.0)
        with self.assertRaises(ValueError):
            write_cuboid_getdp_case(self.root, air_padding_m=-0.01)

    def test_mesh_sizes_must_be_positive_and_ordered(self):
        with self.assertRaises(ValueError):
            write_cuboid_getdp_case(self.root, magnet_mesh_size_m=0.0)
        with self.assertRaises(ValueError):
            write_cuboid_getdp_case(
                self.root, magnet_mesh_size_m=0.01, air_mesh_size_m=0.001
            )
        with self.assertRaises(ValueError):
            write_cuboid_getdp_case(
                self.root, magnet_mesh_size_m=0.001, near_mesh_size_m=0.0005,
                air_mesh_size_m=0.005
            )
        with self.assertRaises(ValueError):
            write_cuboid_getdp_case(self.root, element_order=3)

    def test_geometry_and_model_filenames_must_be_safe_and_distinct(self):
        with self.assertRaises(ValueError):
            write_cuboid_getdp_case(self.root, geometry_file="../bad.geo")
        with self.assertRaises(ValueError):
            write_cuboid_getdp_case(
                self.root, geometry_file="same.file", model_file="same.file"
            )


if __name__ == "__main__":
    unittest.main()
