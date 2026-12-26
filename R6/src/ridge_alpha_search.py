from pathlib import Path
import csv
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from sklearn.model_selection import GroupKFold
from sklearn.metrics import root_mean_squared_error
from scipy.stats import pearsonr

dossier = Path("results/processed")
fichiers_lab = sorted(dossier.glob("features_lab_*.npz"))

# Charger toutes les données lab avec identifiant de sujet pour le groupement
X_list = []
y_list = []
group_list = []
sujets_lab = []

for fichier in fichiers_lab:
    donnees = np.load(fichier)
    X_list.append(donnees["X"])
    y_list.append(donnees["y"])
    sujet = fichier.stem.replace("features_lab_", "")
    sujets_lab.append(sujet)
    group_list.extend([sujet] * len(donnees["y"]))

X = np.concatenate(X_list)
y = np.concatenate(y_list)
groups = np.array(group_list)

alphas = [0.01, 0.1, 1.0, 10.0, 100.0]
n_sujets = len(sujets_lab)
gkf = GroupKFold(n_splits=n_sujets)  # un pli par sujet (leave-one-subject-out)

resultats = []

print("Recherche d'hyperparamètre alpha — validation croisée par sujet (lab uniquement)")
print("=" * 70)

for alpha in alphas:
    rmse_plis = []
    corr_plis = []
    sujet_plis = []

    for train_idx, test_idx in gkf.split(X, y, groups=groups):
        X_train, X_test = X[train_idx], X[test_idx]
        y_train, y_test = y[train_idx], y[test_idx]

        # Pipeline : standardisation ajustée uniquement sur l'entraînement du pli
        modele = make_pipeline(StandardScaler(), Ridge(alpha=alpha))
        modele.fit(X_train, y_train)
        y_pred = modele.predict(X_test)

        rmse = root_mean_squared_error(y_test, y_pred)
        corr = pearsonr(y_test, y_pred).statistic

        rmse_plis.append(rmse)
        corr_plis.append(corr)
        sujet_plis.append(group_list[test_idx[0]])

    rmse_moyen = float(np.mean(rmse_plis))
    corr_moyenne = float(np.mean(corr_plis))

    resultats.append([alpha, rmse_moyen, corr_moyenne, n_sujets])

    print(f"alpha = {alpha:>6} | RMSE moyen CV = {rmse_moyen:.4f} | corrélation moyenne CV = {corr_moyenne:.4f} | sujets = {n_sujets}")

# Sélection : alpha avec le RMSE moyen minimal sur les plis de validation
meilleur = min(resultats, key=lambda r: r[1])
meilleur_alpha = meilleur[0]

print("\n" + "=" * 70)
print(f"Meilleur alpha (critère : RMSE moyen CV minimal) = {meilleur_alpha}")
print(f"RMSE moyen CV = {meilleur[1]:.4f}")
print(f"Corrélation moyenne CV = {meilleur[2]:.4f}")
print("=" * 70)

# Enregistrer les résultats de la recherche d'alpha
with open("results/ridge_alpha_search.csv", "w", newline="") as f:
    ecriture = csv.writer(f)
    ecriture.writerow(["alpha", "rmse_moyen_cv", "corr_moyenne_cv", "nb_sujets"])
    ecriture.writerows(resultats)

print("\nRésultats enregistrés dans results/ridge_alpha_search.csv")
