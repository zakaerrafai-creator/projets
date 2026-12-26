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

def standardiser_par_personne(X, moyenne=None, ecart_type=None):
    if moyenne is None:
        moyenne = X.mean(axis=0)
    if ecart_type is None:
        ecart_type = X.std(axis=0)

    ecart_type = ecart_type.copy()
    ecart_type[ecart_type == 0] = 1
    return (X - moyenne) / ecart_type

# Charger les personnes lab
fichiers_lab = sorted(dossier.glob("features_lab_*.npz"))
X_lab_brut = []
y_lab = []

for fichier in fichiers_lab:
    d = np.load(fichier)
    X_lab_brut.append(d["X"])
    y_lab.append(d["y"])

y_lab = np.concatenate(y_lab)
X_lab_total = np.concatenate(X_lab_brut)

# MLP sans adaptation : normalisation apprise sur lab seulement
scaler = StandardScaler()
X_lab_sans = scaler.fit_transform(X_lab_total)

mlp_sans = creer_mlp()
mlp_sans.fit(X_lab_sans, y_lab)

# MLP avec alignement : standardiser chaque personne lab séparément
X_lab_aligne = np.concatenate([
    standardiser_par_personne(X) for X in X_lab_brut
])

mlp_aligne = creer_mlp()
mlp_aligne.fit(X_lab_aligne, y_lab)

resultats = []

# Pour chaque personne real : début pour calibration, suite pour évaluation
fichiers_real = sorted(
    dossier.glob("features_real_*.npz"),
    key=lambda f: int(f.stem.split("_")[-1])
)

for fichier in fichiers_real:
    d = np.load(fichier)
    X, y = d["X"], d["y"]

    n_cal = max(1, int(0.2 * len(y)))
    X_cal = X[:n_cal]
    X_test = X[n_cal:]
    y_test = y[n_cal:]

    # Sans adaptation
    pred_sans = mlp_sans.predict(scaler.transform(X_test))

    # Alignement calculé avec les EEG du début seulement
    moyenne = X_cal.mean(axis=0)
    ecart_type = X_cal.std(axis=0)
    X_test_aligne = standardiser_par_personne(
        X_test, moyenne, ecart_type
    )
    pred_aligne = mlp_aligne.predict(X_test_aligne)

    rmse_sans = root_mean_squared_error(y_test, pred_sans)
    corr_sans = pearsonr(y_test, pred_sans).statistic
    rmse_aligne = root_mean_squared_error(y_test, pred_aligne)
    corr_aligne = pearsonr(y_test, pred_aligne).statistic

    resultats.append([
        fichier.stem, rmse_sans, corr_sans, rmse_aligne, corr_aligne
    ])

    print(
        fichier.stem,
        "| sans adaptation : RMSE", round(rmse_sans, 3),
        "corrélation", round(corr_sans, 3),
        "| alignement 20 % : RMSE", round(rmse_aligne, 3),
        "corrélation", round(corr_aligne, 3)
    )

with open("results/mlp_psd_check_calibration.csv", "w", newline="") as f:
    ecriture = csv.writer(f)
    ecriture.writerow([
        "sujet", "RMSE_sans", "correlation_sans",
        "RMSE_alignement", "correlation_alignement"
    ])
    ecriture.writerows(resultats)

moyennes = np.mean(np.array(resultats)[:, 1:].astype(float), axis=0)
print("\nMoyennes sur les personnes real :")
print("Sans adaptation — RMSE:", round(moyennes[0], 3),
      "corrélation:", round(moyennes[1], 3))
print("Alignement 20 % — RMSE:", round(moyennes[2], 3),
      "corrélation:", round(moyennes[3], 3))
