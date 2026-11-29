import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ---------- Données (tableau des hypothèses) ----------
D_i, D_e, D_iso = 0.150, 0.183, 0.283      # m
k_pehd, k_iso, k_sol = 0.45, 0.035, 2.0    # W/(m·K)
z = 0.75                                   # profondeur de l'axe, m
rho, cp, Lf = 1000, 4210, 334e3            # eau : kg/m3, J/(kg·K), J/kg
eps, sigma = 0.9, 5.67e-8                  # émissivité, Stefan-Boltzmann
T0 = 1.0                                   # température initiale de l'eau, °C

A_i = np.pi * D_i**2 / 4                   # section intérieure, m2
C_lin = rho * cp * A_i                     # capacité thermique linéique, J/(m·K)

# ---------- Résistances linéiques (éq. 2), m·K/W ----------
R_cond = np.log(D_e / D_i) / (2 * np.pi * k_pehd)
R_iso = np.log(D_iso / D_e) / (2 * np.pi * k_iso)

def R_sol(prof=z, ks=k_sol):
    """Facteur de forme d'un cylindre enterré."""
    return np.arccosh(2 * prof / D_iso) / (2 * np.pi * ks)

# ---------- Air : propriétés et convection (annexe A.2) ----------
T_tab = np.array([200, 250, 300])                  # K
nu_tab = np.array([7.59e-6, 11.44e-6, 15.89e-6])   # m2/s
k_tab = np.array([18.1e-3, 22.3e-3, 26.3e-3])      # W/(m·K)
Pr_tab = np.array([0.737, 0.720, 0.707])

def h_conv(Tf, V, dT):
    """Churchill-Bernstein si vent, Churchill-Chu si vent nul (W/(m2·K))."""
    nu = np.interp(Tf, T_tab, nu_tab)
    k = np.interp(Tf, T_tab, k_tab)
    Pr = np.interp(Tf, T_tab, Pr_tab)
    if V > 0:
        Re = V * D_iso / nu
        Nu = 0.3 + 0.62 * Re**0.5 * Pr**(1/3) / (1 + (0.4/Pr)**(2/3))**0.25 \
             * (1 + (Re/282000)**(5/8))**0.8
    else:
        Ra = 9.81 / Tf * max(dT, 1e-3) * D_iso**3 / nu**2 * Pr
        Nu = (0.6 + 0.387 * Ra**(1/6) / (1 + (0.559/Pr)**(9/16))**(8/27))**2
    return Nu * k / D_iso

def R_ext(T_air_K, V, T_eau_K=273.15):
    """Résistance extérieure convection + rayonnement (éq. 3), itération sur T_s."""
    Ts = T_air_K
    R_int = R_cond + R_iso
    for _ in range(200):
        h = h_conv((Ts + T_air_K) / 2, V, Ts - T_air_K)
        hr = eps * sigma * (Ts**2 + T_air_K**2) * (Ts + T_air_K)
        R = 1 / ((h + hr) * np.pi * D_iso)
        Ts_new = (T_eau_K / R_int + T_air_K / R) / (1 / R_int + 1 / R)
        if abs(Ts_new - Ts) < 1e-8:
            break
        Ts = Ts_new
    return R

# ---------- Fenêtre d'intervention (éq. 8 à 10) ----------
def fenetre(R_arr, T_inf):
    """Renvoie tau, t0, tf et t0 + tf en heures (T_inf en °C)."""
    tau = R_arr * C_lin
    t0 = tau * np.log((T0 - T_inf) / (0 - T_inf))
    tf = rho * Lf * A_i * R_arr / (0 - T_inf)
    return tau / 3600, t0 / 3600, tf / 3600, (t0 + tf) / 3600

def T_sol_min(prof):
    """Minimum annuel de T_sol à la profondeur prof (éq. 1, d = 3,2 m)."""
    return -4.6 - 18.4 * np.exp(-prof / 3.168)

def ligne(nom, T_inf, R_arr):
    tau, t0, tf, tot = fenetre(R_arr, T_inf)
    print(f"{nom:50s}{T_inf:7.1f}{R_arr:8.2f}{tau:6.0f}{t0:6.1f}{tf:6.0f}{tot:7.0f} / {tot/24:.1f}")

# ---------- Tableau 6 ----------
print(f"C' = {C_lin:.0f} J/(m·K)\n")
print(f"{'Configuration':50s}{'T_inf':>7s}{'R_arr':>8s}{'tau':>6s}{'t0':>6s}{'tf':>6s}{'t0+tf (h / j)':>15s}")

# Conduite enfouie : minimum du sol
R_arr_enf = R_cond + R_iso + R_sol()
ligne("1, 2 - Enfouie, avec ou sans traçage", -19.1, R_arr_enf)

# Conduite hors sol : toutes les heures sous -5 °C, on garde la plus courte
d = pd.read_excel("weather_data_52038.xlsx")
d = d.dropna(subset=["Temp (°C)", "Wind Spd (km/h)"])
d = d[d["Temp (°C)"] < -5]
res = []
for T, W, date in zip(d["Temp (°C)"], d["Wind Spd (km/h)"], d["Date/Time (LST)"]):
    R_arr = R_cond + R_iso + R_ext(T + 273.15, W / 3.6)
    res.append((fenetre(R_arr, T)[3], T, W, date, R_arr))
res.sort(key=lambda r: r[0])
_, T_p, W_p, date_p, R_p = res[0]
ligne(f"3, 4 - Hors sol, pire heure ({T_p:.1f} °C, {W_p:.0f} km/h)", T_p, R_p)
print(f"      (pire heure : {date_p})")

# Conduite hors sol : cas 2 (vent fort)
ligne("3, 4 - Hors sol, cas 2 (-26,7 °C, 58 km/h)", -26.7, R_cond + R_iso + R_ext(273.15 - 26.7, 58 / 3.6))

# ---------- Sensibilité (section 5.3) ----------
print("\nSensibilité, conduite enfouie (t0 + tf, h)")
for prof in (0.5, 0.75, 1.0):
    print(f"  z = {prof:.2f} m : {fenetre(R_cond + R_iso + R_sol(prof), T_sol_min(prof))[3]:.0f} h")
R_iso_nom = np.log(D_iso / D_e) / (2 * np.pi * 0.026)
print(f"  k_iso = 0,026 W/(m·K) : {fenetre(R_cond + R_iso_nom + R_sol(), -19.1)[3]:.0f} h")

# ---------- Figure 2 : fraction d'eau gelée ----------
def fraction_gelee(t_h, R_arr, T_inf):
    _, t0, tf, _ = fenetre(R_arr, T_inf)
    return 100 * np.clip((t_h - t0) / tf, 0, 1)

t = np.linspace(0, 210, 1000)
plt.figure(figsize=(6, 3.5))
plt.plot(t, fraction_gelee(t, R_arr_enf, -19.1), "b-", label="Enfouie (−19,1 °C)")
plt.plot(t, fraction_gelee(t, R_p, T_p), "r--", label=f"Hors sol ({T_p:.1f} °C, {W_p:.0f} km/h)")
plt.xlabel("Temps après la panne (h)")
plt.ylabel("Fraction d'eau gelée (%)")
plt.grid(alpha=0.3)
plt.legend(loc="lower right")
plt.tight_layout()
plt.show()