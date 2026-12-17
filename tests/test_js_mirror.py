"""Check the JavaScript mirror in web/index.html agrees with Python.

Extracts the <script> from the page, runs it under Node over a sweep of
origin/destination/preference/time-band combinations, and compares
station path, total minutes and transfers with the Python core.
Skipped when Node is not available.
"""

import json
import pathlib
import re
import shutil
import subprocess
import tempfile
import unittest

from calmcommute import load_network, plan_route
from calmcommute.routing import PROFILES, NoRouteError

ROOT = pathlib.Path(__file__).resolve().parent.parent

CASES = [
    (origin, destination, profile, band)
    for origin, destination in [
        ("northgate", "harborfront"),
        ("north-park", "beach-road"),
        ("clinic", "university"),
        ("westfield", "south-pier"),
        ("tech-park", "riverside"),
        ("hillcrest", "eastvale"),
    ]
    for profile in PROFILES
    for band in ("morning_peak", "midday", "evening")
]


@unittest.skipUnless(shutil.which("node"), "node not available")
class TestJsMirror(unittest.TestCase):
    def test_js_agrees_with_python(self):
        html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        script = re.search(r"<script>(.*)</script>", html, re.S).group(1)
        harness = """
const m = require(process.argv[1]);
const cases = JSON.parse(process.argv[2]);
const out = cases.map(([o, d, p, b]) => {
  try {
    const r = m.planRoute(m.NETWORK, o, d, p, b);
    return { path: r.stationPath, total: r.totalMinutes, transfers: r.transfers };
  } catch (e) { return { error: e.message }; }
});
console.log(JSON.stringify(out));
"""
        with tempfile.TemporaryDirectory() as tmp:
            js_path = pathlib.Path(tmp) / "calm.js"
            js_path.write_text(script, encoding="utf-8")
            # Syntax check first, the same check documented in the README.
            subprocess.run(["node", "--check", str(js_path)], check=True)
            result = subprocess.run(
                ["node", "-e", harness, str(js_path), json.dumps(CASES)],
                check=True, capture_output=True, text=True)
        js_results = json.loads(result.stdout)

        network = load_network()
        self.assertEqual(len(js_results), len(CASES))
        for (origin, destination, profile, band), js in zip(CASES, js_results):
            label = f"{origin}->{destination} {profile} {band}"
            try:
                route = plan_route(network, origin, destination,
                                   profile=profile, time_band=band)
            except NoRouteError:
                self.assertIn("error", js, label)
                continue
            self.assertNotIn("error", js, label)
            self.assertEqual(js["path"], route.station_path, label)
            self.assertEqual(js["total"], route.total_minutes, label)
            self.assertEqual(js["transfers"], route.transfers, label)


if __name__ == "__main__":
    unittest.main()
