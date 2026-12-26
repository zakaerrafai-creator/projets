# Compte rendu — Projet R6 : Adaptation entre sujets (PERCLOS depuis l'EEG)

## Objectif

Prédire les valeurs PERCLOS (indicateur de somnolence) à partir de signaux EEG, puis comparer trois approches sur des personnes en conditions réelles (`real`) :

1. **Baseline sans adaptation** : modèle entraîné sur les données de laboratoire (`lab`), testé tel quel sur `real`.
2. **Alignement simple** : standardisation par personne avant apprentissage, sans utiliser les labels PERCLOS de test.
3. **Calibration / extension** : utilisation des 20 % premières fenêtres (avec leurs labels PERCLOS) de chaque personne `real` pour calibrer le modèle, évaluation sur les 80 % restantes.

Les données SEED-VLA (laboratoire) et SEED-VRW (conditions réelles) sont fournies par l'enseignant. Elles restent hors du dépôt Git dans `Labidprojet/VLA_VRW` et ne doivent pas être redistribuées.

## Contenu du dépôt

| Dossier / fichier | Rôle |
|-------------------|------|
| `src/` | Scripts Python d'extraction, de modélisation et de visualisation |
| `results/` | Résultats produits (CSV, figures PNG, caractéristiques `.npz`) |
| `reports/` | Rapports intermédiaires (carte de reproductibilité, extension) |
| `README.md` | Notice d'installation et d'exécution |
| `CR.md` | Ce compte rendu |
| `.gitignore` | Fichiers exclus du dépôt (données brutes, résultats intermédiaires) |

### Scripts (`src/`)

| Script | Description |
|--------|-------------|
| `extract_all.py` | Extrait les caractéristiques DE (18 canaux × 5 bandes) pour tous les sujets lab et real |
| `extract_all_psd.py` | Variante basée sur le periodogramme (PSD) |
| `extract_features.py` | Extraction sur un seul fichier (exemple) |
| `inspect_edf.py` / `inspect_mat.py` | Inspection d'un fichier EEG et PERCLOS |
| `prepare_pair.py` | Vérification du découpage EEG / PERCLOS sur une paire |
| `baseline.py` | Ridge sans adaptation, entraîné sur lab, testé sur real |
| `baseline_alignement.py` | Ridge avec alignement simple (standardisation par personne) |
| `check_calibration.py` | Comparaison avec alignement sur les 20 % premières fenêtres |
| `extension_calibration.py` | Calibration supervisée : lab + 20 % début real étiqueté |
| `mlp_comparison.py` | MLP sans adaptation et avec alignement (PSD) |
| `mlp_check_calibration.py` | MLP avec alignement sur 20 % (PSD) |
| `mlp_extension_calibration.py` | MLP avec calibration supervisée (PSD) |
| `plot_comparison.py` | Figure de comparaison baseline vs alignement |
| `plot_mlp.py` | Figures de comparaison des résultats MLP |

### Résultats (`results/`)

Fichiers CSV produits par les scripts :
- `baseline_sans_adaptation.csv`
- `baseline_alignement.csv`
- `calibration_check.csv`
- `extension_calibration.csv`
- `mlp_*.csv` (comparaison, check, extension, PSD)

Figures :
- `results/figures/comparaison_methodes.png`
- `results/figures/comparaison_mlp.png`
- `results/figures/comparaison_mlp_psd.png`

Caractéristiques intermédiaires (gitignoré) :
- `results/processed/` (DE)
- `results/processed_psd/` (PSD)

## Dépendances

Installer avec Python :

```bash
python -m pip install mne scipy numpy scikit-learn matplotlib
```

Versions utilisées : à compléter après l'installation sur la machine de consultation (voir section "Versions" du README).

## Exécution

Depuis le dossier `projet_R6`, exécuter dans l'ordre :

```bash
python src/extract_all.py
python src/baseline.py
python src/baseline_alignement.py
python src/check_calibration.py
python src/extension_calibration.py
python src/plot_comparison.py
```

Les scripts MLP utilisent `results/processed_psd/` (généré par `extract_all_psd.py`).

## Données

Les fichiers bruts (`.edf`, `.mat`) ne sont pas dans ce dépôt. Ils se trouvent dans `Labidprojet/VLA_VRW/` (chemin absolu codé en dur dans `src/extract_all.py`, `extract_all_psd.py`, etc.). Pour relancer les analyses, ce dossier doit être présent au même emplacement.

Licence : usage pédagogique uniquement, ne pas redistribuer ni publier les données brutes.

## Travail réalisé

- Pipeline d'extraction des caractéristiques EEG (DE sur 18 canaux, 5 bandes, fenêtres de 8 s, retrait des 24 premières s et des 3 premiers labels PERCLOS).
- Baseline Ridge sans adaptation.
- Alignement simple (standardisation par personne).
- Calibration non supervisée (20 % début) et calibration supervisée (PERCLOS des 20 % début).
- Variantes MLP (MLPRegressor) avec les mêmes comparaisons.
- Figures de comparaison et tableaux de résultats par sujet.
- Cartes de reproductibilité (`reports/Carte1.md`, `reports/carte.md`) et rapport d'extension (`reports/extension.md`).

## Référence scientifique — article de Luo et al. (2024)

Notre projet s'inspire de l'article suivant :

**Luo Y., Liu W., Li H., Lu Y., Lu B.-L. (2024).** *A Cross-scenario and Cross-subject Domain Adaptation Method for Driving Fatigue Detection*. Janvier 2024. Données SEED-VLA et SEED-VRW.

L'article propose la méthode **CS2DA** (Cross-Scenario and Cross-Subject Domain Adaptation), qui combine :
- un apprentissage adverse pour extraire les caractéristiques EEG communes entre sujets dans un même scénario ;
- une méthode multikernel de maximum mean discrepancy (MMD) pour minimiser les écarts entre scénarios ;
- une contrainte MMD conditionnelle multikernel pour mieux exploiter les informations de label ;
- sept règles de fusion pour agréger les prédictions.

Selon la **Table 6** de l'article, les repères publiés pour des modèles inter-sujets utilisant les données de laboratoire pour augmenter les données en conditions réelles sont :

- **SVR sans adaptation (source-only)** : PCC = 0,5236 ; RMSE = 0,2106.
- **CS2DA avec la règle Max** : PCC = 0,6636 ; RMSE = 0,1365.

**Distinction importante avec notre reproduction :**
Ces chiffres sont des repères publiés dans l'article de Luo et al. (2024), extraits de sa Table 6. Ce ne sont **pas nos résultats**. Notre projet est une **reproduction partielle et simplifiée** qui n'implémente pas CS2DA. Nous utilisons :
- un modèle **Ridge** (alpha = 1.0) au lieu de SVR ou CS2DA,
- un **alignement simple** (standardisation par personne),
- une **calibration par sujet** sur les 20 % premières fenêtres.

Les valeurs de RMSE et de corrélation obtenues par notre approche sont présentées dans les fichiers CSV de `results/` et diffèrent de celles de l'article.

## Points restant à traiter

- Compléter la section "Versions utilisées" du `README.md` (Python et bibliothèques) sur la machine de consultation.
- Vérifier que le chemin `C:\Users\ettaz\OneDrive\Documents\Labidprojet\VLA_VRW` est accessible depuis la machine où les scripts sont relancés.
- Le fichier `.gitignore` contient une ligne à corriger : `results/*.npz.vscode/` (fusion accidentelle de deux motifs).

## Vérifications effectuées

- Présence et lisibilité de tous les scripts `src/*.py`.
- Présence des fichiers de résultats CSV et des figures dans `results/`.
- Cohérence de l'arborescence : `src/`, `results/`, `reports/`, `README.md`.
- État Git : branche `main`, remote configuré, historique propre (3 commits).

## Non inclus dans ce dépôt

- Données brutes SEED-VLA / SEED-VRW (2,57 Go, usage pédagogique, non redistribuables).
- Secrets, mots de passe ou données personnelles : aucun n'est présent dans le dépôt.
