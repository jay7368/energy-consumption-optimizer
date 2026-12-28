"""Rule-based energy-saving advice. Savings are rough estimates, not measurements."""
import re

from .energy import DAYS_PER_MONTH, daily_kwh

CO2_KG_PER_KWH = 0.675  # CEA CO2 Baseline Database v22.0, India grid, FY 2025-26


def appliance_tip(item):
    """Return (message, estimated kWh saved per month)."""
    name, watts, hours = item.name.lower(), item.power_watts, item.hours_per_day
    monthly = daily_kwh(watts, hours) * DAYS_PER_MONTH
    if re.search(r"\b(ac|a/c|air ?conditioner)\b", name):
        return f"{item.name}: set it 1°C warmer (about 6% less energy).", monthly * 0.06
    if re.search(r"\b(geyser|water heater)\b", name):
        saved = daily_kwh(watts, min(hours, 0.5)) * DAYS_PER_MONTH
        return f"{item.name}: run it up to 30 minutes less each day.", saved
    if re.search(r"\bfan\b", name) and watts > 50:
        saved = daily_kwh(watts - 35, hours) * DAYS_PER_MONTH
        return f"{item.name}: consider a 35 W BLDC fan.", saved
    if re.search(r"\b(bulb|lamp|light|tube ?light)\b", name) and watts > 20:
        saved = daily_kwh(watts - 9, hours) * DAYS_PER_MONTH
        return f"{item.name}: if it isn't LED, switch to a 9 W LED of similar brightness.", saved
    if re.search(r"\b(fridge|refrigerator)\b", name):
        return f"{item.name}: check the door seal and leave space behind it for air.", None
    if hours >= 2:
        saved = daily_kwh(watts, 1) * DAYS_PER_MONTH
        return f"{item.name}: try using it one hour less each day.", saved
    return None


def usage_tips(series, anomaly_count):
    """Advice from hourly history (the newest 90 days)."""
    tips = []
    night = series[series.index.hour < 5].median()
    if night > 0.2:
        tips.append((f"Night-time use is about {night:.2f} kWh per hour. Switch off standby devices; "
                     "the estimate assumes a 10% cut from midnight to 5 am.", night * 0.1 * 5 * DAYS_PER_MONTH))
    evening = series[series.index.hour.isin(range(18, 22))].mean()
    if evening > series.mean() * 1.3:
        tips.append(("Evening use (6-10 pm) is well above average. Run heavy appliances at other times.", None))
    if anomaly_count:
        tips.append((f"{anomaly_count} unusually high hours were found. Check what was running then.", None))
    return tips