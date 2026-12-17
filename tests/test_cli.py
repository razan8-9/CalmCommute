import contextlib
import io
import unittest

from calmcommute.cli import main


def run_cli(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class TestCli(unittest.TestCase):
    def test_stations_lists_sample_data_banner(self):
        code, out, _ = run_cli(["stations"])
        self.assertEqual(code, 0)
        self.assertIn("SAMPLE DATA", out)
        self.assertIn("northgate", out)
        self.assertIn("stairs only", out)

    def test_plan_quieter_with_leave_by(self):
        code, out, _ = run_cli(["plan", "northgate", "harborfront",
                                "--prefer", "quieter", "--arrive-by", "09:30"])
        self.assertEqual(code, 0)
        self.assertIn("Tram T2", out)
        self.assertIn("Leave by 08:58", out)
        self.assertIn("What to expect", out)

    def test_plan_unknown_station_exits_nonzero(self):
        code, _, err = run_cli(["plan", "northgate", "atlantis"])
        self.assertEqual(code, 2)
        self.assertIn("Unknown station", err)

    def test_samples_command(self):
        code, out, _ = run_cli(["samples"])
        self.assertEqual(code, 0)
        self.assertIn("fewest-transfers", out)
        self.assertIn("step-free", out)


if __name__ == "__main__":
    unittest.main()
