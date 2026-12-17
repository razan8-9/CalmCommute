import unittest

from calmcommute import load_network, plan_route
from calmcommute.directions import leave_by, parse_time, suggested_buffer


class TestDirections(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.net = load_network()

    def test_directions_mention_landmarks_and_terminus(self):
        route = plan_route(self.net, "northgate", "harborfront", profile="quieter")
        text = "\n".join(route.steps)
        self.assertIn("clock tower entrance", text)       # origin landmark
        self.assertIn("toward South Pier", text)          # direction of travel
        self.assertIn("Get off at Old Town", text)        # change point
        self.assertIn("cobbled square by the fountain", text)
        self.assertIn("ferry sign", text)                 # destination landmark

    def test_directions_include_sensory_expectations(self):
        route = plan_route(self.net, "northgate", "harborfront", profile="fastest")
        text = "\n".join(route.steps)
        self.assertIn("What to expect", text)
        self.assertIn("crowding", text)
        self.assertIn("stairs", text)  # Market Square is stairs only

    def test_leg_sensory_summary_fields(self):
        route = plan_route(self.net, "northgate", "harborfront", profile="fastest")
        leg = route.legs[0]
        self.assertEqual(leg.worst_crowding, "high")
        self.assertFalse(leg.step_free)
        self.assertGreaterEqual(leg.max_noise, 4)


class TestLeaveBy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.net = load_network()

    def test_leave_by_math_with_explicit_buffer(self):
        route = plan_route(self.net, "northgate", "harborfront",
                           profile="quieter", arrive_by="09:30", buffer_minutes=10)
        self.assertEqual(route.total_minutes, 24)
        self.assertEqual(route.leave_by.leave_by, "08:56")  # 09:30 - 24 - 10
        self.assertFalse(route.leave_by.buffer_was_suggested)

    def test_leave_by_suggested_buffer_has_reasons(self):
        route = plan_route(self.net, "northgate", "harborfront",
                           profile="quieter", arrive_by="09:30")
        lb = route.leave_by
        self.assertTrue(lb.buffer_was_suggested)
        self.assertEqual(lb.buffer_minutes, 8)  # 5 base + 3 for one change
        self.assertEqual(lb.leave_by, "08:58")
        self.assertTrue(lb.buffer_reasons)

    def test_crowded_route_gets_bigger_buffer(self):
        crowded = plan_route(self.net, "northgate", "harborfront", profile="fastest")
        buffer, reasons = suggested_buffer(crowded.legs)
        # 5 base + 5 crowded + 3 stairs, no changes
        self.assertEqual(buffer, 13)
        self.assertTrue(any("crowded" in r for r in reasons))

    def test_leave_by_crossing_midnight(self):
        lb = leave_by("00:20", total_minutes=40, legs=[], buffer_minutes=5)
        self.assertEqual(lb.leave_by, "23:35")
        self.assertTrue(lb.previous_day)

    def test_parse_time_validation(self):
        self.assertEqual(parse_time("09:30"), 570)
        for bad in ("9.30", "25:00", "09:60", "soon", ""):
            with self.assertRaises(ValueError):
                parse_time(bad)

    def test_negative_buffer_rejected(self):
        with self.assertRaises(ValueError):
            leave_by("09:30", 10, [], buffer_minutes=-1)


if __name__ == "__main__":
    unittest.main()
