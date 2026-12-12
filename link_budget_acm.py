import pandas as pd
import numpy as np
import math
import matplotlib.pyplot as plt
import os

# ==========================================
# 1. PARAMETERS & ASSUMPTIONS
# ==========================================
R_E = 6371          # Earth radius (km)
H_SAT = 35786       # GEO altitude (km)
K_BOLTZMANN = -228.6 # dBW/K/Hz
DISH_D = 1.2        # Assumed antenna diameter (meters)
EFFICIENCY = 0.65   # Antenna efficiency
T_SYS = 180         # System noise temperature (Kelvin)
SYMBOL_RATE_MHZ = 30 # Symbol rate (Msps)
BANDWIDTH_MHZ = 36   # Transponder bandwidth (MHz)

# VINASAT-1 EIRP (dBW)
EIRP = {"C": 45.3, "Ku": 55.5, "Ka": 53.0} 

# DVB-S2 MODCOD Table (Name, Required Es/N0 dB, Spectral Efficiency)
MODCODS = [
    ("QPSK 1/4", -2.35, 0.49), ("QPSK 1/3", -1.24, 0.66),
    ("QPSK 2/5", -0.30, 0.79), ("QPSK 1/2", 1.00, 0.99),
    ("QPSK 3/5", 2.23, 1.19), ("QPSK 2/3", 3.10, 1.32),
    ("QPSK 3/4", 4.03, 1.49), ("QPSK 4/5", 4.69, 1.59),
    ("QPSK 5/6", 5.18, 1.65), ("8PSK 3/5", 5.27, 1.78),
    ("8PSK 2/3", 6.89, 1.98), ("8PSK 3/4", 7.86, 2.23),
    ("16APSK 2/3", 8.97, 2.64), ("16APSK 3/4", 10.21, 2.97),
    ("16APSK 4/5", 11.03, 3.17), ("16APSK 5/6", 11.61, 3.30),
    ("32APSK 3/4", 12.73, 3.70), ("32APSK 4/5", 13.64, 3.95),
    ("32APSK 5/6", 14.28, 4.12),
]

# ==========================================
# 2. HELPER FUNCTIONS
# ==========================================
def calc_clear_sky_esn0(elevation_deg, freq_ghz, eirp_dbw):
    """Calculates clear-sky Es/N0 using ITU-R FSPL and assumed antenna params."""
    theta = math.radians(elevation_deg)
    
    # Slant range calculation
    d = math.sqrt((R_E + H_SAT)**2 - (R_E * math.cos(theta))**2) - R_E * math.sin(theta)
    
    # Free Space Path Loss
    fspl = 20 * math.log10(d) + 20 * math.log10(freq_ghz) + 92.45
    
    # Antenna Gain (dBi)
    wavelength = 0.3 / freq_ghz
    gain = 10 * math.log10(EFFICIENCY * (math.pi * DISH_D / wavelength)**2)
    
    # G/T (dB/K)
    gt = gain - 10 * math.log10(T_SYS)
    
    # C/N0 and Es/N0
    cn0 = eirp_dbw - fspl + gt - K_BOLTZMANN
    esn0 = cn0 - 10 * math.log10(SYMBOL_RATE_MHZ * 1e6)
    return esn0

def get_best_modcod(esn0):
    """Selects the highest efficiency MODCOD that meets the Es/N0 threshold."""
    best_name, best_eff = "No Lock", 0
    for name, req_esn0, eff in MODCODS:
        if esn0 >= req_esn0:
            best_name, best_eff = name, eff
        else:
            break
    return best_name, best_eff

# ==========================================
# 3. LOAD DATA & PROCESS
# ==========================================
def main():
    print("Loading data...")
    # Ensure these files are in the same directory
    stations = pd.read_csv("station_parameters.csv")
    rain_data = pd.read_csv("rain_attenuation_results.csv")

    # Filter to our 3 target exceedance levels (0.01%, 0.1%, 0.5%)
    targets = [0.01, 0.1, 0.5]
    filtered_rain = rain_data[rain_data['Exceedance (%)'].round(3).isin(targets)].copy()

    results = []

    print("Calculating Link Budget and MODCODs...")
    for _, row in filtered_rain.iterrows():
        st_name = row['Station']
        band = row['Band']
        freq = row['Frequency (GHz)']
        exc = row['Exceedance (%)']
        atten = row['Rain attenuation (dB)']
        
        # Get elevation from station data
        elev = stations[stations['Station'] == st_name]['Elevation (deg)'].values[0]
        
        # Calculate Es/N0
        esn0_clear = calc_clear_sky_esn0(elev, freq, EIRP[band])
        esn0_rain = esn0_clear - atten
        
        # Select MODCOD and calc throughput
        modcod, eff = get_best_modcod(esn0_rain)
        throughput = eff * BANDWIDTH_MHZ
        
        results.append({
            "Station": st_name, "Band": band, "Freq": freq, 
            "Exceedance (%)": exc, "Availability (%)": 100 - exc, 
            "Rain Atten (dB)": atten, "Clear Sky Es/N0 (dB)": esn0_clear, 
            "Rainy Es/N0 (dB)": esn0_rain, "MODCOD": modcod, 
            "Spectral Eff": eff, "Throughput (Mbps)": throughput
        })

    df_results = pd.DataFrame(results)
    df_results.to_csv("acm_throughput_results.csv", index=False)
    print("Results saved to acm_throughput_results.csv")

    # ==========================================
    # 4. GENERATE PLOTS
    # ==========================================
    print("Generating plots...")
    
    # Plot 1: Throughput vs Availability for Ho Chi Minh City (Ka-band)
    hcmc = df_results[(df_results['Station'] == 'Ho Chi Minh City') & (df_results['Band'] == 'Ka')]
    if not hcmc.empty:
        plt.figure(figsize=(8,5))
        plt.plot(hcmc['Availability (%)'], hcmc['Throughput (Mbps)'], marker='o', linestyle='-', color='b')
        plt.title('HCMC: Ka-Band Throughput vs Link Availability')
        plt.xlabel('Link Availability (%)')
        plt.ylabel('Throughput (Mbps)')
        plt.grid(True)
        plt.savefig("throughput_vs_availability_HCMC.png")
        plt.close()

    # Plot 2: Bar chart of throughput at 99.99% availability (Ka-band)
    # Plot 2: Bar chart of throughput at 99.99% availability (Ku-band)
    avail_9999 = df_results[(df_results['Exceedance (%)'] == 0.01) & (df_results['Band'] == 'Ku')]
    if not avail_9999.empty:
        plt.figure(figsize=(10,6))
        plt.bar(avail_9999['Station'], avail_9999['Throughput (Mbps)'], color='orange')
        plt.title('Ku-Band Throughput at 99.99% Availability')
        plt.ylabel('Throughput (Mbps)')
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig("throughput_9999_Ku.png") # Changed filename
        plt.close()
    print("Plots saved successfully.")

if __name__ == "__main__":
    main()