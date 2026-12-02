import io
import json
import unittest
from datetime import date

from rebuild import DATA, END, START, read_daily, select


class WeeklySelection(unittest.TestCase):
    def test_ties_use_earliest_day_and_deduplicate_the_two_roles(self):
        data = {date(2022, 1, 5): (4.0, 3.0),
                date(2022, 1, 3): (4.0, 3.0),
                date(2022, 1, 4): (2.0, 0.0)}
        self.assertEqual(select(data), [
            {"date": "2022-01-03", "tmax_c": 4.0, "rain_mm": 3.0, "selected": ["heat", "rain"]}])

    def test_dry_weeks_have_no_rain_winner_and_missing_is_distinct_from_zero(self):
        records = select({date(2022, 1, 3): (-3.0, 0.0),
                          date(2022, 1, 4): (None, 0.0),
                          date(2022, 1, 10): (None, 7.0),
                          date(2022, 1, 17): (None, None)})
        self.assertEqual([r["selected"] for r in records], [["heat"], ["rain"]])
        self.assertIsNone(records[1]["tmax_c"])

    def test_iso_week_crosses_calendar_year_and_preserves_input_window(self):
        records = select({date(2021, 12, 31): (5, 0), date(2022, 1, 1): (0, 1),
                          date(2022, 1, 3): (-4, 0)})
        self.assertEqual([r["date"] for r in records],
                         ["2021-12-31", "2022-01-01", "2022-01-03"])
        self.assertEqual([r["selected"] for r in records], [["heat"], ["rain"], ["heat"]])

    def test_reads_csv_field_names_and_empty_or_invalid_values(self):
        header = "station_abbr;reference_timestamp;tre200dx;rre150d0\n"
        rows = list(read_daily(io.StringIO(header + "BAS;01.01.2022 00:00;;0\n"), START, END))
        self.assertEqual(rows, [(date(2022, 1, 1), (None, 0))])
        for bad in ["XXX;01.01.2022 00:00;1;0", "BAS;01.01.2022 00:00;1;-5",
                    "BAS;01.01.2022 00:00;nan;0"]:
            with self.assertRaises(ValueError):
                list(read_daily(io.StringIO(header + bad), START, END))

    def test_shipped_archive_has_sorted_unique_dates_and_unambiguous_peaks(self):
        rows = json.loads((DATA / "archive.json").read_text())
        coverage = json.loads((DATA / "coverage.json").read_text())
        self.assertEqual(coverage["daily_rows"], (END - START).days + 1)
        self.assertEqual(len(rows), coverage["selected_dates"])
        self.assertEqual([r["date"] for r in rows], sorted({r["date"] for r in rows}))
        seen = set()
        for row in rows:
            day = date.fromisoformat(row["date"])
            self.assertTrue(START <= day <= END)
            for tag in row["selected"]:
                self.assertIn(tag, {"rain", "heat"})
                key = (*day.isocalendar()[:2], tag)
                self.assertNotIn(key, seen)
                seen.add(key)
                if tag == "rain":
                    self.assertGreater(row["rain_mm"], 0)
                else:
                    self.assertIsNotNone(row["tmax_c"])


if __name__ == "__main__":
    unittest.main()
