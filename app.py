"""Streamlit dashboard for Smart AQI Monitoring System (historical dataset phase)."""
from pathlib import Path
import subprocess
import sys
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parent
CLEAN = ROOT / "data" / "processed" / "cleaned_city_day.csv"
RAW = ROOT / "data" / "raw" / "city_day.csv"
POLLUTANTS = ["PM2.5", "PM10", "NO", "NO2", "NOx", "NH3", "CO", "SO2", "O3", "Benzene", "Toluene", "Xylene"]

st.set_page_config(page_title="Smart AQI Monitoring System", page_icon="🌍", layout="wide")
st.markdown("""<style>
.block-container {padding-top: 1.5rem; padding-bottom: 2rem;}
[data-testid="stMetric"] {background: rgba(128,128,128,.08); padding: 14px; border-radius: 12px;}
.small-note {font-size: .88rem; opacity: .8;}
</style>""", unsafe_allow_html=True)

@st.cache_data

def load_data():
    if not CLEAN.exists():
        if not RAW.exists():
            st.error("Raw dataset missing. Place city_day.csv inside data/raw/.")
            st.stop()
        subprocess.run([sys.executable, str(ROOT / "pipeline.py")], check=True)
    d = pd.read_csv(CLEAN, parse_dates=["Date"])
    return d

try:
    data = load_data()
except Exception as exc:
    st.error(f"Could not load project data: {exc}")
    st.stop()

st.title("🌍 Smart AQI Monitoring System")
st.caption("Historical air-quality monitoring and exploratory analytics | Project Phase 1")
st.info("This dashboard uses the included historical city-level dataset (2015–2020). It is not a live sensor feed. ML-based trend prediction is planned as the Phase 2 extension.")

with st.sidebar:
    st.header("Dashboard Filters")
    cities = sorted(data["City"].dropna().unique().tolist())
    selected_cities = st.multiselect("Select cities", cities, default=cities[:min(5, len(cities))])
    min_date = data["Date"].min().date()
    max_date = data["Date"].max().date()
    date_range = st.date_input("Date range", value=(min_date, max_date), min_value=min_date, max_value=max_date)
    pollutant = st.selectbox("Pollutant for trend", POLLUTANTS, index=0)
    include_flagged = st.checkbox("Include AQI values above 500 in AQI charts", value=False)

if not selected_cities:
    st.warning("Please select at least one city from the sidebar.")
    st.stop()
if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date = end_date = date_range

f = data[data["City"].isin(selected_cities) & data["Date"].between(pd.Timestamp(start_date), pd.Timestamp(end_date))].copy()
if f.empty:
    st.warning("No records match the selected filters.")
    st.stop()

valid_aqi = f["AQI"].notna() & (f["AQI"] >= 0)
if not include_flagged:
    valid_aqi &= f["AQI"] <= 500
aq = f.loc[valid_aqi].copy()

k1, k2, k3, k4 = st.columns(4)
k1.metric("Records in selection", f"{len(f):,}")
k2.metric("Cities selected", f["City"].nunique())
k3.metric("Average AQI", "—" if aq.empty else f"{aq['AQI'].mean():.1f}")
k4.metric("AQI records available", f"{len(aq):,}")

st.subheader("AQI overview")
left, right = st.columns(2)
with left:
    daily = aq.groupby("Date", as_index=False)["AQI"].mean()
    fig = px.line(daily, x="Date", y="AQI", markers=False, title="Average daily AQI across selected cities")
    fig.update_layout(height=360, yaxis_title="AQI", xaxis_title="Date")
    st.plotly_chart(fig, use_container_width=True)
with right:
    city_aqi = aq.groupby("City", as_index=False)["AQI"].mean().sort_values("AQI", ascending=False)
    fig = px.bar(city_aqi, x="City", y="AQI", color="AQI", title="Average AQI by city")
    fig.update_layout(height=360, xaxis_title="City", yaxis_title="Average AQI")
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Pollutant monitoring")
col1, col2 = st.columns(2)
with col1:
    pol = f.groupby("Date", as_index=False)[pollutant].mean()
    fig = px.line(pol, x="Date", y=pollutant, title=f"Daily average {pollutant}")
    fig.update_layout(height=350, xaxis_title="Date", yaxis_title=pollutant)
    st.plotly_chart(fig, use_container_width=True)
with col2:
    means = f[POLLUTANTS].mean(numeric_only=True).dropna().sort_values(ascending=False).rename_axis("Pollutant").reset_index(name="Mean concentration")
    fig = px.bar(means, x="Pollutant", y="Mean concentration", title="Average pollutant levels (selected records)")
    fig.update_layout(height=350, xaxis_title="Pollutant", yaxis_title="Mean concentration")
    st.plotly_chart(fig, use_container_width=True)

st.subheader("AQI category distribution")
cat = aq["AQI_Bucket"].value_counts(dropna=False).rename_axis("AQI category").reset_index(name="Records")
if not cat.empty:
    fig = px.pie(cat, names="AQI category", values="Records", hole=.42, title="Distribution of AQI categories")
    st.plotly_chart(fig, use_container_width=True)
else:
    st.caption("No AQI category records are available for this selection.")

with st.expander("Data quality and methodology"):
    missing = f.isna().sum().rename("Missing values").reset_index().rename(columns={"index": "Column"})
    missing["Missing %"] = (missing["Missing values"] / len(f) * 100).round(2)
    st.write("Missing-value profile for the current selection")
    st.dataframe(missing, use_container_width=True, hide_index=True)
    st.write("AQI values above 500 are flagged in the cleaned dataset and excluded from AQI charts by default. Toggle the sidebar option to include them. Numeric pollutant values are not statistically imputed; missing observations remain missing.")
    st.write("AQI category labels missing in source data are derived only where a valid 0–500 AQI value exists, using the standard six AQI bands documented in the project README.")

st.subheader("Filtered data")
st.dataframe(f.sort_values(["Date", "City"], ascending=[False, True]), use_container_width=True, height=320)
csv = f.to_csv(index=False).encode("utf-8")
st.download_button("⬇️ Download filtered data (CSV)", data=csv, file_name="filtered_aqi_data.csv", mime="text/csv")

st.caption("Academic project note: The dashboard provides historical monitoring and descriptive analytics. It does not claim real-time monitoring or prediction in this phase.")
