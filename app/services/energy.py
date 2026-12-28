"""Energy and cost calculations."""
import math

DAYS_PER_MONTH = 30
DEFAULT_TARIFF = 8.0  # rupees per kWh; change it on the Appliances page


def parse_number(text, low, high):
    """Return the number if it is between low and high, otherwise None."""
    try:
        value = float(text)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) and low <= value <= high else None


def daily_kwh(power_watts, hours_per_day):
    return power_watts * hours_per_day / 1000


def summarize(appliances, tariff):
    """Appliance-wise and total monthly energy and cost, biggest user first."""
    rows = []
    for item in appliances:
        monthly = daily_kwh(item.power_watts, item.hours_per_day) * DAYS_PER_MONTH
        rows.append({"appliance": item, "monthly_kwh": monthly, "monthly_cost": monthly * tariff})
    rows.sort(key=lambda row: row["monthly_kwh"], reverse=True)
    total = sum(row["monthly_kwh"] for row in rows)
    return {"rows": rows, "daily_kwh": total / DAYS_PER_MONTH, "weekly_kwh": total / DAYS_PER_MONTH * 7,
            "monthly_kwh": total, "monthly_cost": total * tariff}