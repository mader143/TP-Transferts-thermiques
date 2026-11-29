# Bilan par année / saison et dimensionnement (toutes les données météo)
import numpy as np
import pandas as pd
from utils import Weather_Data, Tuyau_Enfouie, Tuyau_Ext

ETA_CH, PCI_MAZOUT = 0.80, 36.7e6     # chaudière, J/L
ETA_C,  PCI_DIESEL = 0.40, 38.7e6     # centrale diesel, J/L
def litres(E_J, eta, pci): return E_J / (eta * pci)

w = Weather_Data("weather_data_52038.xlsx")          # toutes les données
dates = pd.to_datetime(w.excel["Date/Time (LST)"])

enf = Tuyau_Enfouie(D_iso_out=0.283, D_iso_int=0.183, D_tuy_int=0.15, T_safe=274.15)
enf.set_water_property(T_source=273.15); enf.set_material_property(k_tuyau=0.45, k_iso=0.035)
ext = Tuyau_Ext(Q_daily=950, D_iso_out=0.283, D_iso_int=0.183, D_tuy_int=0.15, T_safe=274.15)
ext.set_water_property(T_source=273.15); ext.set_material_property(k_tuyau=0.45, k_iso=0.035)

def heure(t, Tinf, Tsrc, vent=None):
    """Renvoie (station sans traçage, station avec traçage, câble) en W pour une heure."""
    if vent is None: t.set_ground_property(depth=0.75, k_sol=2, T_sol=Tinf)
    else:            t.set_air_property(T_air=Tinf, wind_speed_ms=vent, emissivite=0.9)
    t.set_water_property(T_source=Tsrc)
    return (max(t.get_power_source_heating(), 0),
            t.get_power_station_tracing(),
            max(t.get_power_tracing(), 0))

P_enf = np.array([heure(enf, Ts, Tw) for Ts, Tw in zip(w.ground_temp_k, w.water_temp_k)])
P_ext = np.array([heure(ext, Ta, Tw, v) for Ta, v, Tw in zip(w.temp_k, w.wind_speed, w.water_temp_k)])

periodes = {
    "Année 2024":            dates.dt.year == 2024,
    "Année 2025":            dates.dt.year == 2025,
    "Nov. 2024 - oct. 2025": (dates >= "2024-11-01") & (dates < "2025-11-01"),
    "Nov. 2025 - oct. 2026": (dates >= "2025-11-01") & (dates < "2026-11-01"),
}

for nom_p, masque in periodes.items():
    m = masque.to_numpy()
    print(f"\n=== {nom_p} ({m.sum()} h) ===")
    print(f"{'Configuration':24s}{'P max (kW)':>11s}{'E (MWh)':>10s}{'Mazout (L)':>12s}{'Diesel (L)':>12s}{'Total (L)':>11s}")
    for nom, P in [("enfouie", P_enf), ("hors sol", P_ext)]:
        Pm = P[m]
        E = Pm.sum(axis=0) * 3600                    # J (pas de 1 h)
        maz_s = litres(E[0], ETA_CH, PCI_MAZOUT)
        maz_t = litres(E[1], ETA_CH, PCI_MAZOUT)
        dsl_t = litres(E[2], ETA_C, PCI_DIESEL)
        print(f"{nom+', sans traçage':24s}{Pm[:,0].max()/1e3:11.1f}{E[0]/3.6e9:10.1f}{maz_s:12.0f}{0:12.0f}{maz_s:11.0f}")
        print(f"{nom+', avec traçage':24s}{(Pm[:,1]+Pm[:,2]).max()/1e3:11.1f}{(E[1]+E[2])/3.6e9:10.1f}"
              f"{maz_t:12.0f}{dsl_t:12.0f}{maz_t+dsl_t:11.0f}")

print("\nDimensionnement (pire cas, T_src = 0 °C)")
cas = [("enfouie, T_sol = -19,1 °C", enf, 273.15-19.13, None),
       ("hors sol, -41,0 °C, 3,6 m/s", ext, 273.15-41.0, 13/3.6),
       ("hors sol, -26,7 °C, 16,1 m/s", ext, 273.15-26.7, 58/3.6)]
for nom, t, Tinf, v in cas:
    s, st, c = heure(t, Tinf, 273.15, v)
    print(f"  {nom:30s} sans traçage {s/1e3:6.1f} kW (T_in = {t.Ti-273.15:.2f} °C) | avec traçage {st/1e3:5.1f} + {c/1e3:5.1f} = {(st+c)/1e3:6.1f} kW")