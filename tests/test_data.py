import tempfile
import unittest
from pathlib import Path

from mithalbach.data import load_measurements, select


class PositionUncertaintyDataTests(unittest.TestCase):
    def _write(self, header, row):
        tmp = tempfile.TemporaryDirectory()
        path = Path(tmp.name) / "data.csv"
        path.write_text(header + "\n" + row + "\n", encoding="utf-8")
        return tmp, path

    def test_optional_position_uncertainties_are_loaded_and_selected(self):
        header = "measurement_id,magnet_id,split,x_m,y_m,z_m,bx_T,by_T,bz_T,sigma_x_m,sigma_y_m,sigma_z_m"
        row = "m1,A,validation,0.1,0.2,0.3,1e-3,2e-3,3e-3,1e-5,2e-5,3e-5"
        tmp, path = self._write(header, row)
        try:
            data = load_measurements(path)
            selected = select(data, "A", "validation")
            self.assertEqual(selected["sigma_position_m"].shape, (1, 3))
            self.assertEqual(selected["sigma_B_T"], None)
        finally:
            tmp.cleanup()

    def test_duplicate_csv_header_names_rejected(self):
        header = "measurement_id,magnet_id,split,x_m,y_m,z_m,bx_T,by_T,bz_T,bx_T"
        row = "m1,A,validation,0.1,0.2,0.3,1e-3,2e-3,3e-3,9e-3"
        tmp, path = self._write(header, row)
        try:
            with self.assertRaisesRegex(ValueError, "must be unique"):
                load_measurements(path)
        finally:
            tmp.cleanup()

    def test_whitespace_padded_csv_header_rejected(self):
        header = "measurement_id,magnet_id,split,x_m,y_m,z_m,bx_T,by_T,bz_T "
        row = "m1,A,validation,0.1,0.2,0.3,1e-3,2e-3,3e-3"
        tmp, path = self._write(header, row)
        try:
            with self.assertRaisesRegex(ValueError, "whitespace"):
                load_measurements(path)
        finally:
            tmp.cleanup()

    def test_partial_position_uncertainty_columns_rejected(self):
        header = "measurement_id,magnet_id,split,x_m,y_m,z_m,bx_T,by_T,bz_T,sigma_x_m"
        row = "m1,A,validation,0.1,0.2,0.3,1e-3,2e-3,3e-3,1e-5"
        tmp, path = self._write(header, row)
        try:
            with self.assertRaises(ValueError):
                load_measurements(path)
        finally:
            tmp.cleanup()


    def test_points_csv_loader(self):
        from mithalbach.data import load_points_csv
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "points.csv"
            path.write_text("x_m,y_m,z_m\n0.1,0.2,0.3\n", encoding="utf-8")
            points = load_points_csv(path)
            self.assertEqual(points.shape, (1, 3))
            self.assertEqual(points[0, 2], 0.3)

    def test_points_csv_rejects_nonfinite_values(self):
        from mithalbach.data import load_points_csv
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "points.csv"
            path.write_text("x_m,y_m,z_m\n0.1,nan,0.3\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_points_csv(path)

    def test_nonpositive_position_uncertainty_rejected(self):
        header = "measurement_id,magnet_id,split,x_m,y_m,z_m,bx_T,by_T,bz_T,sigma_x_m,sigma_y_m,sigma_z_m"
        row = "m1,A,validation,0.1,0.2,0.3,1e-3,2e-3,3e-3,1e-5,0,3e-5"
        tmp, path = self._write(header, row)
        try:
            with self.assertRaises(ValueError):
                load_measurements(path)
        finally:
            tmp.cleanup()


if __name__ == "__main__":
    unittest.main()
