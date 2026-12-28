"""Unusually high hourly usage, found with Isolation Forest."""
import pandas as pd
from sklearn.ensemble import IsolationForest


def find_anomalies(series):
    """series: hourly kWh indexed by time. Returns the unusual high-usage hours."""
    frame = pd.DataFrame({"energy_kwh": series}).dropna()
    frame["hour"] = frame.index.hour
    frame["typical"] = frame.groupby("hour").energy_kwh.transform("median")
    frame["excess"] = frame.energy_kwh - frame.typical
    model = IsolationForest(contamination=0.02, random_state=42)
    unusual = model.fit_predict(frame[["energy_kwh", "excess"]]) == -1
    # Unusually LOW use is not wastage, so keep only hours above normal.
    return frame[unusual & (frame.excess > 0)]