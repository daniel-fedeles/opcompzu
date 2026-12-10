"""Tests for pure OPCOM parsing and pricing logic."""

from datetime import date, timedelta, timezone
import importlib.util
from pathlib import Path
import sys
import unittest

_SPEC = importlib.util.spec_from_file_location(
    "opcom_pzu_data", Path(__file__).parents[1] / "custom_components/opcom_pzu/data.py"
)
_DATA = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _DATA
_SPEC.loader.exec_module(_DATA)
PricePoint = _DATA.PricePoint
cheapest_window = _DATA.cheapest_window
parse_csv_prices = _DATA.parse_csv_prices
parse_price = _DATA.parse_price
wholesale_cost_lei = _DATA.wholesale_cost_lei
window_contains = _DATA.window_contains


class ParseTests(unittest.TestCase):
    def test_romanian_price(self):
        self.assertEqual(parse_price("1.234,56"), 1234.56)

    def test_english_price(self):
        self.assertEqual(parse_price("1234.56"), 1234.56)

    def test_csv_prices_assign_ordered_intervals(self):
        content = "Interval;Preț mediu 60 min [Lei/MWh]\n" + "".join(
            f"{i};{100 - i},00\n" for i in range(1, 25)
        )
        points = parse_csv_prices(content, date(2026, 12, 10))
        self.assertEqual([point.price_lei_mwh for point in points[:2]], [99.0, 98.0])
        self.assertEqual(len(points), 24)

    def test_csv_requires_all_delivery_intervals(self):
        with self.assertRaises(ValueError):
            parse_csv_prices("Interval;Preț 60 min\n1;100\n", date(2026, 12, 10))


class DaylightSavingTests(unittest.TestCase):
    def _csv(self, count):
        return "Interval;Price 60 min\n" + "".join(f"{i};{i * 10}\n" for i in range(1, count + 1))

    def test_spring_forward_day_has_23_elapsed_hours(self):
        points = parse_csv_prices(self._csv(23), date(2026, 3, 29))
        self.assertEqual(len(points), 23)
        self.assertEqual((points[-1].start.astimezone(timezone.utc) - points[0].start.astimezone(timezone.utc)).total_seconds(), 22 * 3600)

    def test_fall_back_day_has_25_elapsed_hours(self):
        points = parse_csv_prices(self._csv(25), date(2026, 10, 25))
        self.assertEqual(len(points), 25)
        self.assertEqual(points[2].start.hour, 2)
        self.assertEqual(points[3].start.hour, 2)


class RecommendationTests(unittest.TestCase):
    def test_cheapest_contiguous_window(self):
        start = _DATA.datetime(2026, 12, 10, tzinfo=timezone.utc)
        points = [PricePoint(start + timedelta(hours=i), price) for i, price in enumerate([20, 1, 2, 20])]
        self.assertEqual([p.price_lei_mwh for p in cheapest_window(points, 2)], [1, 2])

    def test_wholesale_cost_for_22kw_two_hours(self):
        points = [PricePoint(_DATA.datetime.now(timezone.utc), 1000)] * 2
        self.assertEqual(wholesale_cost_lei(points, 2.2), 4.4)

    def test_missing_prices_have_no_recommendation(self):
        self.assertIsNone(cheapest_window([], 1))

    def test_window_contains_current_interval_and_excludes_end(self):
        start = _DATA.datetime(2026, 12, 10, 10, tzinfo=timezone.utc)
        window = [PricePoint(start, 1), PricePoint(start + timedelta(hours=1), 2)]
        self.assertTrue(window_contains(window, start + timedelta(minutes=30)))
        self.assertTrue(window_contains(window, start + timedelta(hours=1, minutes=30)))
        self.assertFalse(window_contains(window, start - timedelta(seconds=1)))
        self.assertFalse(window_contains(window, start + timedelta(hours=2)))

    def test_window_membership_handles_repeated_dst_hour_by_utc(self):
        points = parse_csv_prices(
            "Interval;Price 60 min\n" + "".join(f"{i};{i}\n" for i in range(1, 26)),
            date(2026, 10, 25),
        )
        window = points[2:4]
        self.assertTrue(window_contains(window, points[2].start.astimezone(timezone.utc) + timedelta(minutes=30)))
        self.assertTrue(window_contains(window, points[3].start.astimezone(timezone.utc) + timedelta(minutes=30)))
        self.assertFalse(window_contains(window, points[4].start.astimezone(timezone.utc)))


if __name__ == "__main__":
    unittest.main()
