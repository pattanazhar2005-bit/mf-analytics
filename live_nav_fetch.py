"""Fetch live NAV history from mfapi.in and save raw CSVs.

Run from the project root:  python live_nav_fetch.py
Outputs: data/raw/live/*.csv and reports/live_fetch_summary.csv
"""
import os
import time

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE, OUT = "https://api.mfapi.in/mf", "data/raw/live"
os.makedirs(OUT, exist_ok=True)
os.makedirs("reports", exist_ok=True)

PRIMARY = {125497: "HDFC Top 100 Direct"}
KEY = {119551: "SBI Bluechip", 120503: "ICICI Bluechip", 118632: "Nippon Large Cap",
       119092: "Axis Bluechip", 120841: "Kotak Bluechip"}


def make_session():
    s = requests.Session()
    retry = Retry(total=4, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])
    s.mount("https://", HTTPAdapter(max_retries=retry))
    return s


def fetch_nav(code, s):
    r = s.get(f"{BASE}/{code}", timeout=30)
    r.raise_for_status()
    j = r.json()
    if not j.get("data"):
        raise ValueError(f"No NAV data returned for {code}")
    df = pd.DataFrame(j["data"])
    df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y")
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
    meta = j.get("meta", {})
    for k in ("scheme_code", "scheme_name", "fund_house", "scheme_category"):
        df[k] = meta.get(k)
    df["fetched_at"] = pd.Timestamp.now().isoformat(timespec="seconds")
    return df.sort_values("date").reset_index(drop=True), meta


def main():
    s = make_session()
    summary, frames = [], []
    for code, label in {**PRIMARY, **KEY}.items():
        try:
            df, meta = fetch_nav(code, s)
        except Exception as e:
            print(f"FAILED {code} {label}: {e}")
            summary.append({"code": code, "expected": label, "status": f"FAILED: {e}"})
            continue
        fname = f"{OUT}/nav_{code}_{label.lower().replace(' ', '_')}.csv"
        df.to_csv(fname, index=False)
        frames.append(df)
        latest = df.iloc[-1]
        summary.append({"code": code, "expected": label, "api_name": meta.get("scheme_name"),
                        "rows": len(df), "first": df["date"].min().date(),
                        "latest_date": latest["date"].date(), "latest_nav": latest["nav"],
                        "null_nav": int(df["nav"].isna().sum()), "status": "OK"})
        print(f"saved {fname} ({len(df)} rows)")
        time.sleep(0.5)
    if frames:
        pd.concat(frames).to_csv(f"{OUT}/nav_key_schemes_combined.csv", index=False)
    out = pd.DataFrame(summary)
    out.to_csv("reports/live_fetch_summary.csv", index=False)
    print("\n", out.to_string(index=False))
    print("\nCheck: does api_name match 'expected' for every code?")


if __name__ == "__main__":
    main()
