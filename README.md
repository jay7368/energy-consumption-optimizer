# Energy Consumption Optimizer

Web app to monitor electricity use, predict consumption, detect wastage and estimate bills.

Status: Phase 1 of 13 (setup). Live URL: _not deployed yet_

## Run locally (Windows PowerShell)

    py -3.12 -m venv venv
    .\venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    Copy-Item .env.example .env
    python run.py

Open http://127.0.0.1:5000. Run tests with `pytest`.
