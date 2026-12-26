# ============================================================================
# ÉTAPE 0 : Imports et vérification des fichiers existants
# ============================================================================

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import json
from pathlib import Path

results_dir = Path("results")
results_dir.mkdir(parents=True, exist_ok=True)

plt.style.use('seaborn-v0_8-whitegrid')
plt.rcParams["figure.figsize"] = (12, 6)
plt.rcParams["font.size"] = 11

# Vérifier que les fichiers des deux modèles existent
print("=== Fichiers disponibles dans results/ ===")
for f in sorted(results_dir.iterdir()):
    print("  -", f.name)

# Confirmer que test.parquet n'est PAS utilisé
print()
print("test.parquet ne sera PAS consulté à cette étape.")
print("Les métriques proviennent exclusivement des fichiers de résultats déjà générés.")


# ============================================================================
# ÉTAPE 1 : Chargement des métriques TF-IDF + SVM
# ============================================================================

# Lecture du comparatif des configurations (déjà trié par F1 macro décroissant)
comparatif_tfidf = pd.read_csv(results_dir / "comparatif_configurations.csv")
best_config = comparatif_tfidf.iloc[0]

print("=== Meilleure config TF-IDF + SVM ===")
print(best_config.to_string())

# Lecture du rapport de classification pour extraire precision/recall macro
with open(results_dir / "classification_report_best.txt", "r", encoding="utf-8") as f:
    report_tfidf = f.read()

print()
print("=== Rapport TF-IDF + SVM (lignes moyennes) ===")
for line in report_tfidf.splitlines():
    if "macro avg" in line or "weighted avg" in line or line.startswith("    accuracy"):
        print(line)

# Métriques TF-IDF + SVM (depuis le comparatif CSV)
tfidf_metrics = {
    "modele": "TF-IDF + LinearSVC",
    "accuracy": float(best_config["accuracy"]),
    "precision_macro": float(best_config["precision_macro"]),
    "recall_macro": float(best_config["recall_macro"]),
    "f1_macro": float(best_config["f1_macro"]),
    "f1_weighted": float(best_config["f1_weighted"]),
    "train_time_s": float(best_config["train_time_s"]),
    "inference_time_s": float(best_config["pred_time_s"]),
    "device": "CPU",
    "mixed_precision": "Non",
    "batch_effectif": "N/A",
    "ngram_range": str(best_config["ngram_range"]),
    "min_df": int(best_config["min_df"]),
    "class_weight": str(best_config["class_weight"]),
}

print()
print("Métriques TF-IDF + SVM extraites :")
for k, v in tfidf_metrics.items():
    print("  {}: {}".format(k, v))


# ============================================================================
# ÉTAPE 2 : Chargement des métriques DistilBERT
# ============================================================================

with open(results_dir / "metriques_distilbert.json", "r", encoding="utf-8") as f:
    distilbert_metrics = json.load(f)

print("=== Métriques DistilBERT ===")
for k, v in distilbert_metrics.items():
    print("  {}: {}".format(k, v))


# ============================================================================
# ÉTAPE 3 : Tableau comparatif des métriques
# ============================================================================

comparaison = pd.DataFrame([tfidf_metrics, distilbert_metrics])

col_order = [
    "modele", "accuracy", "precision_macro", "recall_macro",
    "f1_macro", "f1_weighted", "train_time_s", "inference_time_s",
    "device", "mixed_precision"
]
comparaison = comparaison[[c for c in col_order if c in comparaison.columns]]

print("=== TABLEAU COMPARATIF ===")
print(comparaison.to_string(index=False))

# Sauvegarde CSV
comparaison.to_csv(results_dir / "comparaison_finale.csv", index=False, encoding="utf-8")
print()
print("Sauvegardé :", results_dir / "comparaison_finale.csv")

# Sauvegarde JSON
comparaison.to_json(results_dir / "comparaison_finale.json", orient="records", indent=2, force_ascii=False)
print("Sauvegardé :", results_dir / "comparaison_finale.json")

# Différences
print()
print("=== DIFFÉRENCES (DistilBERT - TF-IDF + SVM) ===")
tfidf_row = comparaison.iloc[0]
distilbert_row = comparaison.iloc[1]
for metric in ["accuracy", "precision_macro", "recall_macro", "f1_macro", "f1_weighted"]:
    diff = distilbert_row[metric] - tfidf_row[metric]
    print("  {}: {:.4f} → {:.4f} (Δ={:+.4f})".format(metric, tfidf_row[metric], distilbert_row[metric], diff))
print("  Temps entraînement: {:.2f}s → {:.2f}s".format(tfidf_row["train_time_s"], distilbert_row["train_time_s"]))
print("  Temps inférence: {:.4f}s → {:.3f}s".format(tfidf_row["inference_time_s"], distilbert_row["inference_time_s"]))


# ============================================================================
# ÉTAPE 4 : Graphique comparatif des performances
# ============================================================================

metrics_to_plot = ["accuracy", "f1_macro", "f1_weighted", "precision_macro", "recall_macro"]
x = np.arange(len(metrics_to_plot))
width = 0.35

fig, ax = plt.subplots(figsize=(10, 6))
ax.bar(x - width/2, tfidf_row[metrics_to_plot].values, width, label='TF-IDF + LinearSVC', color='steelblue')
ax.bar(x + width/2, distilbert_row[metrics_to_plot].values, width, label='DistilBERT', color='darkorange')

ax.set_ylabel('Score')
ax.set_title('Comparaison des performances - Validation (même jeu de données)')
ax.set_xticks(x)
ax.set_xticklabels(metrics_to_plot)
ax.legend()
ax.set_ylim(0, 1)
ax.grid(axis='y', alpha=0.3)

for i, v in enumerate(tfidf_row[metrics_to_plot].values):
    ax.text(i - width/2, v + 0.01, '{:.3f}'.format(v), ha='center', va='bottom', fontsize=9)
for i, v in enumerate(distilbert_row[metrics_to_plot].values):
    ax.text(i + width/2, v + 0.01, '{:.3f}'.format(v), ha='center', va='bottom', fontsize=9)

plt.tight_layout()
plt.savefig(results_dir / "matrice_comparaison_modeles.png", dpi=150)
plt.show()
print("Graphique sauvegardé :", results_dir / "matrice_comparaison_modeles.png")


# ============================================================================
# ÉTAPE 5 : Analyse des performances par classe
# ============================================================================

tfidf_per_class = pd.read_csv(results_dir / "metriques_par_classe_validation.csv")
distilbert_per_class = pd.read_csv(results_dir / "metriques_par_classe_distilbert.csv")

merged = tfidf_per_class[['label', 'f1', 'precision', 'recall', 'support']].merge(
    distilbert_per_class[['label', 'f1', 'precision', 'recall']],
    on='label', suffixes=('_tfidf', '_distilbert')
)

merged['diff_f1'] = merged['f1_distilbert'] - merged['f1_tfidf']

print("=== Classes où DistilBERT est significativement meilleur (ΔF1 > 0.10) ===")
better = merged[merged['diff_f1'] > 0.10].sort_values('diff_f1', ascending=False)
print(better.head(10).to_string(index=False))

print()
print("=== Classes où TF-IDF + SVM est meilleur (ΔF1 < -0.05) ===")
worse = merged[merged['diff_f1'] < -0.05].sort_values('diff_f1')
print(worse.head(10).to_string(index=False))

print()
print("=== 10 classes les plus difficiles pour DistilBERT (F1 le plus bas) ===")
print(distilbert_per_class.head(10).to_string(index=False))

print()
print("=== 10 classes les plus difficiles pour TF-IDF + SVM (F1 le plus bas) ===")
print(tfidf_per_class.head(10).to_string(index=False))

merged.to_csv(results_dir / "comparaison_par_classe.csv", index=False, encoding="utf-8")
print()
print("Sauvegardé :", results_dir / "comparaison_par_classe.csv")


# ============================================================================
# ÉTAPE 6 : Principales confusions par modèle
# ============================================================================

tfidf_conf = pd.read_csv(results_dir / "principales_confusions_validation.csv")
distilbert_conf = pd.read_csv(results_dir / "principales_confusions_distilbert.csv")

print("=== TF-IDF + SVM - Top 10 confusions ===")
print(tfidf_conf.head(10).to_string(index=False))

print()
print("=== DistilBERT - Top 10 confusions ===")
print(distilbert_conf.head(10).to_string(index=False))


# ============================================================================
# ÉTAPE 7 : Résumé d'analyse comparative
# ============================================================================

resume = []
resume.append("=" * 70)
resume.append("COMPARAISON FINALE : TF-IDF + LinearSVC vs DistilBERT")
resume.append("=" * 70)
resume.append("")
resume.append("Jeu de validation identique : 2 001 exemples, 77 classes, split 80/20 stratifié (random_state=42)")
resume.append("")
resume.append("--- TF-IDF + LinearSVC ---")
resume.append("  Accuracy       : {:.4f}".format(tfidf_row["accuracy"]))
resume.append("  F1 macro       : {:.4f}".format(tfidf_row["f1_macro"]))
resume.append("  F1 weighted    : {:.4f}".format(tfidf_row["f1_weighted"]))
resume.append("  Temps entraînement : {:.2f} s".format(tfidf_row["train_time_s"]))
resume.append("  Temps inférence  : {:.4f} s".format(tfidf_row["inference_time_s"]))
resume.append("  Device         : {}".format(tfidf_row["device"]))
resume.append("")
resume.append("--- DistilBERT ---")
resume.append("  Accuracy       : {:.4f}".format(distilbert_row["accuracy"]))
resume.append("  F1 macro       : {:.4f}".format(distilbert_row["f1_macro"]))
resume.append("  F1 weighted    : {:.4f}".format(distilbert_row["f1_weighted"]))
resume.append("  Temps entraînement : {:.2f} s (~{:.1f} min)".format(distilbert_row["train_time_s"], distilbert_row["train_time_s"]/60))
resume.append("  Temps inférence  : {:.3f} s".format(distilbert_row["inference_time_s"]))
resume.append("  Device         : {} (GPU RTX 4050)".format(distilbert_row["device"]))
resume.append("  Mixed precision: {}".format(distilbert_row["mixed_precision"]))
resume.append("")
resume.append("--- Différences (DistilBERT - TF-IDF + SVM) ---")
resume.append("  Δ Accuracy     : {:+.4f}".format(distilbert_row["accuracy"] - tfidf_row["accuracy"]))
resume.append("  Δ F1 macro     : {:+.4f}".format(distilbert_row["f1_macro"] - tfidf_row["f1_macro"]))
resume.append("  Δ F1 weighted  : {:+.4f}".format(distilbert_row["f1_weighted"] - tfidf_row["f1_weighted"]))
resume.append("")
resume.append("Conclusion : DistilBERT est légèrement supérieur en performance,")
resume.append("mais TF-IDF + SVM est beaucoup plus rapide et léger.")
resume.append("Le choix dépend du compromis performance vs coût de calcul.")
resume.append("")
resume.append("test.parquet n'a pas été consulté à cette étape.")
resume.append("")

resume_text = "
".join(resume)
print(resume_text)

with open(results_dir / "analyse_comparative.txt", "w", encoding="utf-8") as f:
    f.write(resume_text)
print()
print("Sauvegardé :", results_dir / "analyse_comparative.txt")

print()
print("=== FICHIERS PRODUITS ===")
for f in ["comparaison_finale.csv", "comparaison_finale.json",
          "matrice_comparaison_modeles.png", "analyse_comparative.txt",
          "comparaison_par_classe.csv"]:
    path = results_dir / f
    print("  - {} : {}".format(f, "OK" if path.exists() else "MANQUANT"))

