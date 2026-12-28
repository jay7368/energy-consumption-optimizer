"""Features shared by training and prediction.

Every input is at least 24 hours old, so the model can forecast a full day ahead.
"""
import pandas as pd

FEATURES = ["hour", "weekday", "month", "lag_24", "lag_48", "lag_168", "mean_day"]


def make_features(series):
    """series: hourly kWh indexed by time, with NaN where data is missing."""
    frame = pd.DataFrame({"energy_kwh": series})
    frame["hour"] = frame.index.hour
    frame["weekday"] = frame.index.day_of_week
    frame["month"] = frame.index.month
    for lag in (24, 48, 168):
        frame[f"lag_{lag}"] = series.shift(lag)
    frame["mean_day"] = series.shift(24).rolling(24, min_periods=12).mean()
    return frame


def forecast_next_day(model, series):
    """Predict the 24 hours after the last reading."""
    series = series.sort_index().asfreq("h")
    future = pd.date_range(series.index[-1] + pd.Timedelta(hours=1), periods=24, freq="h")
    frame = make_features(series.reindex(series.index.append(future))).loc[future, FEATURES]
    # Fill a few missing inputs with the recent average.
    frame = frame.fillna({name: series.tail(168).mean() for name in FEATURES[3:]})
    return pd.Series(model.predict(frame).clip(min=0), index=future)