# Mutual Fund Analytics - Capstone Project I

Bluestock Fintech internship capstone: exploratory analysis of Indian mutual fund data
(fund master, NAV history) combined with live NAV data from the free mfapi.in API.

## Project structure

```
mf-analytics/
├── data/
│   ├── raw/            # 10 provided CSVs (read-only)
│   │   └── live/       # live NAV CSVs fetched from mfapi.in
│   └── processed/      # cleaned data (Day 2+)
├── notebooks/          # EDA notebooks
├── sql/                # SQL schema and queries
├── dashboard/          # dashboard files
├── reports/            # data quality summary, anomaly logs
├── data_ingestion.py   # load, profile, validate the provided CSVs
├── live_nav_fetch.py   # fetch live NAV for 6 schemes from mfapi.in
└── requirements.txt
```

## How to run

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python data_ingestion.py
python live_nav_fetch.py
```

## Day 1 status - Data ingestion

- Loaded and profiled all 10 provided CSVs (shape, dtypes, head, anomalies).
- Explored the fund master (fund houses, categories, sub-categories, risk grades).
- Validated AMFI scheme codes between fund master and NAV history (both directions).
- Fetched live NAV for HDFC Top 100 Direct (125497) and 5 key large-cap schemes.
- Findings: see `reports/data_quality_summary.md`.

## Data sources

- Provided Bluestock datasets (data/raw)
- Live NAV: https://api.mfapi.in/mf/{scheme_code}

## Next steps

Day 2: data cleaning and SQL database design.
