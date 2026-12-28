"""Train and compare forecasting models using a chronological split."""
import json

import joblib
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from .features import FEATURES, make_features
from .preprocess import OUT_DIR, ROOT

MODEL_DIR = ROOT / "ml" / "saved_models"


def scores(actual, predicted):
    return {"MAE": round(float(mean_absolute_error(actual, predicted)), 4),
            "RMSE": round(float(mean_squared_error(actual, predicted) ** 0.5), 4),
            "R2": round(float(r2_score(actual, predicted)), 4)}


def train(series):
    data = make_features(series.asfreq("h")).dropna()
    # Oldest 70% train, next 10% choose the model, newest 20% final test. No shuffling.
    a, b = int(len(data) * 0.7), int(len(data) * 0.8)
    fit, valid, test = data.iloc[:a], data.iloc[a:b], data.iloc[b:]
    models = {
        "random_forest": RandomForestRegressor(n_estimators=100, max_depth=14, min_samples_leaf=20,
                                               random_state=42, n_jobs=-1),
        "gradient_boosting": GradientBoostingRegressor(n_estimators=200, learning_rate=0.05,
                                                       max_depth=3, random_state=42),
    }
    report = {"baseline_last_week": {"test": scores(test.energy_kwh, test.lag_168)}}
    for name, model in models.items():
        model.fit(fit[FEATURES], fit.energy_kwh)
        report[name] = {"validation": scores(valid.energy_kwh, model.predict(valid[FEATURES]))}
    best = min(models, key=lambda name: report[name]["validation"]["RMSE"])
    for name, model in models.items():
        model.fit(data.iloc[:b][FEATURES], data.iloc[:b].energy_kwh)
        report[name]["test"] = scores(test.energy_kwh, model.predict(test[FEATURES]))
    report["selected"] = best
    return models[best], report


def main():
    path = OUT_DIR / "hourly.csv"
    if not path.exists():
        raise SystemExit("Run `python -m ml.preprocess` first.")
    series = pd.read_csv(path, index_col="timestamp", parse_dates=True)["energy_kwh"]
    model, report = train(series)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "name": report["selected"]}, MODEL_DIR / "energy_model.joblib", compress=3)
    (MODEL_DIR / "metrics.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()