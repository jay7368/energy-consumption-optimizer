# Energy Consumption Optimizer

A Flask web app that monitors electricity use, forecasts it, flags unusual usage, estimates bills and suggests savings.

**Live:** https://energy-consumption-optimizer-6du1.onrender.com (free hosting: the first visit after a break is slow)

## Features
- Login with hashed passwords and private per-user data
- Appliance-wise energy and cost, configurable flat tariff
- Live monitoring over Socket.IO with a sensor simulator and REST API
- Historical dataset import, 24-hour forecast, anomaly detection
- Recommendations, CO2 estimate, efficiency score, bill comparison

## Technology
Python 3.12, Flask, SQLAlchemy, PostgreSQL (Neon online), scikit-learn, pandas, Bootstrap 5, Chart.js, Gunicorn, Render, pytest

## Run locally (Windows PowerShell)

    py -3.12 -m venv venv
    .\venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    Copy-Item .env.example .env     # then fill in the values
    flask --app run db upgrade
    python run.py

Tests: `pytest -q`

## Environment variables
| Name | Purpose |
|---|---|
| `APP_ENV` | `development` or `production` |
| `SECRET_KEY` | Long random string |
| `DATABASE_URL` | PostgreSQL connection string |

## Documentation
[Setup and deployment](docs/GUIDE.md), [Architecture and database](docs/ARCHITECTURE.md), [ML and dataset](docs/ML_AND_DATA.md), [Screenshots](docs/SCREENSHOTS.md)
