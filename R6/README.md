
# Projet R6 — Adaptation entre sujets

## Objectif

Prédire les valeurs PERCLOS à partir de l’EEG, puis comparer un modèle sans adaptation avec un alignement simple et une calibration.

## Données

Les données SEED-VLA / SEED-VRW sont fournies par l’enseignant. Elles restent dans `Labidprojet/VLA_VRW` et ne sont pas incluses dans ce dépôt. Ne pas les redistribuer ni les publier.

## Préparation effectuée

- Retrait des 24 premières secondes.
- Fenêtres EEG de 8 secondes.
- Retrait des 3 premières valeurs PERCLOS.
- Calcul des caractéristiques DE sur 18 canaux et 5 bandes de fréquence.
- Les caractéristiques calculées sont enregistrées dans `results/processed/`, ignoré par Git.

## Installation

Avec Python installé, installer les bibliothèques nécessaires :

    python -m pip install mne scipy numpy scikit-learn matplotlib

## Relancer les analyses

Depuis le dossier `projet_R6`, exécuter dans cet ordre :

    python src/extract_all.py
    python src/baseline.py
    python src/baseline_alignement.py
    python src/check_calibration.py
    python src/extension_calibration.py
    python src/plot_comparison.py

Les scripts `baseline.py`, `baseline_alignement.py` et `check_calibration.py` produisent les résultats des premières comparaisons. `extension_calibration.py` teste l’extension avec les labels PERCLOS du début. `plot_comparison.py` crée la figure des deux méthodes de base.

## Versions utilisées

- Python 3.13.17
- mne 1.13.2
- scipy 1.17.0
- numpy 2.4.1
- scikit-learn 1.8.0
- matplotlib 3.10.8

## Contenu du dépôt

| Élément | Rôle |
|---------|------|
| `src/` | Scripts Python d'extraction, de modélisation et de visualisation |
| `results/` | Résultats produits (CSV, figures PNG, caractéristiques `.npz`) |
| `reports/` | Rapports intermédiaires (carte de reproductibilité, extension) |
| `CR.md` | Compte rendu détaillé du projet |
| `.gitignore` | Fichiers exclus du dépôt (données brutes, résultats intermédiaires) |

## Comment consulter ce projet

1. Lire le `CR.md` pour une vue d'ensemble du travail réalisé.
2. Consulter `reports/Carte1.md` pour la démarche de reproductibilité et `reports/extension.md` pour l'extension de calibration.
3. Examiner les scripts dans `src/` pour comprendre chaque étape du pipeline.
4. Ouvrir les fichiers CSV dans `results/` pour voir les résultats par sujet.
5. Les données brutes (`.edf`, `.mat`) ne sont pas dans ce dépôt : elles restent dans `Labidprojet/VLA_VRW` et ne doivent pas être redistribuées.
