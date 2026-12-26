# ============================================================================
# ÉTAPE 0 : Imports et configuration
# ============================================================================
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

# Création du dossier results/ s'il n'existe pas (pour graphiques et résumé)
results_dir = Path("results")
results_dir.mkdir(parents=True, exist_ok=True)

# Style des graphiques pour le rapport
plt.style.use('seaborn-v0_8-whitegrid')  # style grille blanche (matplotlib natif)
plt.rcParams["figure.figsize"] = (12, 6)
plt.rcParams["font.size"] = 11

print("Configuration terminée. Dossier results/ prêt.")


# ============================================================================
# ÉTAPE 1 : Chargement des fichiers Parquet (lecture seule, pas de modification)
# ============================================================================

train_path = "train-00000-of-00001.parquet"
test_path  = "test-00000-of-00001.parquet"

train = pd.read_parquet(train_path)
test  = pd.read_parquet(test_path)

print(f"Train chargé : {train.shape[0]} lignes, {train.shape[1]} colonnes")
print(f"Test  chargé : {test.shape[0]} lignes, {test.shape[1]} colonnes")


# ============================================================================
# ÉTAPE 2 : Informations générales sur les deux jeux
# ============================================================================

print("=== TRAIN ===")
print("Shape:", train.shape)
print("Colonnes:", train.columns.tolist())
print("\nTypes de données :")
print(train.dtypes)
print("\nValeurs manquantes :")
print(train.isnull().sum())

print("\n=== TEST ===")
print("Shape:", test.shape)
print("Colonnes:", test.columns.tolist())
print("\nTypes de données :")
print(test.dtypes)
print("\nValeurs manquantes :")
print(test.isnull().sum())


# ============================================================================
# ÉTAPE 3 : Nombre de classes uniques et répartition par classe
# ============================================================================

n_classes_train = train['label'].nunique()
n_classes_test  = test['label'].nunique()

print(f"Nombre de classes uniques (train) : {n_classes_train}")
print(f"Nombre de classes uniques (test)  : {n_classes_test}")

dist_train = train['label'].value_counts().sort_index()
dist_test  = test['label'].value_counts().sort_index()

print("\nRépartition des classes (train) :")
print(dist_train.to_string())

print("\nRépartition des classes (test) :")
print(dist_test.to_string())

print(f"\nTrain - min: {dist_train.min()}, max: {dist_train.max()}, moyenne: {dist_train.mean():.2f}")
print(f"Test  - min: {dist_test.min()}, max: {dist_test.max()}, moyenne: {dist_test.mean():.2f}")


# ============================================================================
# ÉTAPE 4 : Exemples de textes
# ============================================================================

print("=== Premiers exemples du train ===")
print(train.head(10).to_string())

print("\n=== Un exemple par classe (10 premières classes) ===")
for lbl in sorted(train['label'].unique())[:10]:
    exemple = train[train['label'] == lbl]['text'].iloc[0]
    print(f"Label {lbl}: {exemple}")


# ============================================================================
# ÉTAPE 5 : Longueur des textes (nombre de caractères)
# ============================================================================

train['text_length'] = train['text'].str.len()
test['text_length']  = test['text'].str.len()

print("=== Longueur des textes (nombre de caractères) ===")
print("TRAIN :")
print(f"  Min : {train['text_length'].min()}")
print(f"  Max : {train['text_length'].max()}")
print(f"  Moyenne : {train['text_length'].mean():.2f}")
print(f"  Médiane : {train['text_length'].median()}")
print(f"  Écart-type : {train['text_length'].std():.2f}")

print("\nTEST :")
print(f"  Min : {test['text_length'].min()}")
print(f"  Max : {test['text_length'].max()}")
print(f"  Moyenne : {test['text_length'].mean():.2f}")
print(f"  Médiane : {test['text_length'].median()}")
print(f"  Écart-type : {test['text_length'].std():.2f}")

# Graphique : histogramme + boxplot côte à côte
fig, axes = plt.subplots(1, 2, figsize=(14, 5))

axes[0].hist(train['text_length'], bins=30, color='steelblue', edgecolor='black')
axes[0].set_title("Répartition de la longueur des textes (train)")
axes[0].set_xlabel("Nombre de caractères")
axes[0].set_ylabel("Effectif")

axes[1].boxplot([train['text_length'], test['text_length']], tick_labels=['train', 'test'])
axes[1].set_title("Boxplot de la longueur des textes")
axes[1].set_ylabel("Nombre de caractères")

plt.tight_layout()
plt.savefig(results_dir / "longueur_textes.png", dpi=150)
plt.show()


# ============================================================================
# ÉTAPE 6 : Classes les plus et les moins représentées (train)
# ============================================================================

print("=== 10 classes les plus représentées (train) ===")
print(dist_train.sort_values(ascending=False).head(10))

print("\n=== 10 classes les moins représentées (train) ===")
print(dist_train.sort_values(ascending=True).head(10))

# Graphique : toutes les classes train (barres horizontales, triées)
plt.figure(figsize=(12, 20))
dist_train_sorted = dist_train.sort_values()
plt.barh(dist_train_sorted.index.astype(str), dist_train_sorted.values, color='steelblue')
plt.xlabel("Effectif")
plt.ylabel("Label (classe)")
plt.title("Répartition des 77 classes d'intentions - Train")
plt.tight_layout()
plt.savefig(results_dir / "repartition_classes_train.png", dpi=150)
plt.show()

# Graphique : test (équilibré, 40 par classe)
plt.figure(figsize=(12, 6))
dist_test_sorted = dist_test.sort_index()
plt.bar(dist_test_sorted.index.astype(str), dist_test_sorted.values, color='darkorange')
plt.xlabel("Label (classe)")
plt.ylabel("Effectif")
plt.title("Répartition des classes - Test (équilibré : 40 par classe)")
plt.tight_layout()
plt.savefig(results_dir / "repartition_classes_test.png", dpi=150)
plt.show()


# ============================================================================
# ÉTAPE 7 : Cohérence des labels entre train et test
# ============================================================================

labels_train = set(train['label'].unique())
labels_test  = set(test['label'].unique())

print(f"Labels dans train : {len(labels_train)}")
print(f"Labels dans test  : {len(labels_test)}")
print(f"Labels communs    : {len(labels_train & labels_test)}")
print(f"Labels uniquement dans train : {labels_train - labels_test}")
print(f"Labels uniquement dans test  : {labels_test - labels_train}")

# Comparaison des proportions par classe
prop_train = train['label'].value_counts(normalize=True).sort_index()
prop_test  = test['label'].value_counts(normalize=True).sort_index()
comparaison = pd.DataFrame({'train': prop_train, 'test': prop_test})

print("\nComparaison des proportions (premières lignes) :")
print(comparaison.head())

# Graphique : comparaison des proportions
plt.figure(figsize=(12, 6))
x = np.arange(len(comparaison))
plt.plot(x, comparaison['train'], marker='o', label='train', alpha=0.7)
plt.plot(x, comparaison['test'], marker='s', label='test', alpha=0.7)
plt.xlabel("Index de classe")
plt.ylabel("Proportion")
plt.title("Comparaison des proportions de classes train vs test")
plt.legend()
plt.tight_layout()
plt.savefig(results_dir / "comparaison_proportions_train_test.png", dpi=150)
plt.show()


# ============================================================================
# ÉTAPE 8 : Sauvegarde d'un résumé textuel dans results/resume_exploration.txt
# ============================================================================

resume = []
resume.append("=== RESUME DE L'EXPLORATION BANKING77 ===")
resume.append("")
resume.append(f"Train : {train.shape[0]} lignes, {train.shape[1]} colonnes")
resume.append(f"Test  : {test.shape[0]} lignes, {test.shape[1]} colonnes")
resume.append(f"Colonnes : {train.columns.tolist()}")
resume.append(f"Valeurs manquantes train : {train.isnull().sum().to_dict()}")
resume.append(f"Valeurs manquantes test  : {test.isnull().sum().to_dict()}")
resume.append(f"Nombre de classes train : {n_classes_train}")
resume.append(f"Nombre de classes test  : {n_classes_test}")
resume.append(f"Labels communs : {len(labels_train & labels_test)}")
resume.append(f"Train longueur texte - min: {train['text_length'].min()}, max: {train['text_length'].max()}, moyenne: {train['text_length'].mean():.2f}, mediane: {train['text_length'].median()}")
resume.append(f"Test  longueur texte - min: {test['text_length'].min()}, max: {test['text_length'].max()}, moyenne: {test['text_length'].mean():.2f}, mediane: {test['text_length'].median()}")
resume.append(f"Train - classe min: {dist_train.idxmin()} ({dist_train.min()}), classe max: {dist_train.idxmax()} ({dist_train.max()})")
resume.append("")
resume.append("Fichiers graphiques generes :")
resume.append("- results/longueur_textes.png")
resume.append("- results/repartition_classes_train.png")
resume.append("- results/repartition_classes_test.png")
resume.append("- results/comparaison_proportions_train_test.png")

with open(results_dir / "resume_exploration.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(resume))

print("\n".join(resume))
print(f"\nRésumé sauvegardé dans {results_dir / 'resume_exploration.txt'}")

