import io
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from trajectory_io import euroc_to_tum, tum_pose, tum_pose_ns


class TrajectoryTests(unittest.TestCase):
    def test_tum_order(self):
        self.assertEqual(tum_pose(1, (1, 2, 3), (0, 0, 0, 1)).split(),
                         ["1.000000000", "1.000000000", "2.000000000",
                          "3.000000000", "0.000000000", "0.000000000",
                          "0.000000000", "1.000000000"])

    def test_ros_nanosecond_timestamp(self):
        pose = tum_pose_ns(1403715271716819613, (1, 2, 3), (0, 0, 0, 1))
        self.assertTrue(pose.startswith("1403715271.716819613 "))

    def test_euroc_quaternion_and_timestamp(self):
        source = io.StringIO("#timestamp [ns]\n1403715271716819613,1,2,3,1,0,0,0,4\n")
        output = io.StringIO()
        self.assertEqual(euroc_to_tum(source, output), 1)
        self.assertEqual(output.getvalue().split()[0], "1403715271.716819613")
        self.assertEqual(output.getvalue().split()[-1], "1.000000000")

    def test_normalize_euroc_quaternion(self):
        output = io.StringIO()
        euroc_to_tum(io.StringIO("1,0,0,0,2,0,0,0\n"), output)
        self.assertEqual(output.getvalue().split()[-1], "1.000000000")

    def test_reject_nonmonotonic(self):
        row = "100,1,2,3,1,0,0,0\n"
        with self.assertRaises(ValueError):
            euroc_to_tum(io.StringIO(row + row), io.StringIO())

    def test_reject_empty(self):
        with self.assertRaises(ValueError):
            euroc_to_tum(io.StringIO("# header\n"), io.StringIO())

    def test_reject_nonfinite(self):
        with self.assertRaises(ValueError):
            euroc_to_tum(io.StringIO("1,nan,2,3,1,0,0,0\n"), io.StringIO())

    def test_reject_zero_quaternion(self):
        with self.assertRaises(ValueError):
            tum_pose(1, (1, 2, 3), (0, 0, 0, 0))


if __name__ == "__main__":
    unittest.main()