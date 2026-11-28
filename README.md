# Smart AQI Monitoring System and Trend Prediction

**Phase 1 (7th semester):** historical air-quality data preparation, monitoring dashboard and exploratory analytics.  
**Phase 2 (8th semester):** extend this same project with ML-based AQI trend prediction.

> This package is configured to run from the included real `city_day.csv` dataset. The current dashboard is historical, not a live sensor feed. Do not describe it as real-time sensor monitoring unless physical sensors/API ingestion are added.

## Included project structure

```text
Smart_AQI_Monitoring_System/
├── app.py                         # Streamlit dashboard
├── pipeline.py                    # Cleaning + data quality report generator
├── requirements.txt               # Python dependencies
├── run_windows.bat                # Windows one-click launcher
├── run_mac_linux.command          # macOS/Linux launcher
├── data/
│   ├── raw/city_day.csv            # Original downloaded dataset (preserved)
│   └── processed/cleaned_city_day.csv
└── reports/
    ├── data_quality_summary.json
    ├── missing_values_report.csv
    └── city_summary.csv
```

## Run on Windows

1. Install Python 3.10 or newer from https://www.python.org/downloads/ (enable **Add Python to PATH**).
2. Extract this ZIP.
3. Open the extracted folder and double-click `run_windows.bat`.
4. Wait for setup. Streamlit opens the dashboard in your browser. If it does not, open the URL printed in the terminal (usually `http://localhost:8501`).

Manual commands (from this folder):

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python pipeline.py
streamlit run app.py
```

## Run on macOS / Linux

1. Install Python 3.10 or newer.
2. Extract the ZIP and open Terminal in the extracted folder.
3. Run:

```bash
chmod +x run_mac_linux.command
./run_mac_linux.command
```

Manual commands:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python pipeline.py
streamlit run app.py
```

The first run needs an internet connection to install Python packages. After dependencies are installed, the dataset and dashboard run locally.

## Data source and fields

The included file is the city-day air-quality dataset commonly distributed as `city_day.csv`, compiled from CPCB data. It contains city, date, pollutant measurements (PM2.5, PM10, NO, NO2, NOx, NH3, CO, SO2, O3, Benzene, Toluene, Xylene), AQI and AQI category. The file bundled here has 29,531 rows and 16 source columns, 26 cities, with dates from 2015-01-01 to 2020-07-01. Verify the upstream dataset attribution/licence requirements before public redistribution.

## Cleaning methodology

- Original source file is preserved unchanged in `data/raw/`.
- Date is parsed; numeric pollutant/AQI fields are converted to numeric.
- Negative numeric readings, if present, are converted to missing values rather than guessed.
- Duplicate city-date rows are removed (keeping the first occurrence).
- Missing pollutant and AQI measurements are **not** blanket-imputed. This avoids inventing observations and keeps the missingness visible in the dashboard.
- AQI values above 500 are retained but flagged as `AQI above 500 - review`; they are excluded from AQI charts by default. Users can include them using the sidebar toggle.
- Missing AQI category is derived only when AQI is within 0–500, using these bands: Good 0–50; Satisfactory 51–100; Moderate 101–200; Poor 201–300; Very Poor 301–400; Severe 401–500.
- The pipeline writes `cleaned_city_day.csv` and audit reports under `reports/`.

## Dashboard features

- City and date filters
- KPI cards: selected records, cities, average AQI and available AQI records
- Daily AQI trend and city-wise AQI comparison
- Pollutant trend selector and average pollutant comparison
- AQI category distribution
- Missing-value profile and cleaning notes
- Filtered data preview and CSV export

## Project scope / next semester

**Phase 1:** dataset acquisition, quality audit, transparent preprocessing, historical analysis and dashboard.  
**Phase 2:** add time-aware train/test split, baseline forecasting models, evaluation (MAE/RMSE), and an AQI trend prediction section. Do not train a prediction model on randomly shuffled time-series rows; preserve chronology to avoid leakage.
