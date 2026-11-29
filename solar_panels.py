import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from utils import Tuyau_Enfouie, Weather_Data



''' (2026/11/29)
Fichier pour le calcul de l'énergie produite par les panneaux solaires vs. l'énergie consommée par la source de chaleur pour le tuyau enfoui.
On y calcule également le déficit énergétique et la capacité de la batterie nécessaire pour compenser ce déficit.

    -> Mettre à jour le fichier "pvwatts_hourly_1000kW.xlsx" avec les données de production solaire pour l'année.
    À noter que l'année 2024 utilisée pour les calculs est une année bissextile (366 jours), donc le fichier Excel doit contenir 8784 lignes (24h * 366 jours).
    Il a été convenu de rajouter une journe (29 février) dans le fichier Excel de pvwatts, qui a les mêmes valeurs que le 28 février.

    -> On prend en coompte la thermopompe qui a un COP de 2, donc l'énergie consommée par la source de chaleur pour le tuyau enfoui est divisée par 2.

    -> deficit_hivernal donne la somme des déficits énergétiques pour les jours où la production solaire est inférieure à 
    la consommation de la source de chaleur pour le tuyau enfoui.
    -> deficit_2 donne la somme des déficits pour les jours d'hiver où les panneaux solaires produisent moins et ne sont pas compensés par les jours suivants (jours 1 à 112
    et jours 316 à 366). À ajuster selon les besoins.

    -> Les graphiques sont sauvegardés dans le dossier "fig_pv" et peuvent être visualisés pour l'analyse des résultats.

'''

# Lire les données pour les panneaux solaires (1000kW DC- pour la thermopompe)
pvwatts_excel = pd.read_excel("pvwatts_hourly_1000kW.xlsx")
puissance_panneaux = pvwatts_excel["AC System Output (W)"].to_numpy()
index = pd.date_range(start="2024-01-01 00:00", periods=len(puissance_panneaux), freq="h")
serie_puissance = pd.Series(puissance_panneaux, index=index)

energie_panneaux_par_jour_kwh = serie_puissance.resample("D").sum() / 1000

# Énergie totale produite par les panneaux solaires sur l'année (en kWh)
print(f"Énergie totale produite par les panneaux solaires : {energie_panneaux_par_jour_kwh.sum()} kWh")



weather_data = Weather_Data("weather_data_52038.xlsx")

tuyau_enfouie = Tuyau_Enfouie(D_iso_out = 0.283,  D_iso_int = 0.183, D_tuy_int = 0.15, T_safe=274.15)
tuyau_enfouie.set_material_property(k_tuyau = 0.45, k_iso = 0.035)



ground_temp_k, water_temp_k = weather_data.ground_temp_k[:8784], weather_data.water_temp_k[:8784]
outside_parameters = zip(ground_temp_k, water_temp_k)

puissance_source_enfouie = []

for el in outside_parameters:
    tuyau_enfouie.set_ground_property(depth = 0.75, k_sol= 2, T_sol = el[0])
    tuyau_enfouie.set_water_property(T_source=el[1])
    puissance_source_enfouie.append(tuyau_enfouie.get_power_source_heating())

puissance_source_enfouie = np.maximum(puissance_source_enfouie, 0)
print(f'Puissance maximale de la source de chaleur pour le tuyau enfoui : {puissance_source_enfouie.max()} W')
plt.plot(puissance_source_enfouie, color = "blue")
plt.show()

# Index horaire : 8784 h = année bissextile (366 jours)
index = pd.date_range(start="2024-01-01 00:00", periods=len(puissance_source_enfouie), freq="h")
serie_puissance = pd.Series(puissance_source_enfouie, index=index)

# Énergie par jour en kWh, le 'D' dans resample signifie qu'on regroupe par jour. On prend en compte le COP de 2 de la thermopompe
energie_jour_kwh = serie_puissance.resample("D").sum() / 2000


# Calcul du supplément pour grande puissance (7.27$/kW supplémentaire à 4kW, par semaine)
puissance_max_semaine = serie_puissance.resample("W-MON", label="left", closed="left").max() / 2000
cout_supp_HQ = np.where(puissance_max_semaine > 4, (puissance_max_semaine - 4) * 7.27, 0)
print(f'Cout supplémentaire pour grande puissance (7.27$/kW supplémentaire à 4kW, par semaine) : {cout_supp_HQ.sum()} $')



# Énergie totale consommée par la source de chaleur pour le tuyau enfoui sur l'année (en kWh)
print(f"Énergie totale consommée par la source de chaleur pour le tuyau enfoui : {energie_jour_kwh.sum()} kWh")

# Graphique
fig, ax = plt.subplots(figsize=(12, 5))

ax.plot(energie_jour_kwh.index, energie_jour_kwh.values, color="blue", label='Source de chaleur')
ax.plot(energie_panneaux_par_jour_kwh.index, energie_panneaux_par_jour_kwh.values, color="orange", label='Panneaux solaires')

# Axe des x en mois
ax.xaxis.set_major_locator(mdates.MonthLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
ax.set_xlim(pd.Timestamp("2024-01-01"), pd.Timestamp("2024-12-31"))

ax.set_xlabel("Mois")
ax.set_ylabel("Énergie (kWh/jour)")
ax.legend()
plt.tight_layout()
fig.savefig("fig_pv/pv_vs_source.png")
plt.show()


# Bilan d'énergie Panneaux solaires vs Source de chaleur pour le tuyau enfoui
fig, ax = plt.subplots(figsize=(12, 5))

ax.plot(energie_jour_kwh.index, energie_panneaux_par_jour_kwh.values - energie_jour_kwh.values, color="green")

# Axe des x en mois
ax.xaxis.set_major_locator(mdates.MonthLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
ax.set_xlim(pd.Timestamp("2024-01-01"), pd.Timestamp("2024-12-31"))

ax.set_xlabel("Mois")
ax.set_ylabel("Déficit énergétique (kWh/jour)")
plt.tight_layout()
fig.savefig("fig_pv/deficit_energetique.png")
plt.show()


# Capacité de la batterie nécessaire
deficit_hivernal = (energie_jour_kwh[energie_jour_kwh > energie_panneaux_par_jour_kwh] - energie_panneaux_par_jour_kwh[energie_jour_kwh > energie_panneaux_par_jour_kwh]).sum()
deficit_2 = (energie_panneaux_par_jour_kwh[:32] - energie_jour_kwh[:32]).sum() + (energie_panneaux_par_jour_kwh[335:] - energie_jour_kwh[335:]).sum()
print(f"Deficit hivernal : {deficit_hivernal} kWh")
print(f"Deficit 2 : {deficit_2} kWh")

plt.show()