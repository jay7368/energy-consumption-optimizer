# Dataset
UCI "Individual Household Electric Power Consumption": one home in France, one reading per minute, December 2006 to November 2010.
Source: https://archive.ics.uci.edu/dataset/235/individual+household+electric+power+consumption (CC BY 4.0).
2,075,259 raw rows, 25,979 missing values, no duplicate times. Cleaning fills up to 10 minutes of a gap, keeps hours with at least 45 readings (34,153 hours) and complete days (1,413).

# Forecasting
Target: hourly kWh. Inputs: hour, weekday, month, use 24, 48 and 168 hours earlier, and the previous day's average, so nothing newer than 24 hours is used.
Split by time: 70% train, 10% model selection, 20% test. Scores are in `ml/saved_models/metrics.json`.

# Anomalies
Isolation Forest on hourly use and its excess over the typical value for that hour, refitted on the last 90 days, keeping high values only. It flags about 2% by design and has no labelled accuracy.

# Recommendations
Rules based on appliance names, ratings, night and evening use. Savings are estimates.

# Carbon
0.675 kg CO2 per kWh (CEA CO2 Baseline Database v22.0, FY 2025-26).
