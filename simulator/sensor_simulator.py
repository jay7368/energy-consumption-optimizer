"""Pretends to be a smart meter and sends readings to the Flask API."""
import argparse
import json
import os
import random
import time
import urllib.error
import urllib.request
from datetime import datetime

# Typical household load in watts for each hour of the day.
PROFILE = [250, 220, 200, 200, 220, 350, 900, 1300, 1000, 600, 500, 550,
           700, 650, 500, 500, 600, 900, 1500, 1900, 2000, 1600, 900, 450]


def reading(hour):
    power = PROFILE[hour] * random.uniform(0.85, 1.15)
    if random.random() < 0.05:  # sometimes a geyser or iron switches on
        power += random.uniform(1000, 2500)
    return round(power, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--interval", type=int, default=5, help="seconds between readings")
    args = parser.parse_args()
    key = os.getenv("SENSOR_API_KEY") or input("Paste the device key: ").strip()

    while True:
        body = {"power_watts": reading(datetime.now().hour),
                "interval_seconds": args.interval, "source": "simulated"}
        request = urllib.request.Request(
            f"{args.url.rstrip('/')}/api/readings", data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json", "X-API-Key": key})
        try:
            with urllib.request.urlopen(request, timeout=60):
                print(f"Sent {body['power_watts']} W")
        except urllib.error.HTTPError as error:
            print(f"Server refused the reading: {error.code}")
            if error.code == 401:
                raise SystemExit("Check your device key.")
        except OSError as error:
            print(f"Cannot reach the server: {error}")
        time.sleep(args.interval)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")