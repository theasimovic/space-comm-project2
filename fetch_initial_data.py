# -*- coding: utf-8 -*-
"""
Created on Wed Dec  2 18:50:40 2026

@author: simov
"""

import os
from datetime import datetime
import requests


SITES = {
    "Ho_Chi_Minh_City": {"lat": 10.8231, "lon": 106.6297},
    "Hanoi": {"lat": 21.0285, "lon": 105.8542},
}

OUTPUT_DIR = "data/raw"
os.makedirs(OUTPUT_DIR, exist_ok=True)


def fetch_nasa_power_precipitation(site_name, lat, lon):
    """Télécharge des données réelles de précipitations pour valider
    la faisabilité des données météo"""
    base_url = "https://power.larc.nasa.gov/api/temporal/daily/point"
    params = {
        "parameters": "PRECTOTCORR",
        "community": "RE",
        "longitude": lon,
        "latitude": lat,
        "start": "20230101",
        "end": "20231231",
        "format": "CSV",
    }

    print(f"[{site_name}] Connexion à l'API NASA POWER...")
    response = requests.get(base_url, params=params, timeout=15)
    response.raise_for_status()

    # Sauvegarde du fichier brut
    filename = os.path.join(OUTPUT_DIR, f"{site_name}_precip_2023.csv")
    with open(filename, "w", encoding="utf-8") as f:
        f.write(response.text)

    # Enregistrement de la provenance
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_path = os.path.join(OUTPUT_DIR, "provenance_log.txt")
    with open(log_path, "a", encoding="utf-8") as log:
        log.write(f"Site: {site_name} | File: {filename} | Date: {timestamp}\n")
        log.write(f"URL: {response.url}\n\n")

    print(f"Fichier sauvegardé : {filename}")


if __name__ == "__main__":
    for name, coords in SITES.items():
        try:
            fetch_nasa_power_precipitation(name, coords["lat"], coords["lon"])
        except Exception as e:
            print(f"Erreur pour {name} : {e}")