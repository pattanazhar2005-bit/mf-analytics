"""Day 1 - data ingestion, profiling, anomaly detection and AMFI validation.

Run from the project root:  python data_ingestion.py
Outputs go to reports/ (anomalies.csv, nav_coverage_by_fund.csv, data_quality_summary.md).
"""
import glob
import logging
import os
import re
import sys

import pandas as pd

RAW_DIR, REPORT_DIR = "data/raw", "reports"

# If auto-detection picks the wrong file, type the exact file name (without .csv) here.
FUND_MASTER_FILE = None   # e.g. "fund_master"
NAV_FILE = None           # e.g. "nav_history"

os.makedirs(REPORT_DIR, exist_ok=True)
logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
log = logging.getLogger("ingest")


def load_all():
    """Load every CSV in data/raw (non-recursive, so data/raw/live is ignored)."""
    dfs = {}
    for path in sorted(glob.glob(os.path.join(RAW_DIR, "*.csv"))):
        name = os.path.splitext(os.path.basename(path))[0]
        try:
            dfs[name] = pd.read_csv(path)
        except UnicodeDecodeError:
            dfs[name] = pd.read_csv(path, encoding="latin-1")
    if not dfs:
        sys.exit(f"No CSV files found in {RAW_DIR}/ - copy the 10 provided CSVs there first.")
    log.info("Loaded %d CSV files: %s", len(dfs), list(dfs))
    return dfs


def profile(name, df):
    print(f"\n{'=' * 70}\n{name}\n{'=' * 70}")
    print("shape:", df.shape)
    print(df.dtypes)
    print(df.head())


def find_anomalies(name, df):
    """Return a list of issue dicts for one dataframe."""
    out = []

    def add(col, issue, n, sev):
        if n:
            out.append({"file": name, "column": col, "issue": issue,
                        "count": int(n), "severity": sev})

    add("(all)", "duplicate rows", df.duplicated().sum(), "medium")
    for col in df.columns:
        s = df[col]
        nulls = s.isnull().sum()
        add(col, "null values", nulls, "high" if nulls / max(len(df), 1) > 0.05 else "low")
        if s.dtype == "object":
            t = s.dropna().astype(str)
            add(col, "whitespace padding", (t != t.str.strip()).sum(), "low")
            if len(t) and pd.to_numeric(t, errors="coerce").notna().mean() > 0.9:
                add(col, "numbers stored as text", len(t), "medium")
            if "date" in col.lower():
                d = pd.to_datetime(t, errors="coerce")
                add(col, "unparseable dates", d.isna().sum(), "high")
                add(col, "future dates", (d > pd.Timestamp.now()).sum(), "high")
        elif pd.api.types.is_numeric_dtype(s):
            if any(k in col.lower() for k in ("nav", "aum", "amount", "units", "price")):
                add(col, "zero/negative values", (s <= 0).sum(), "high")
            q1, q3 = s.quantile([0.25, 0.75])
            iqr = q3 - q1
            if iqr > 0:
                add(col, "extreme outliers (review, may be genuine)",
                    ((s < q1 - 3 * iqr) | (s > q3 + 3 * iqr)).sum(), "info")
    return out


def pick(dfs, *keys):
    for n in dfs:
        if all(k in n.lower() for k in keys):
            return n
    sys.exit(f"Could not auto-detect a file containing {keys}.\n"
             f"Files found: {list(dfs)}\n"
             f"Set FUND_MASTER_FILE / NAV_FILE at the top of data_ingestion.py.")


def code_col(df):
    for key in ("amfi", "scheme_code", "code"):
        for c in df.columns:
            if key in c.lower():
                return c
    sys.exit(f"No code column found in {list(df.columns)}")


def norm(s):
    """Normalise codes to clean strings so 119551, '119551 ' and 119551.0 all match."""
    return s.dropna().astype(str).str.strip().str.replace(r"\.0$", "", regex=True)


def main():
    dfs = load_all()

    # ---- 1. profile every dataset + collect anomalies ----
    issues = []
    for n, d in dfs.items():
        profile(n, d)
        issues += find_anomalies(n, d)
    anomalies = pd.DataFrame(issues)
    anomalies.to_csv(f"{REPORT_DIR}/anomalies.csv", index=False)
    print("\nANOMALIES\n", anomalies.to_string(index=False) if len(anomalies) else "none found")

    # ---- 2. fund master exploration ----
    fm_name = FUND_MASTER_FILE or pick(dfs, "fund", "master")
    if NAV_FILE:
        nav_name = NAV_FILE
    else:
        try:
            nav_name = pick(dfs, "nav", "hist")
        except SystemExit:
            nav_name = pick(dfs, "nav")
    fm, nav = dfs[fm_name], dfs[nav_name]
    log.info("fund master = %s | nav history = %s", fm_name, nav_name)
    for col in fm.columns:
        if re.search(r"house|amc|categor|risk", col, re.I):
            vals = sorted(map(str, fm[col].dropna().unique()))
            print(f"\n{col}: {len(vals)} unique\n{vals}")

    # ---- 3. AMFI code structure + validation ----
    fc, nc = code_col(fm), code_col(nav)
    fcodes, ncodes = norm(fm[fc]), norm(nav[nc])
    print("\nAMFI code length distribution:\n", fcodes.str.len().value_counts())
    numeric_codes = pd.to_numeric(fcodes, errors="coerce")
    print("min/max code:", numeric_codes.min(), numeric_codes.max())
    missing = sorted(set(fcodes) - set(ncodes))   # in master, no NAV data
    orphan = sorted(set(ncodes) - set(fcodes))    # NAV data, not in master
    dup_master = int(fcodes.duplicated().sum())
    print(f"\nmaster codes: {fcodes.nunique()} | missing from nav: {len(missing)} "
          f"| orphan in nav: {len(orphan)} | duplicate master codes: {dup_master}")

    date_cols = [c for c in nav.columns if "date" in c.lower()]
    if date_cols:
        tmp = nav.assign(
            code=nav[nc].astype(str).str.strip().str.replace(r"\.0$", "", regex=True),
            d=pd.to_datetime(nav[date_cols[0]], errors="coerce"))
        cov = tmp.groupby("code")["d"].agg(first_date="min", last_date="max", rows="count").reset_index()
        cov.to_csv(f"{REPORT_DIR}/nav_coverage_by_fund.csv", index=False)

    # ---- 4. data quality summary ----
    with open(f"{REPORT_DIR}/data_quality_summary.md", "w", encoding="utf-8") as f:
        f.write("# Data Quality Summary - Day 1\n\n## 1. Dataset inventory\n\n")
        f.write("| File | Rows | Cols | Nulls | Duplicates |\n|---|---|---|---|---|\n")
        for n, d in dfs.items():
            f.write(f"| {n} | {len(d)} | {d.shape[1]} | "
                    f"{int(d.isnull().sum().sum())} | {int(d.duplicated().sum())} |\n")
        f.write("\n## 2. AMFI code validation\n\n")
        f.write(f"- Codes in fund master: {fcodes.nunique()}\n")
        f.write(f"- Missing from nav history: {len(missing)} {missing[:20]}\n")
        f.write(f"- Orphan codes in nav history: {len(orphan)} {orphan[:20]}\n")
        f.write(f"- Duplicate codes in master: {dup_master}\n")
        verdict = ("PASS - every master code exists in nav history" if not missing
                   else "FAIL - see missing list above")
        f.write(f"- Result: {verdict}\n")
        f.write("\n## 3. Anomalies (full list in anomalies.csv)\n\n```\n")
        f.write(anomalies.to_string(index=False) if len(anomalies) else "None found")
        f.write("\n```\n\n## 4. My observations\n\nTODO: write 4-6 bullets in your own words.\n")
    log.info("Reports written to %s/", REPORT_DIR)


if __name__ == "__main__":
    main()
