from pathlib import Path
import csv
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.neural_network import MLPRegressor
from sklearn.metrics import root_mean_squared_error
from scipy.stats import pearsonr

dossier = Path("results/processed_psd")
fichiers_lab = sorted(dossier.glob("features_lab_*.npz"))
fichiers_real = sorted(
    dossier.glob("features_real_*.npz"),
    key=lambda f: int(f.stem.split("_")[-1])
)

def creer_mlp():
    return MLPRegressor(
        hidden_layer_sizes=(64, 32),
        alpha=0.001,
        max_iter=300,
        random_state=0
    )

def standardiser_par_personne(X):
    moyenne = X.mean(axis=0)
    ecart_type = X.std(axis=0)
    ecart_type[ecart_type == 0] = 1
    return (X - moyenne) / ecart_type

# Charger les fichiers lab
X_lab_liste = []
y_lab_liste = []

for fichier in fichiers_lab:
    d = np.load(fichier)
    X_lab_liste.append(d["X"])
    y_lab_liste.append(d["y"])

X_lab = np.concatenate(X_lab_liste)
y_lab = np.concatenate(y_lab_liste)

# MLP sans adaptation : normalisation apprise sur lab seulement
scaler = StandardScaler()
X_lab_normalise = scaler.fit_transform(X_lab)

mlp_sans = creer_mlp()
mlp_sans.fit(X_lab_normalise, y_lab)

# MLP avec alignement : normaliser chaque personne lab séparément
X_lab_aligne = np.concatenate([
    standardiser_par_personne(X)
    for X in X_lab_liste
])

mlp_aligne = creer_mlp()
mlp_aligne.fit(X_lab_aligne, y_lab)

resultats = []

# Évaluer chaque personne real séparément
for fichier in fichiers_real:
    d = np.load(fichier)
    X_real = d["X"]
    y_real = d["y"]

    # Sans adaptation
    pred_sans = mlp_sans.predict(scaler.transform(X_real))

    # Alignement simple : EEG real seulement, sans ses labels PERCLOS
    X_real_aligne = standardiser_par_personne(X_real)
    pred_aligne = mlp_aligne.predict(X_real_aligne)

    rmse_sans = root_mean_squared_error(y_real, pred_sans)
    corr_sans = pearsonr(y_real, pred_sans).statistic
    rmse_aligne = root_mean_squared_error(y_real, pred_aligne)
    corr_aligne = pearsonr(y_real, pred_aligne).statistic

    sujet = fichier.stem
    resultats.append([
        sujet, rmse_sans, corr_sans, rmse_aligne, corr_aligne
    ])

    print(
        sujet,
        "| sans adaptation : RMSE", round(rmse_sans, 3),
        "corrélation", round(corr_sans, 3),
        "| alignement : RMSE", round(rmse_aligne, 3),
        "corrélation", round(corr_aligne, 3)
    )

# Enregistrer les résultats
with open("results/mlp_psd_comparison.csv", "w", newline="") as f:
    ecriture = csv.writer(f)
    ecriture.writerow([
        "sujet", "RMSE_sans", "correlation_sans",
        "RMSE_aligne", "correlation_alignee"
    ])
    ecriture.writerows(resultats)

moyennes = np.mean(np.array(resultats)[:, 1:].astype(float), axis=0)

print("\nMoyennes sur les personnes real :")
print("Sans adaptation — RMSE:", round(moyennes[0], 3),
      "corrélation:", round(moyennes[1], 3))
print("Alignement — RMSE:", round(moyennes[2], 3),
      "corrélation:", round(moyennes[3], 3))
