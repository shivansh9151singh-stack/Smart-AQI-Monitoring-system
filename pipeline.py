"""Prepare the CPCB-derived city-day air-quality dataset and generate audit reports."""
from pathlib import Path
import json
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw" / "city_day.csv"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
NUMERIC = ["PM2.5", "PM10", "NO", "NO2", "NOx", "NH3", "CO", "SO2", "O3", "Benzene", "Toluene", "Xylene", "AQI"]
POLLUTANTS = [c for c in NUMERIC if c != "AQI"]


def main():
    if not RAW.exists():
        raise FileNotFoundError(f"Raw dataset not found: {RAW}")
    PROCESSED.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)

    raw = pd.read_csv(RAW)
    raw_rows = len(raw)
    raw_columns = list(raw.columns)
    df = raw.copy()
    df.columns = [str(c).strip() for c in df.columns]

    required = {"City", "Date", *NUMERIC, "AQI_Bucket"}
    missing_columns = sorted(required - set(df.columns))
    if missing_columns:
        raise ValueError(f"Dataset is missing required columns: {missing_columns}")

    df["City"] = df["City"].astype("string").str.strip()
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    for col in NUMERIC:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        # Negative concentrations/index values are not physically meaningful in this dataset.
        df.loc[df[col] < 0, col] = np.nan

    invalid_dates = int(df["Date"].isna().sum())
    before_dedup = len(df)
    df = df.drop_duplicates(subset=["City", "Date"], keep="first").copy()
    duplicates_removed = before_dedup - len(df)

    # Standardize known AQI bucket spellings; do not overwrite non-empty source labels.
    df["AQI_Bucket"] = df["AQI_Bucket"].astype("string").str.strip()
    df["AQI_Bucket"] = df["AQI_Bucket"].replace({"VeryPoor": "Very Poor", "nan": pd.NA, "": pd.NA})
    valid_aqi = df["AQI"].between(0, 500, inclusive="both")
    df["AQI_Flag"] = np.select(
        [df["AQI"].isna(), df["AQI"] > 500, df["AQI"] < 0],
        ["Missing AQI", "AQI above 500 - review", "Negative AQI - invalid"],
        default="Within 0-500 range",
    )

    # Fill only missing category labels where a valid AQI value exists.
    # CPCB-style bands: Good 0-50, Satisfactory 51-100, Moderate 101-200,
    # Poor 201-300, Very Poor 301-400, Severe 401-500.
    bins = [-0.001, 50, 100, 200, 300, 400, 500]
    labels = ["Good", "Satisfactory", "Moderate", "Poor", "Very Poor", "Severe"]
    derived = pd.cut(df["AQI"], bins=bins, labels=labels, include_lowest=True).astype("string")
    missing_bucket = df["AQI_Bucket"].isna() & valid_aqi
    df.loc[missing_bucket, "AQI_Bucket"] = derived[missing_bucket]
    df["Date"] = df["Date"].dt.strftime("%Y-%m-%d")

    out = PROCESSED / "cleaned_city_day.csv"
    df.to_csv(out, index=False)

    missing = df.isna().sum().astype(int)
    missing_pct = (missing / max(len(df), 1) * 100).round(2)
    quality = pd.DataFrame({"column": missing.index, "missing_count": missing.values, "missing_percent": missing_pct.values})
    quality.to_csv(REPORTS / "missing_values_report.csv", index=False)

    city_summary = df.groupby("City", dropna=False).agg(
        records=("Date", "count"),
        mean_aqi=("AQI", "mean"),
        median_aqi=("AQI", "median"),
        valid_aqi_records=("AQI_Flag", lambda s: int((s == "Within 0-500 range").sum())),
        aqi_over_500=("AQI_Flag", lambda s: int((s == "AQI above 500 - review").sum())),
    ).reset_index()
    city_summary.to_csv(REPORTS / "city_summary.csv", index=False)

    numeric_negative = {c: int((pd.to_numeric(raw[c], errors="coerce") < 0).sum()) for c in NUMERIC}
    summary = {
        "source_file": "data/raw/city_day.csv",
        "raw_rows": int(raw_rows),
        "cleaned_rows": int(len(df)),
        "columns": int(len(raw_columns)),
        "cities": int(df["City"].nunique()),
        "date_min": str(df["Date"].min()),
        "date_max": str(df["Date"].max()),
        "duplicate_city_date_rows_removed": int(duplicates_removed),
        "invalid_dates": invalid_dates,
        "aqi_missing": int(df["AQI"].isna().sum()),
        "aqi_above_500_flagged_not_deleted": int((df["AQI"] > 500).sum()),
        "negative_numeric_values_replaced_with_missing": numeric_negative,
        "imputation_policy": "No pollutant or AQI numeric values imputed. Missing values are retained. Missing AQI_Bucket is derived only when AQI is within 0-500.",
    }
    (REPORTS / "data_quality_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Pipeline complete: {len(df):,} rows, {df['City'].nunique()} cities")
    print(f"Cleaned data: {out}")
    print(f"Reports: {REPORTS}")

if __name__ == "__main__":
    main()
