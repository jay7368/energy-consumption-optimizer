"""Clean the UCI household power dataset and convert it to hourly and daily kWh."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # draw to files, no window needed
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_FILE = ROOT / "data" / "raw" / "household_power_consumption.txt"
OUT_DIR = ROOT / "data" / "processed"


def load_raw(path):
    """The file is ; separated and marks missing values with ?"""
    frame = pd.read_csv(path, sep=";", na_values=["?"], usecols=["Date", "Time", "Global_active_power"])
    frame["timestamp"] = pd.to_datetime(frame["Date"] + " " + frame["Time"], format="%d/%m/%Y %H:%M:%S")
    return frame.set_index("timestamp")["Global_active_power"]


def clean(series):
    """Remove duplicate times, restore missing minutes and fill small gaps."""
    series = series[~series.index.duplicated()].sort_index()
    series = series.where(series >= 0).asfreq("min")
    # Fills at most 10 minutes of any gap; the rest stays missing.
    return series.interpolate(limit=10, limit_area="inside")


def to_hourly(series):
    """Average kW over one hour equals kWh. Hours with under 45 readings are dropped."""
    groups = series.resample("h")
    return groups.mean()[groups.count() >= 45].rename("energy_kwh")


def to_daily(hourly):
    """Keep only days that have all 24 hours, so totals are comparable."""
    groups = hourly.resample("D")
    return groups.sum()[groups.count() == 24]


def main():
    if not RAW_FILE.exists():
        raise SystemExit(f"Dataset not found: {RAW_FILE}")
    raw = load_raw(RAW_FILE)
    hourly = to_hourly(clean(raw))
    daily = to_daily(hourly)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    hourly.to_csv(OUT_DIR / "hourly.csv")
    daily.to_csv(OUT_DIR / "daily.csv")

    print(f"Raw rows: {len(raw):,}  missing: {raw.isna().sum():,}  duplicate times: {raw.index.duplicated().sum():,}")
    print(f"Hourly rows: {len(hourly):,}  complete days: {len(daily):,}")
    print(daily.describe().round(2))

    charts = [("by_hour", hourly.groupby(hourly.index.hour).mean(), "Hour of day"),
              ("by_weekday", daily.groupby(daily.index.day_of_week).mean(), "Weekday (0 = Monday)"),
              ("by_month", daily.groupby(daily.index.month).mean(), "Month")]
    for name, values, label in charts:
        axes = values.plot(kind="bar", color="#12343b", figsize=(8, 4))
        axes.set(xlabel=label, ylabel="Average kWh")
        plt.tight_layout()
        plt.savefig(OUT_DIR / f"{name}.png")
        plt.close()
    print(f"Saved CSV files and charts to {OUT_DIR}")


if __name__ == "__main__":
    main()