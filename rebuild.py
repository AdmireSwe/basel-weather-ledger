"""Rebuild the Basel/Binningen weekly selection using the Python standard library."""
import argparse
import csv
import hashlib
import io
import json
import math
import urllib.request
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from itertools import groupby
from pathlib import Path

START = date(2018, 2, 14)
END = date(2026, 12, 1)
BASE = "https://data.geo.admin.ch/ch.meteoschweiz.ogd-smn/bas/ogd-smn_bas_d_"
SOURCES = tuple(BASE + window + ".csv" for window in ("historical", "recent"))
DATA = Path(__file__).resolve().parent / "data"


@contextmanager
def source_text(url, local):
    with (local.open("rb") if local else urllib.request.urlopen(url, timeout=60)) as stream:
        with io.TextIOWrapper(stream, encoding="latin-1", newline="") as text:
            yield text


def number(raw, field):
    if not raw.strip():
        return None
    value = float(raw)
    if not math.isfinite(value) or (field == "rain_mm" and value < 0):
        raise ValueError(f"Unexpected {field} value: {raw!r}")
    return value


def read_daily(text, start, end):
    rows = csv.DictReader(text, delimiter=";")
    fields = {"station_abbr", "reference_timestamp", "tre200dx", "rre150d0"}
    if not fields.issubset(rows.fieldnames or []):
        raise ValueError("Unexpected MeteoSwiss daily CSV columns")
    for row in rows:
        day = datetime.strptime(row["reference_timestamp"], "%d.%m.%Y %H:%M").date()
        if start <= day <= end:
            if row["station_abbr"] != "BAS":
                raise ValueError(f"Unexpected station for {day}: {row['station_abbr']}")
            yield day, (number(row["tre200dx"], "tmax_c"), number(row["rre150d0"], "rain_mm"))


def encode(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def select(daily):
    """Select the earliest warmest day and earliest wettest positive day per ISO week."""
    records = []
    for _, group in groupby(sorted(daily), key=lambda day: day.isocalendar()[:2]):
        days = list(group)
        flags = {}
        for column, flag in enumerate(("heat", "rain")):
            valid = [day for day in days if daily[day][column] is not None]
            if valid:
                winner = max(valid, key=lambda day: daily[day][column])
                if flag == "heat" or daily[winner][column] > 0:
                    flags.setdefault(winner, []).append(flag)
        for day in sorted(flags):
            tmax, rain = daily[day]
            records.append(dict(date=day.isoformat(), tmax_c=tmax, rain_mm=rain, selected=flags[day]))
    return records


def rebuild(historical=None, recent=None, output=DATA):
    daily = {}
    for url, local in zip(SOURCES, (historical, recent)):
        with source_text(url, local) as source:
            for day, values in read_daily(source, START, END):
                if day in daily and daily[day] != values:
                    raise ValueError(f"Conflicting duplicated source day {day}")
                daily[day] = values
    if len(daily) != (END - START).days + 1:
        missing = [START + timedelta(days=n) for n in range((END - START).days + 1)
                   if START + timedelta(days=n) not in daily]
        raise ValueError(f"Source coverage incomplete: {len(missing)} dates absent; first: {missing[0]}")
    records = select(daily)
    daily_signature = "\n".join(encode([day.isoformat(), *daily[day]]) for day in sorted(daily))
    coverage = dict(start=START.isoformat(), end=END.isoformat(), station="BAS",
                    daily_rows=len(daily), selected_dates=len(records),
                    weeks=len({day.isocalendar()[:2] for day in daily}),
                    missing_temperature_days=sum(v[0] is None for v in daily.values()),
                    missing_precipitation_days=sum(v[1] is None for v in daily.values()),
                    daily_values_sha256=hashlib.sha256(daily_signature.encode()).hexdigest())
    output.mkdir(parents=True, exist_ok=True)
    (output / "archive.json").write_text("[\n" + ",\n".join(map(encode, records)) + "\n]\n",
                                        encoding="utf-8")
    (output / "coverage.json").write_text(json.dumps(coverage, indent=2) + "\n", encoding="utf-8")
    return coverage


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--historical", type=Path, help="Local copy of official historical daily CSV")
    parser.add_argument("--recent", type=Path, help="Local copy of official recent daily CSV")
    parser.add_argument("--output", type=Path, default=DATA)
    args = parser.parse_args()
    print(json.dumps(rebuild(args.historical, args.recent, args.output), indent=2))
