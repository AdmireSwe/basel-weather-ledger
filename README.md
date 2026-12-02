# Basel Weather Ledger

[Open the interactive explorer](https://admireswe.github.io/basel-weather-ledger/)

Explore the warmest and wettest observed days of each ISO week at the Basel / Binningen weather station. Set a year, compare the weekly extremes and download the selection as CSV. The archive covers 14 February 2018 through 1 December 2026.

**Built in December 2026.** Dates in the archive refer to measurements at Basel / Binningen. The data were published together in December 2026.

## Read the data

Source: MeteoSwiss, automatic weather stations. Station **BAS** sits at 316 m above sea level, at 47.541142° N, 7.583525° E. Each row retains the station's reported date and its two daily measurements.

| Field | Definition |
|---|---|
| `tmax_c` | `tre200dx`, daily maximum air temperature 2 m above ground, in °C |
| `rain_mm` | `rre150d0`, total precipitation in mm from 06:00 UTC on the labelled date to 06:00 UTC the following day |
| `selected` | `heat` for the week's highest daily maximum, `rain` for its highest positive precipitation total, or both |

Weeks run Monday through Sunday. The first and last weeks use only days within the stated date range. Each metric is ranked independently among its available measurements. The earliest date wins a tie. A week with zero measured precipitation has no wettest-day entry. When both peaks fall on the same day, one row carries both labels.

The December 2026 snapshot contains 3,213 daily station reports across 460 ISO weeks. Both metrics were present every day. Weekly selection produced 801 distinct records. For example, 17 August 2022 accounted for **57.4 mm** of precipitation at this station. The archive keeps weekly extrema, so summing the selected rows understates full-period precipitation. A high daily maximum alone does not establish a heatwave.

## Run or rebuild

Run these commands from the repository root with Python 3.9 or later.

```sh
python -m http.server 8000
```

Open <http://localhost:8000/>. The static explorer reads the bundled JSON files. No API key, account or third-party script is required.

```sh
python rebuild.py
python -m unittest -v
```

The rebuild reads the official historical and recent daily CSVs and only processes the fixed date window. To reproduce a saved release after the upstream files change, supply copies with `python rebuild.py --historical path/to/historical.csv --recent path/to/recent.csv`. The output is `data/archive.json` and `data/coverage.json`. The coverage manifest includes a hash of the in-window date, temperature and precipitation values so upstream corrections can be detected across releases.

## Sources and rights

[Station catalogue entry](https://data.geo.admin.ch/api/stac/v1/collections/ch.meteoschweiz.ogd-smn/items/bas) · [Historical daily CSV](https://data.geo.admin.ch/ch.meteoschweiz.ogd-smn/bas/ogd-smn_bas_d_historical.csv) · [Recent daily CSV](https://data.geo.admin.ch/ch.meteoschweiz.ogd-smn/bas/ogd-smn_bas_d_recent.csv) · [Parameter definitions](https://data.geo.admin.ch/ch.meteoschweiz.ogd-smn/ogd-smn_meta_parameters.csv)

The measurements are published under [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/). This project selects weekly peak dates and reformats the measurements as JSON and CSV. Retain the credit **Source: MeteoSwiss** when sharing these data. [Terms of use](https://opendatadocs.meteoswiss.ch/general/terms-of-use)
