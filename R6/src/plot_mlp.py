from pathlib import Path
import csv
import matplotlib.pyplot as plt

def lire(chemin):
    with open(chemin, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

complet = lire("results/mlp_psd_comparison.csv")
verif = lire("results/mlp_psd_check_calibration.csv")
extension = lire("results/mlp_psd_extension_calibration.csv")

def moyenne(lignes, colonne):
    return sum(float(l[colonne]) for l in lignes) / len(lignes)

fig, axes = plt.subplots(2, 2, figsize=(11, 7))

graphiques = [
    (
        axes[0, 0],
        "RMSE — enregistrements complets",
        ["Sans adaptation", "Alignement complet"],
        [
            moyenne(complet, "RMSE_sans"),
            moyenne(complet, "RMSE_aligne"),
        ],
        "RMSE (plus bas = mieux)"
    ),
    (
        axes[0, 1],
        "Corrélation — enregistrements complets",
        ["Sans adaptation", "Alignement complet"],
        [
            moyenne(complet, "correlation_sans"),
            moyenne(complet, "correlation_alignee"),
        ],
        "Pearson (plus haut = mieux)"
    ),
    (
        axes[1, 0],
        "RMSE — test sur les 80 % finaux",
        ["Sans adaptation", "Alignement EEG", "Calibration PERCLOS"],
        [
            moyenne(verif, "RMSE_sans"),
            moyenne(verif, "RMSE_alignement"),
            moyenne(extension, "RMSE_calibration"),
        ],
        "RMSE (plus bas = mieux)"
    ),
    (
        axes[1, 1],
        "Corrélation — test sur les 80 % finaux",
        ["Sans adaptation", "Alignement EEG", "Calibration PERCLOS"],
        [
            moyenne(verif, "correlation_sans"),
            moyenne(verif, "correlation_alignement"),
            moyenne(extension, "correlation_calibration"),
        ],
        "Pearson (plus haut = mieux)"
    ),
]

for ax, titre, etiquettes, valeurs, axe_y in graphiques:
    barres = ax.bar(etiquettes, valeurs)
    ax.set_title(titre)
    ax.set_ylabel(axe_y)
    ax.tick_params(axis="x", rotation=20)
    ax.grid(axis="y", alpha=0.3)

    for barre, valeur in zip(barres, valeurs):
        ax.text(
            barre.get_x() + barre.get_width() / 2,
            barre.get_height(),
            f"{valeur:.3f}",
            ha="center",
            va="bottom"
        )

fig.suptitle("Résultats du MLP sur les personnes real")
fig.tight_layout()

Path("results/figures").mkdir(parents=True, exist_ok=True)
fig.savefig("results/figures/comparaison_mlp_psd.png", dpi=150)
plt.show()
