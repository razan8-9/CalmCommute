import unittest

from calmcommute import load_network, plan_route
from calmcommute.model import Edge, Line, Network, Station
from calmcommute.routing import NoRouteError


def tiny_network():
    """A known 4-station graph: A-B-D is short, A-C-D is long, B is stairs."""
    def st(sid, step_free=True):
        return Station(sid, sid.upper(), 0, 0, step_free, f"landmark {sid}", "notes")

    stations = {s: st(s, step_free=(s != "b")) for s in "abcd"}
    lines = {
        "L1": Line("L1", "Line 1", "metro", "#000", ("a", "b", "d")),
        "L2": Line("L2", "Line 2", "tram", "#111", ("a", "c", "d")),
    }
    crowd = {"morning_peak": "low", "midday": "low",
             "evening_peak": "low", "evening": "low"}
    edges = [
        Edge("L1", "a", "b", 2, False, 5, dict(crowd, midday="high"), "loud"),
        Edge("L1", "b", "d", 2, False, 5, dict(crowd, midday="high"), "loud"),
        Edge("L2", "a", "c", 5, True, 1, dict(crowd), "calm"),
        Edge("L2", "c", "d", 5, True, 1, dict(crowd), "calm"),
    ]
    return Network("Testville (sample)", "SAMPLE DATA", 3, stations, lines, edges)


class TestDijkstraOnKnownGraph(unittest.TestCase):
    def setUp(self):
        self.net = tiny_network()

    def test_fastest_takes_short_path(self):
        route = plan_route(self.net, "a", "d", profile="fastest")
        self.assertEqual(route.station_path, ["a", "b", "d"])
        self.assertEqual(route.total_minutes, 4)
        self.assertEqual(route.transfers, 0)

    def test_quieter_avoids_crowded_loud_path(self):
        route = plan_route(self.net, "a", "d", profile="quieter")
        self.assertEqual(route.station_path, ["a", "c", "d"])

    def test_step_free_avoids_stairs_station(self):
        route = plan_route(self.net, "a", "d", profile="step-free")
        self.assertEqual(route.station_path, ["a", "c", "d"])
        self.assertTrue(all(leg.step_free for leg in route.legs))

    def test_step_free_to_stairs_station_has_no_route(self):
        with self.assertRaises(NoRouteError):
            plan_route(self.net, "a", "b", profile="step-free")

    def test_same_origin_and_destination(self):
        route = plan_route(self.net, "a", "a")
        self.assertEqual(route.total_minutes, 0)
        self.assertEqual(route.legs, [])

    def test_invalid_station_raises_with_suggestion(self):
        with self.assertRaises(ValueError):
            plan_route(self.net, "a", "nowhere")

    def test_invalid_profile_and_time_band(self):
        with self.assertRaises(ValueError):
            plan_route(self.net, "a", "d", profile="teleport")
        with self.assertRaises(ValueError):
            plan_route(self.net, "a", "d", time_band="brunch")


class TestSampleNetworkPreferences(unittest.TestCase):
    """The bundled SAMPLE DATA (fictional Riverton)."""

    @classmethod
    def setUpClass(cls):
        cls.net = load_network()

    def test_sample_data_is_labelled_and_sized(self):
        self.assertIn("SAMPLE DATA", self.net.notice)
        self.assertTrue(15 <= len(self.net.stations) <= 25)
        self.assertTrue(4 <= len(self.net.lines) <= 6)

    def test_fastest_uses_crowded_metro(self):
        route = plan_route(self.net, "northgate", "harborfront", profile="fastest")
        self.assertEqual([leg.line_id for leg in route.legs], ["M1"])
        self.assertIn("market-square", route.station_path)
        self.assertEqual(route.total_minutes, 14)

    def test_step_free_avoids_stairs_station_market_square(self):
        route = plan_route(self.net, "northgate", "harborfront", profile="step-free")
        self.assertNotIn("market-square", route.station_path)
        for sid in route.station_path:
            self.assertTrue(self.net.stations[sid].step_free, sid)
        self.assertTrue(all(leg.step_free for leg in route.legs))

    def test_quieter_avoids_crowded_metro_leg(self):
        fastest = plan_route(self.net, "northgate", "harborfront", profile="fastest")
        quieter = plan_route(self.net, "northgate", "harborfront", profile="quieter")
        self.assertNotIn("M1", [leg.line_id for leg in quieter.legs])
        self.assertGreater(quieter.total_minutes, fastest.total_minutes)
        self.assertTrue(all(leg.worst_crowding != "high" for leg in quieter.legs))

    def test_fewest_transfers_takes_direct_bus(self):
        fastest = plan_route(self.net, "north-park", "beach-road", profile="fastest")
        fewest = plan_route(self.net, "north-park", "beach-road",
                            profile="fewest-transfers")
        self.assertEqual(fewest.transfers, 0)
        self.assertEqual([leg.line_id for leg in fewest.legs], ["B2"])
        self.assertGreater(fastest.transfers, fewest.transfers)
        self.assertLess(fastest.total_minutes, fewest.total_minutes)

    def test_station_lookup_by_name_and_id(self):
        by_id = plan_route(self.net, "northgate", "harborfront")
        by_name = plan_route(self.net, "Northgate", "Harborfront")
        self.assertEqual(by_id.station_path, by_name.station_path)

    def test_unknown_station_error_is_helpful(self):
        with self.assertRaises(ValueError) as ctx:
            plan_route(self.net, "northgate", "atlantis")
        self.assertIn("Unknown station", str(ctx.exception))

    def test_every_station_pair_is_reachable_fastest(self):
        for a in self.net.stations:
            for b in self.net.stations:
                if a != b:
                    route = plan_route(self.net, a, b, profile="fastest")
                    self.assertEqual(route.station_path[0], a)
                    self.assertEqual(route.station_path[-1], b)


if __name__ == "__main__":
    unittest.main()
