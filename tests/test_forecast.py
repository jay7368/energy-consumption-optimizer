from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from app.services.timeutil import naive_utc
from ml.features import FEATURES, forecast_next_day, make_features
from ml.train import train


def sample():
    index = pd.date_range("2020-01-01", periods=24 * 60, freq="h")
    return pd.Series(1 + np.sin(index.hour / 24 * 2 * np.pi) * 0.5, index=index)


def test_features_only_use_the_past():
    frame = make_features(pd.Series(range(400), index=pd.date_range("2020-01-01", periods=400, freq="h")))
    assert frame.lag_24.iloc[200] == 176 and frame.mean_day.iloc[200] < 177


def test_training_and_forecast():
    model, report = train(sample())
    assert report["selected"] in ("random_forest", "gradient_boosting")
    assert report[report["selected"]]["test"]["MAE"] < 0.1
    result = forecast_next_day(model, sample())
    assert len(result) == 24 and result.index[0] > sample().index[-1]


def test_local_times_are_converted_to_utc():
    ist = timezone(timedelta(hours=5, minutes=30))
    assert naive_utc(datetime(2026, 1, 1, 5, 30, tzinfo=ist)) == datetime(2026, 1, 1, 0, 0)