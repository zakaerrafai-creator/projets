# ============================================================================
# ÉTAPE 0 : Imports et configuration
# ============================================================================

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
import time
import joblib
import itertools

from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix,
    ConfusionMatrixDisplay,
    precision_recall_fscore_support
)

# Dossier de résultats
results_dir = Path("results")
results_dir.mkdir(parents=True, exist_ok=True)

# Style graphique
plt.style.use('seaborn-v0_8-whitegrid')
plt.rcParams["figure.figsize"] = (12, 6)
plt.rcParams["font.size"] = 11

print("Configuration terminée. Dossier results/ prêt.")


# ============================================================================
# ÉTAPE 1 : Chargement des données
# ============================================================================

train_path = "train-00000-of-00001.parquet"
test_path  = "test-00000-of-00001.parquet"

train = pd.read_parquet(train_path)
test  = pd.read_parquet(test_path)  # référence uniquement, non utilisé dans l'entraînement

X_full = train['text'].to_numpy()
y_full = train['label'].to_numpy()

print(f"Train complet  : {X_full.shape[0]} exemples")
print(f"Test (réservé) : {test.shape[0]} exemples (non utilisé pour l'entraînement/réglage)")
print(f"Nombre de classes : {len(np.unique(y_full))}")


# ============================================================================
# ÉTAPE 2 : Split train / validation
# ============================================================================

X_train, X_val, y_train, y_val = train_test_split(
    X_full, y_full,
    test_size=0.20,
    stratify=y_full,
    random_state=42
)

print(f"Entraînement : {len(X_train)} exemples")
print(f"Validation   : {len(X_val)} exemples")
print(f"Test (réservé) : {len(test)} exemples (non touché)")

train_counts = np.bincount(y_train)
val_counts   = np.bincount(y_val)
print(f"\nRépartition classes (train) : min={train_counts.min()}, max={train_counts.max()}")
print(f"Répartition classes (val)   : min={val_counts.min()}, max={val_counts.max()}")


# ============================================================================
# ÉTAPE 3 : Définition de la grille de configurations
# ============================================================================

configs = list(itertools.product(
    [(1, 1), (1, 2)],   # ngram_range
    [1, 2, 5],          # min_df
    [None, 'balanced']  # class_weight
))

print(f"Nombre de configurations à tester : {len(configs)}")
for i, (ng, md, cw) in enumerate(configs, 1):
    print(f"  Config {i:2d}: ngram_range={ng}, min_df={md}, class_weight={cw}")


# ============================================================================
# ÉTAPE 4 : Boucle d'entraînement et d'évaluation
# ============================================================================

results = []

for i, (ngram_range, min_df, class_weight) in enumerate(configs, 1):
    print(f"\n{'='*70}")
    print(f"Configuration {i}/{len(configs)}")
    print(f"  ngram_range={ngram_range}, min_df={min_df}, class_weight={class_weight}")
    print(f"{'='*70}")

    # Construction du pipeline
    pipeline = Pipeline([
        ('tfidf', TfidfVectorizer(
            ngram_range=ngram_range,
            min_df=min_df,
            lowercase=True,
            stop_words='english'
        )),
        ('clf', LinearSVC(
            class_weight=class_weight,
            random_state=42,
            max_iter=5000
        ))
    ])

    # Entraînement avec mesure du temps
    t0 = time.time()
    pipeline.fit(X_train, y_train)
    train_time = time.time() - t0

    # Prédiction avec mesure du temps
    t0 = time.time()
    y_pred = pipeline.predict(X_val)
    pred_time = time.time() - t0

    # Métriques
    acc = accuracy_score(y_val, y_pred)
    prec_macro = precision_score(y_val, y_pred, average='macro', zero_division=0)
    rec_macro = recall_score(y_val, y_pred, average='macro', zero_division=0)
    f1_macro = f1_score(y_val, y_pred, average='macro', zero_division=0)
    f1_weighted = f1_score(y_val, y_pred, average='weighted', zero_division=0)

    results.append({
        'config': i,
        'ngram_range': str(ngram_range),
        'min_df': min_df,
        'class_weight': class_weight,
        'accuracy': acc,
        'precision_macro': prec_macro,
        'recall_macro': rec_macro,
        'f1_macro': f1_macro,
        'f1_weighted': f1_weighted,
        'train_time_s': train_time,
        'pred_time_s': pred_time,
        'y_pred': y_pred,
        'pipeline': pipeline
    })

    print(f"  Accuracy       : {acc:.4f}")
    print(f"  Precision macro: {prec_macro:.4f}")
    print(f"  Recall macro   : {rec_macro:.4f}")
    print(f"  F1 macro       : {f1_macro:.4f}")
    print(f"  F1 weighted    : {f1_weighted:.4f}")
    print(f"  Temps entraînement : {train_time:.3f} s")
    print(f"  Temps prédiction   : {pred_time:.3f} s")


# ============================================================================
# ÉTAPE 5 : Tableau comparatif
# ============================================================================

results_df = pd.DataFrame([
    {k: v for k, v in r.items() if k not in ['y_pred', 'pipeline']}
    for r in results
])
results_df = results_df.sort_values('f1_macro', ascending=False).reset_index(drop=True)

print("=== Comparatif des configurations (tri par F1 macro décroissant) ===")
print(results_df.to_string(index=False))

# Sauvegarde CSV
results_df.to_csv(results_dir / "comparatif_configurations.csv", index=False, encoding='utf-8')
print(f"\nTableau sauvegardé dans {results_dir / 'comparatif_configurations.csv'}")


# ============================================================================
# ÉTAPE 6 : Meilleur modèle
# ============================================================================

best_idx = results_df['f1_macro'].idxmax()
best_result = results[best_idx]
best_pipeline = best_result['pipeline']

print(f"Meilleure configuration : Config {best_result['config']}")
print(f"  ngram_range   = {best_result['ngram_range']}")
print(f"  min_df        = {best_result['min_df']}")
print(f"  class_weight  = {best_result['class_weight']}")
print(f"  F1 macro      = {best_result['f1_macro']:.4f}")
print(f"  Accuracy      = {best_result['accuracy']:.4f}")

# Sauvegarde du meilleur modèle
joblib.dump(best_pipeline, results_dir / "meilleur_modele_tfidf_svm.joblib")
print(f"\nModèle sauvegardé dans {results_dir / 'meilleur_modele_tfidf_svm.joblib'}")


# ============================================================================
# ÉTAPE 7 : Rapport de classification et matrice de confusion
# ============================================================================

y_pred_best = best_result['y_pred']
labels = sorted(np.unique(y_full))

print("=== Rapport de classification (validation, meilleure configuration) ===")
report = classification_report(y_val, y_pred_best, zero_division=0)
print(report)

# Sauvegarde du rapport texte
with open(results_dir / "classification_report_best.txt", "w", encoding="utf-8") as f:
    f.write(report)
print(f"Rapport sauvegardé dans {results_dir / 'classification_report_best.txt'}")

# Matrice de confusion
cm = confusion_matrix(y_val, y_pred_best, labels=labels)

fig, ax = plt.subplots(figsize=(22, 18))
disp = ConfusionMatrixDisplay(confusion_matrix=cm, display_labels=labels)
disp.plot(ax=ax, cmap='Blues', values_format='d', xticks_rotation=90)
ax.set_title("Matrice de confusion - Validation (meilleure config TF-IDF + SVM)")
plt.tight_layout()
plt.savefig(results_dir / "matrice_confusion_validation.png", dpi=150)
plt.show()

print(f"Matrice de confusion sauvegardée dans {results_dir / 'matrice_confusion_validation.png'}")


# ============================================================================
# ÉTAPE 8 : Analyse par classe
# ============================================================================

precision_per_class, recall_per_class, f1_per_class, support_per_class = precision_recall_fscore_support(
    y_val, y_pred_best, average=None, zero_division=0, labels=labels
)

per_class_df = pd.DataFrame({
    'label': labels,
    'precision': precision_per_class,
    'recall': recall_per_class,
    'f1': f1_per_class,
    'support': support_per_class
}).sort_values('f1').reset_index(drop=True)

print("=== 10 classes les moins bien reconnues (F1) ===")
print(per_class_df.head(10).to_string(index=False))

print("\n=== 10 classes les mieux reconnues (F1) ===")
print(per_class_df.tail(10).to_string(index=False))

# Sauvegarde
per_class_df.to_csv(results_dir / "metriques_par_classe_validation.csv", index=False, encoding='utf-8')

# Graphique : 10 pires classes
plt.figure(figsize=(12, 6))
worst = per_class_df.head(10)
plt.barh(worst['label'].astype(str), worst['f1'], color='tomato')
plt.xlabel("F1-score")
plt.ylabel("Label (classe)")
plt.title("10 classes les moins bien reconnues - Validation")
plt.tight_layout()
plt.savefig(results_dir / "f1_par_classe_pires.png", dpi=150)
plt.show()

print(f"Métriques par classe sauvegardées dans {results_dir / 'metriques_par_classe_validation.csv'}")


# ============================================================================
# ÉTAPE 9 : Principales confusions (hors diagonale)
# ============================================================================

cm_df = pd.DataFrame(cm, index=labels, columns=labels)

confusions = []
for i in labels:
    for j in labels:
        if i != j and cm_df.loc[i, j] > 0:
            confusions.append({'vrai': int(i), 'predit': int(j), 'effectif': int(cm_df.loc[i, j])})

confusions_df = pd.DataFrame(confusions).sort_values('effectif', ascending=False).reset_index(drop=True)

print("=== 15 confusions les plus fréquentes ===")
print(confusions_df.head(15).to_string(index=False))

confusions_df.to_csv(results_dir / "principales_confusions_validation.csv", index=False, encoding='utf-8')
print(f"\nConfusions sauvegardées dans {results_dir / 'principales_confusions_validation.csv'}")

