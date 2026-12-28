"""Dashboard figures calculated from hourly historical readings."""
import pandas as pd


def efficiency_score(series):
    """Our own 0-100 guide (not an official rating). Returns (score, reasons)."""
    cutoff = series.index.max() - pd.Timedelta(days=30)
    recent, earlier = series[series.index > cutoff], series[series.index <= cutoff]
    average = recent.mean()
    increase = (average / earlier.mean() - 1) * 100 if len(earlier) else 0
    night = recent[recent.index.hour < 5].mean() / average
    evening = recent[recent.index.hour.isin(range(18, 22))].mean() / average
    penalties = {
        "Higher use than before": min(40, max(0, increase)),
        "Night-time use": min(30, max(0, (night - 0.3) * 50)),
        "Evening peak": min(30, max(0, (evening - 1.3) * 50)),
    }
    # A missing value (no night or evening readings) counts as no penalty.
    penalties = {name: 0 if pd.isna(points) else round(points) for name, points in penalties.items()}
    return 100 - sum(penalties.values()), penalties


def totals(series, rule, count):
    """Total kWh per day, week or month, with how many hours each total covers."""
    groups = series.resample(rule)
    frame = pd.DataFrame({"kwh": groups.sum(), "hours": groups.count()})
    return frame[frame.hours > 0].tail(count)


def build_dashboard(series, tariff):
    daily = totals(series, "D", 30)
    weekly = totals(series, "W", 12)
    monthly = totals(series, "MS", 13)
    bills = []
    previous = None
    for start, row in monthly.iterrows():
        days = row.hours / 24
        per_day = row.kwh / days  # compare per day, so incomplete months are fair
        bills.append({"month": start.strftime("%b %Y"), "kwh": row.kwh, "days": days,
                      "bill": row.kwh * tariff,
                      "partial": row.hours < start.days_in_month * 24 * 0.95,
                      "change": None if previous is None else (per_day / previous - 1) * 100})
        previous = per_day
    score, penalties = efficiency_score(series)
    chart = lambda frame, fmt: {"labels": [t.strftime(fmt) for t in frame.index],
                                "values": [round(float(v), 2) for v in frame.kwh]}
    return {"score": score, "penalties": penalties, "bills": bills[::-1],
            "charts": {"daily": chart(daily, "%d %b"), "weekly": chart(weekly, "%d %b"),
                       "monthly": chart(monthly, "%b %Y")},
            "last_date": series.index.max().strftime("%d %b %Y")}