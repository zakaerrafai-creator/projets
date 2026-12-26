from pathlib import Path
import csv
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.neural_network import MLPRegressor
from sklearn.metrics import root_mean_squared_error
from scipy.stats import pearsonr

dossier = Path("results/processed_psd")
def creer_mlp():
    return MLPRegressor(
        hidden_layer_sizes=(64, 32),
        alpha=0.001,
        max_iter=300,
        random_state=0
    )

# Charger les personnes lab
X_lab_liste = []
y_lab_liste = []

for fichier in sorted(dossier.glob("features_lab_*.npz")):
    d = np.load(fichier)
    X_lab_liste.append(d["X"])
    y_lab_liste.append(d["y"])

X_lab = np.concatenate(X_lab_liste)
y_lab = np.concatenate(y_lab_liste)

# Apprendre la normalisation sur lab uniquement
scaler = StandardScaler()
X_lab = scaler.fit_transform(X_lab)

resultats = []

fichiers_real = sorted(
    dossier.glob("features_real_*.npz"),
    key=lambda f: int(f.stem.split("_")[-1])
)

for fichier in fichiers_real:
    d = np.load(fichier)
    X = scaler.transform(d["X"])
    y = d["y"]

    n_cal = max(1, int(0.2 * len(y)))
    X_cal, y_cal = X[:n_cal], y[:n_cal]
    X_test, y_test = X[n_cal:], y[n_cal:]

    # Référence : MLP entraîné seulement sur lab
    modele_sans = creer_mlp()
    modele_sans.fit(X_lab, y_lab)
    pred_sans = modele_sans.predict(X_test)

    # Extension : lab + données et labels des 20 % premières fenêtres
    modele_cal = creer_mlp()
    modele_cal.fit(
        np.concatenate([X_lab, X_cal]),
        np.concatenate([y_lab, y_cal])
    )
    pred_cal = modele_cal.predict(X_test)

    rmse_sans = root_mean_squared_error(y_test, pred_sans)
    corr_sans = pearsonr(y_test, pred_sans).statistic
    rmse_cal = root_mean_squared_error(y_test, pred_cal)
    corr_cal = pearsonr(y_test, pred_cal).statistic

    resultats.append([
        fichier.stem, rmse_sans, corr_sans, rmse_cal, corr_cal
    ])

    print(
        fichier.stem,
        "| sans calibration : RMSE", round(rmse_sans, 3),
        "corrélation", round(corr_sans, 3),
        "| avec calibration : RMSE", round(rmse_cal, 3),
        "corrélation", round(corr_cal, 3)
    )

with open("results/mlp_psd_extension_calibration.csv", "w", newline="") as f:
    ecriture = csv.writer(f)
    ecriture.writerow([
        "sujet", "RMSE_sans", "correlation_sans",
        "RMSE_calibration", "correlation_calibration"
    ])
    ecriture.writerows(resultats)

moyennes = np.mean(np.array(resultats)[:, 1:].astype(float), axis=0)
print("\nMoyennes sur les personnes real :")
print("Sans calibration — RMSE:", round(moyennes[0], 3),
      "corrélation:", round(moyennes[1], 3))
print("Avec calibration — RMSE:", round(moyennes[2], 3),
      "corrélation:", round(moyennes[3], 3))
