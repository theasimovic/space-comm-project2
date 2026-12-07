# -*- coding: utf-8 -*-
"""
Created on Mon Dec  7 12:32:08 2026

@author: simov
"-fetch_rain_pure.py -- NASA POWER hourly rain, R0.01 per station (no numpy / pandas)."""
import csv
import math
import time
from datetime import datetime, timezone

import requests

BASE = "https://power.larc.nasa.gov/api/temporal/hourly/point"
PARAMETER = "PRECTOTCORR"
YEARS = range(2018, 2024)

# name -> (latitude, longitude), approximate city-centre coordinates (decimal degrees)
STATIONS = {
    "Hanoi":            (21.0285, 105.8542),
    "Hai Phong":        (20.8449, 106.6881),
    "Hue":              (16.4637, 107.5909),
    "Da Nang":          (16.0544, 108.2022),
    "Nha Trang":        (12.2388, 109.1967),
    "Buon Ma Thuot":    (12.6667, 108.0500),
    "Ho Chi Minh City": (10.8231, 106.6297),
    "Can Tho":          (10.0452, 105.7469),
}

def fetch_year(lat, lon, year):
    params = {
        "parameters": PARAMETER, "community": "RE",
        "latitude": lat, "longitude": lon,
        "start": f"{year}0101", "end": f"{year}1231", "format": "JSON",
    }
    r = requests.get(BASE, params=params, timeout=120)
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:500]}")
    values = r.json()["properties"]["parameter"][PARAMETER]
    return [v for v in values.values() if v >= 0], r.url   # drop -999 fill values

def rain_rate_exceeded(values, p=0.01):
    """Value exceeded for p % of the time (empirical CCDF, linear interpolation)."""
    x = sorted(values, reverse=True)
    n = len(x)
    rank = p / 100 * n
    if rank <= 1:
        return x[0]
    k = int(math.floor(rank))
    if k >= n:
        return x[-1]
    return x[k - 1] + (rank - k) * (x[k] - x[k - 1])

def save_csv(rows, path="r001_nasa_power.csv"):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

def main():
    rows, failed = [], []
    for name, (lat, lon) in STATIONS.items():
        try:
            samples, first_url = [], None
            for y in YEARS:
                print(f"{name}: requesting {y} ...")
                vals, url = fetch_year(lat, lon, y)
                samples += vals
                first_url = first_url or url
                time.sleep(1)
            r001 = rain_rate_exceeded(samples, 0.01)
            print(f"{name}: {len(samples)} samples, R0.01 = {r001:.1f}")
            rows.append({
                "station": name, "latitude": lat, "longitude": lon,
                "n_samples": len(samples), "r001_nasa_power": round(r001, 2),
                "years": f"{YEARS[0]}-{YEARS[-1]}",
                "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "example_url": first_url,
            })
            save_csv(rows)            # save after each station so nothing is lost
        except Exception as e:
            print(f"!! {name} failed: {e}")
            failed.append(name)
    print("\nDone. Saved r001_nasa_power.csv")
    if failed:
        print("Failed stations (re-run later):", failed)

if __name__ == "__main__":
    main()