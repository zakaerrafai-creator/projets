from pathlib import Path
import csv
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from sklearn.metrics import root_mean_squared_error
from scipy.stats import pearsonr

dossier = Path("results/processed")

# Charger le meilleur alpha choisi par validation croisée sur lab
with open("results/ridge_alpha_search.csv", newline="") as f:
    lignes = list(csv.DictReader(f))

meilleur_alpha = float(min(lignes, key=lambda r: float(r["rmse_moyen_cv"]))["alpha"])

print(f"Évaluation avec le meilleur alpha trouvé par CV : {meilleur_alpha}")
print("=" * 70)

# Charger toutes les données lab
X_lab = []
y_lab = []

for fichier in sorted(dossier.glob("features_lab_*.npz")):
    d = np.load(fichier)
    X_lab.append(d["X"])
    y_lab.append(d["y"])

X_lab = np.concatenate(X_lab)
y_lab = np.concatenate(y_lab)

def standardiser(X):
    moyenne = X.mean(axis=0)
    ecart_type = X.std(axis=0)
    ecart_type[ecart_type == 0] = 1
    return (X - moyenne) / ecart_type

# Préparer les données lab alignées (standardisation par personne)
X_lab_aligne = []
y_lab_aligne = []
for fichier in sorted(dossier.glob("features_lab_*.npz")):
    d = np.load(fichier)
    X_lab_aligne.append(standardiser(d["X"]))
    y_lab_aligne.append(d["y"])

# Modèles entraînés sur lab uniquement (sans adaptation, ni alignment, ni calibration)
modele_sans = make_pipeline(StandardScaler(), Ridge(alpha=meilleur_alpha))
modele_sans.fit(X_lab, y_lab)

modele_aligne = Ridge(alpha=meilleur_alpha)
modele_aligne.fit(np.concatenate(X_lab_aligne), np.concatenate(y_lab_aligne))

resultats_sans = []
resultats_aligne = []
resultats_cal = []

print("\nÉvaluation sur les 14 sujets real :")
print("-" * 70)

for fichier in sorted(dossier.glob("features_real_*.npz")):
    d = np.load(fichier)
    X_real = d["X"]
    y_real = d["y"]
    sujet = fichier.stem.replace("features_real_", "")
    n_total = len(y_real)

    # --- 1. Sans adaptation : entraîné sur lab, testé sur real ---
    pred_sans = modele_sans.predict(X_real)
    rmse_sans = root_mean_squared_error(y_real, pred_sans)
    corr_sans = pearsonr(y_real, pred_sans).statistic
    resultats_sans.append([sujet, n_total, rmse_sans, corr_sans])

    # --- 2. Alignement simple : standardisation par personne, pas de labels real ---
    X_real_aligne = standardiser(X_real)
    pred_aligne = modele_aligne.predict(X_real_aligne)
    rmse_aligne = root_mean_squared_error(y_real, pred_aligne)
    corr_aligne = pearsonr(y_real, pred_aligne).statistic
    resultats_aligne.append([sujet, n_total, rmse_aligne, corr_aligne])

    # --- 3. Calibration sur les 20 % premiers fenêtres (labels real utilisés uniquement pour ces 20 %) ---
    # Les 80 % restants ne servent jamais à choisir les hyperparamètres (alpha fixé par CV sur lab)
    n_cal = max(1, int(0.2 * n_total))
    X_cal = X_real[:n_cal]
    y_cal = y_real[:n_cal]
    X_test = X_real[n_cal:]
    y_test = y_real[n_cal:]

    # Entraîner sur lab + début real étiqueté (20 %), alpha fixé par CV sur lab uniquement
    X_train_cal = np.concatenate([X_lab, X_cal])
    y_train_cal = np.concatenate([y_lab, y_cal])
    modele_cal = make_pipeline(StandardScaler(), Ridge(alpha=meilleur_alpha))
    modele_cal.fit(X_train_cal, y_train_cal)

    pred_cal = modele_cal.predict(X_test)
    rmse_cal = root_mean_squared_error(y_test, pred_cal)
    corr_cal = pearsonr(y_test, pred_cal).statistic
    resultats_cal.append([sujet, len(y_test), rmse_cal, corr_cal, n_cal])

    print(
        f"Sujet {sujet:>3} | sans adapt RMSE={rmse_sans:.3f} corr={corr_sans:.3f} | "
        f"aligné RMSE={rmse_aligne:.3f} corr={corr_aligne:.3f} | "
        f"calibré RMSE={rmse_cal:.3f} corr={corr_cal:.3f}"
    )

def moyenne_colonne(lignes, idx):
    return float(np.mean([l[idx] for l in lignes]))

print("\n" + "=" * 70)
print("MOYENNES SUR LES 14 SUJETS REAL (meilleur alpha =", meilleur_alpha, ")")
print("=" * 70)
print(f"Sans adaptation      : RMSE = {moyenne_colonne(resultats_sans, 2):.4f}  | corrélation = {moyenne_colonne(resultats_sans, 3):.4f}")
print(f"Alignement simple    : RMSE = {moyenne_colonne(resultats_aligne, 2):.4f}  | corrélation = {moyenne_colonne(resultats_aligne, 3):.4f}")
print(f"Calibration 20% début: RMSE = {moyenne_colonne(resultats_cal, 2):.4f}  | corrélation = {moyenne_colonne(resultats_cal, 3):.4f}")

# Enregistrer les résultats dans des fichiers distincts (ne pas écraser les existants)
with open("results/ridge_best_alpha_sans.csv", "w", newline="") as f:
    ecriture = csv.writer(f)
    ecriture.writerow(["sujet", "fenetres", "RMSE", "correlation"])
    ecriture.writerows(resultats_sans)

with open("results/ridge_best_alpha_aligne.csv", "w", newline="") as f:
    ecriture = csv.writer(f)
    ecriture.writerow(["sujet", "fenetres", "RMSE", "correlation"])
    ecriture.writerows(resultats_aligne)

with open("results/ridge_best_alpha_cal.csv", "w", newline="") as f:
    ecriture = csv.writer(f)
    ecriture.writerow(["sujet", "fenetres_test", "RMSE", "correlation", "fenetres_cal"])
    ecriture.writerows(resultats_cal)

print("\nRésultats enregistrés :")
print("  - results/ridge_best_alpha_sans.csv")
print("  - results/ridge_best_alpha_aligne.csv")
print("  - results/ridge_best_alpha_cal.csv")
