---
title: "Prédiction du PERCLOS à partir de l'EEG : reproduction partielle et simplifiée d'une adaptation inter-sujets (projet R6)"
author: "Étudiant ingénieur, EPISEN (UPEC) — nom à préciser"
date: "Décembre 2026"
subject: "Projet R6 — Adaptation entre sujets"
keywords: "EEG, PERCLOS, détection de la fatigue, adaptation de domaine, Ridge, alignement simple, calibration par sujet, SEED-VLA, SEED-VRW, reproduction partielle"
lang: "fr"
geometry: "margin=2.5cm"
fontsize: "11pt"
mainfont: "DejaVu Sans"
toc: true
toc-depth: 3
number-sections: true
linkcolor: "blue"
urlcolor: "blue"
---

\clearpage

# Résumé

La détection de la fatigue du conducteur par électroencéphalographie (EEG) constitue un enjeu de sécurité routière majeur. Les modèles entraînés sur des données de laboratoire peinent cependant à généraliser sur des enregistrements réalisés en conditions réelles, en raison du décalage de domaine (domain shift) entre scénarios et entre sujets. L'article de Luo et al. (2024) propose la méthode CS2DA (Cross-Scenario and Cross-Subject Domain Adaptation) et publie deux jeux de données, SEED-VLA et SEED-VRW, avec des repères de performance (PCC et RMSE) pour un SVR sans adaptation et pour CS2DA.

Ce rapport présente le projet R6, une **reproduction partielle et simplifiée** de ce travail sur les mêmes données SEED-VLA / SEED-VRW. Contrairement à l'article de référence, nous n'implémentons **pas** CS2DA. Nous utilisons un modèle de régression **Ridge** (α = 1,0), un **alignement simple** (standardisation par personne) et une **calibration par sujet** sur les 20 % premières fenêtres étiquetées. Nous évaluons la prédiction du PERCLOS (indicateur de somnolence compris entre 0 et 1) sur 14 enregistrements en conditions réelles (`real`), entraînés sur 20 enregistrements de laboratoire (`lab`).

Nos résultats réels, issus des scripts et fichiers CSV présents dans le dépôt, montrent un RMSE moyen de 0,183 et une corrélation de Pearson moyenne de 0,235 pour le Ridge sans adaptation sur l'ensemble des fenêtres. Avec l'alignement simple, le RMSE moyen s'établit à 0,176 et la corrélation moyenne à 0,251. La calibration supervisée sur les 20 % premières fenêtres ramène le RMSE moyen à 0,185 et la corrélation moyenne à 0,228 sur les 80 % restantes de test. Ces valeurs ne sont pas directement comparables aux repères de l'article (SVR sans adaptation : PCC 0,5236 / RMSE 0,2106 ; CS2DA règle Max : PCC 0,6636 / RMSE 0,1365), car notre approche et notre protocole diffèrent substantiellement.

**Mots-clés :** EEG, PERCLOS, détection de la fatigue, adaptation de domaine, Ridge, alignement simple, calibration par sujet, SEED-VLA, SEED-VRW, reproduction partielle.

\clearpage

# Sommaire

\tableofcontents

\clearpage

# 1. Introduction

## 1.1 Contexte et motivation

La fatigue au volant constitue un facteur de risque majeur dans les accidents de la route. Elle diminue le temps de réaction, réduit la capacité d'attention et altère le jugement du conducteur, augmentant ainsi la probabilité d'accidents graves. Contrairement à l'alcoolémie, la fatigue est difficile à mesurer objectivement en temps réel avec des dispositifs simples et non intrusifs.

L'électroencéphalographie (EEG) offre une voie prometteuse pour la détection objective de la fatigue. Les signaux EEG reflètent l'activité cérébrale et présentent des modifications caractéristiques lors des états de somnolence, notamment une augmentation de l'activité dans les bandes basse fréquence (delta, theta) et une diminution de l'activité alpha. Cependant, l'acquisition de données EEG en conditions réelles de conduite est coûteuse, complexe et peu répandue. La majorité des études existantes reposent sur des simulateurs de conduite en laboratoire, ce qui limite la généralisabilité des modèles aux situations réelles.

Le PERCLOS (Percentage of Eyelid Closure) est un indicateur physiologique de somnolence largement utilisé, mesuré à partir du suivi oculaire. Il représente le pourcentage de temps durant lequel les paupières sont fermées sur une fenêtre donnée. Prédire le PERCLOS à partir de l'EEG permettrait d'estimer le niveau de fatigue du conducteur sans s'appuyer uniquement sur des caméras oculaires.

## 1.2 Problématique scientifique

Les modèles de détection de la fatigue entraînés sur des données de laboratoire souffrent de deux difficultés principales :

1. **Rareté des données réelles** : peu d'enregistrements EEG existent en conditions de conduite réelles.
2. **Variations inter-sujets et inter-scénarios** : l'activité EEG varie d'un individu à l'autre et d'un contexte à l'autre (laboratoire vs monde réel), créant un décalage de domaine qui dégrade les performances des modèles lorsqu'ils sont appliqués à de nouveaux sujets ou à de nouveaux scénarios.

L'article de Luo et al. (2024) adresse ce problème en proposant la méthode CS2DA, une méthode d'adaptation de domaine inter-scenario et inter-sujet, et en publiant les jeux de données SEED-VLA (laboratoire) et SEED-VRW (conditions réelles).

## 1.3 Objectifs du projet R6

Le projet R6 s'inspire du cadre de Luo et al. (2024) mais en propose une **reproduction partielle et simplifiée**. Les objectifs sont les suivants :

1. Mettre en place une pipeline complète d'extraction de caractéristiques EEG à partir des fichiers bruts (.edf et .mat) des jeux SEED-VLA et SEED-VRW.
2. Entraîner un modèle de régression Ridge sur les données de laboratoire (`lab`) et l'évaluer sur les données en conditions réelles (`real`).
3. Tester un **alignement simple** (standardisation par personne) pour atténuer les variations inter-sujets.
4. Tester une **calibration par sujet** utilisant les 20 % premières fenêtres étiquetées de chaque sujet `real`.
5. Produire des résultats quantitatifs (RMSE et corrélation de Pearson) par sujet et en moyenne.
6. Rendre le dépôt reproductible (scripts, documentation, compte rendu).

**Contraintes assumées :** nous n'implémentons **pas** CS2DA. Nous n'utilisons pas d'apprentissage adverse, ni de maximum mean discrepancy (MMD), ni de réseaux de neurones profonds pour l'adaptation de domaine. Notre approche repose sur des modèles linéaires simples et des procédures de normalisation élémentaires.

## 1.4 Contributions et limites du présent rapport

Ce rapport présente :
- Une description détaillée des données SEED-VLA et SEED-VRW utilisées.
- La méthode de référence CS2DA telle que décrite dans l'article de Luo et al. (2024), avec ses repères publiés.
- La méthode réellement implémentée dans le projet R6 (Ridge, alignement simple, calibration par sujet).
- Le protocole expérimental et les scripts associés.
- Les résultats réels obtenus, issus des fichiers CSV du dépôt.
- Une discussion et des limites clairement identifiées.

Ce rapport ne prétend **pas** reproduire CS2DA ni atteindre les performances publiées dans l'article de Luo et al. (2024). Les valeurs de l'article sont citées uniquement comme repères bibliographiques.

\clearpage

# 2. État de l'art et travaux connexes

## 2.1 Détection de la fatigue par EEG

La détection de la fatigue par EEG est un domaine de recherche actif dans l'ingénierie biomédicale et la sécurité des transports. Plusieurs études ont démontré que l'activité cérébrale, mesurée par EEG, contient des informations pertinentes sur l'état de vigilance du conducteur.

Parmi les approches antérieures, on retrouve :
- L'analyse des bandes de fréquence EEG (delta, theta, alpha, beta, gamma) pour détecter la somnolence.
- L'utilisation de caractéristiques de complexité du signal (entropie différentielle, entropie d'approximation).
- La classification binaire (fatigué / non fatigué) ou la régression continue (prédiction d'un indice de somnolence tel que le PERCLOS).

Cependant, la plupart de ces travaux sont menés en laboratoire avec des simulateurs de conduite, et peu d'entre eux abordent explicitement le problème de l'adaptation entre sujets et entre scénarios.

## 2.2 L'article de référence : Luo et al. (2024)

Luo Y., Liu W., Li H., Lu Y., Lu B.-L. (2024). *A Cross-scenario and Cross-subject Domain Adaptation Method for Driving Fatigue Detection*. Janvier 2024.

Cet article propose une méthode nommée **CS2DA** (Cross-Scenario and Cross-Subject Domain Adaptation) et publie deux jeux de données EEG :
- **SEED-VLA** : enregistrements en laboratoire (20 sujets).
- **SEED-VRW** : enregistrements en conditions réelles (14 sujets).

L'objectif est de prédire le PERCLOS à partir de l'EEG, en utilisant les données de laboratoire pour compléter les données réelles. L'article rapporte des résultats de référence pour un SVR sans adaptation et pour CS2DA.

## 2.3 La méthode CS2DA

CS2DA combine plusieurs composantes :
- **Apprentissage adverse** : un discriminateur adverse est utilisé pour extraire des caractéristiques communes entre sujets dans un même scénario, rendant les représentations invariantes à l'identité du sujet.
- **Multikernel Maximum Mean Discrepancy (MMD)** : une distance entre distributions est minimisée pour réduire les écarts entre les scénarios (laboratoire vs conditions réelles).
- **MMD conditionnelle multikernel** : une contrainte supplémentaire exploite les informations de label pour aligner les distributions conditionnelles.
- **Sept règles de fusion** : les prédictions de plusieurs modèles ou règles sont combinées pour améliorer la robustesse.

## 2.4 Autres approches d'adaptation de domaine

L'article cite et compare plusieurs méthodes d'adaptation de domaine, notamment :
- **SVR source-only** : modèle entraîné uniquement sur les données source (laboratoire), sans adaptation.
- **TCA, DANN, ADDA, WGANDA** : méthodes d'adaptation de domaine basées sur l'analyse des composantes principales, les réseaux adverses, etc.
- **CS2DA** : la méthode proposée par les auteurs, qui atteint les meilleures performances selon leurs expériences.

Ces méthodes sont citées à titre de contexte. Notre projet n'implémente aucune de ces approches complexes.

\clearpage

# 3. Données SEED-VLA et SEED-VRW

## 3.1 Présentation des jeux de données

Les données utilisées dans ce projet proviennent des jeux SEED-VLA et SEED-VRW, décrits dans l'article de Luo et al. (2024) et fournis par l'enseignant via FileSender.

| Élément | Détail |
|---------|--------|
| Scénarios | `lab` (laboratoire) et `real` (conditions réelles) |
| Nombre d'enregistrements laboratoire | 20 sujets |
| Nombre d'enregistrements real | 14 sujets |
| Fichiers EEG | Format `.edf` |
| Échantillonnage EEG | 300 Hz (vérifié) |
| Fichiers PERCLOS | Format `.mat`, variable `perclos` |
| Valeurs PERCLOS | Continues, comprises entre 0 et 1 |
| Canaux EEG | 18 électrodes |
| Organisation | `lab/EEG`, `lab/perclos`, `real/EEG`, `real/perclos` |
| Taille totale observée | ~2,57 Go, 72 fichiers, 6 dossiers |

Les canaux EEG utilisés sont les 18 électrodes suivantes : Fp1, Fp2, F7, F3, F4, Fz, F8, T3, C3, C4, Cz, T4, T5, P3, P4, T6, O1, O2. Les fichiers EDF contiennent également des canaux supplémentaires (dont `Trigger`), qui ne sont pas utilisés dans notre pipeline.

## 3.2 Protocole d'acquisition

Les données proviennent d'expériences de conduite (simulée en laboratoire et réelle) durant lesquelles l'EEG et le suivi oculaire (PERCLOS) ont été enregistrés simultanément. Les notes accompagnant les données recommandent de retirer la période initiale d'enregistrement (par exemple les 24 premières secondes), qui correspond à la mise en place du matériel plutôt qu'à l'expérience elle-même.

Lorsque l'EEG et le suivi oculaire ne se terminent pas exactement au même moment, il est conseillé de tronquer les signaux à la durée la plus courte entre les deux pour garantir la synchronisation.

## 3.3 Organisation des fichiers

Dans le dossier `Labidprojet/VLA_VRW/` :

```
lab/
  EEG/   (fichiers 1.edf à 20.edf)
  perclos/ (fichiers 1.mat à 20.mat)
real/
  EEG/   (fichiers 1.edf à 14.edf)
  perclos/ (fichiers 1.mat à 14.mat)
```

Chaque fichier EEG `.edf` est apparié avec un fichier PERCLOS `.mat` du même numéro. Les scripts d'extraction (`src/extract_all.py`, `src/extract_all_psd.py`) parcourent ces dossiers et produisent des fichiers de caractéristiques `.npz` dans `results/processed/` et `results/processed_psd/`.

## 3.4 Licence et restrictions de diffusion

Les données SEED-VLA / SEED-VRW sont fournies à usage pédagogique uniquement, sous les conditions des producteurs. Elles ne doivent **pas** être redistribuées ni déposées sur un espace public. En conséquence :
- Les fichiers bruts (`.edf`, `.mat`) ne sont pas inclus dans le dépôt Git `projet_R6`.
- Le dossier `data/` du dépôt est volontairement vide (les données restent dans `Labidprojet/VLA_VRW`).
- Le fichier `.gitignore` exclut les données brutes et les caractéristiques intermédiaires.

\clearpage

# 4. Méthode de référence de l'article Luo et al. (2024)

## 4.1 Architecture de CS2DA

CS2DA est une méthode d'apprentissage profond destinée à l'adaptation de domaine. Elle prend comme entrée des caractéristiques EEG extraites de fenêtres temporelles et produit une prédiction du PERCLOS. L'architecture comporte un extracteur de caractéristiques communes, un régresseur source, un régresseur cible, et des discriminateurs adverses.

## 4.2 Apprentissage adverse

L'apprentissage adverse est utilisé pour extraire des caractéristiques observées communément entre différents sujets au sein d'un même scénario. Un discriminateur tente de distinguer l'origine (sujet ou scénario) des caractéristiques, tandis que l'extracteur tente de le tromper, rendant ainsi les représentations invariantes à ces facteurs de variation.

## 4.3 Multikernel Maximum Mean Discrepancy (MMD)

La méthode MMD mesure la distance entre les distributions de probabilité des domaines source et cible. Dans CS2DA, un multikernel MMD est appliqué pour minimiser les écarts entre les scénarios (laboratoire et conditions réelles), alignant ainsi les distributions marginales des caractéristiques.

## 4.4 MMD conditionnelle multikernel

Une contrainte MMD conditionnelle multikernel est ajoutée pour mieux exploiter les informations de label. Contrairement au MMD standard qui aligne les distributions marginales, le MMD conditionnel aligne les distributions conditionnelles sachant les labels, ce qui est pertinent pour des tâches de régression supervisée.

## 4.5 Règles de fusion des prédictions

L'article propose sept règles de fusion pour agréger les prédictions : SOTO, All, Sum, Max, Pro, SoftMax, et une septième variante. Ces règles permettent de combiner les sorties de plusieurs modèles ou fenêtres pour obtenir une prédiction finale plus robuste.

## 4.6 Repères publiés (Table 6 de l'article)

Selon la Table 6 de l'article de Luo et al. (2024), pour des modèles inter-sujets utilisant les données de laboratoire pour augmenter les données en conditions réelles, les repères publiés sont :

| Méthode (article Luo et al., 2024) | PCC | RMSE |
|------------------------------------|-----|------|
| SVR sans adaptation (source-only) | 0,5236 | 0,2106 |
| CS2DA avec la règle Max | 0,6636 | 0,1365 |

**Ces valeurs sont des repères publiés dans l'article. Ce ne sont pas nos résultats.** Elles sont citées à titre de comparaison bibliographique uniquement.

\clearpage

# 5. Méthode réellement implémentée dans le projet R6

## 5.1 Présentation générale de notre approche

Notre projet est une **reproduction partielle et simplifiée**. Nous n'avons **pas implémenté CS2DA**. Nous utilisons :

- Un modèle de régression **Ridge** (α = 1,0) avec standardisation (`StandardScaler` de scikit-learn).
- Un **alignement simple** : chaque sujet est standardisé indépendamment (moyenne et écart-type par personne) avant l'entraînement ou le test.
- Une **calibration par sujet** : pour chaque sujet `real`, les 20 % premières fenêtres (avec leurs labels PERCLOS) servent à calibrer ou ré-entraîner le modèle, et les 80 % restantes servent au test.

Ces choix sont motivés par la simplicité d'implémentation, la interprétabilité des modèles linéaires, et les ressources de calcul disponibles.

## 5.2 Extraction des caractéristiques EEG

Le prétraitement est implémenté dans `src/extract_all.py`. Les étapes sont les suivantes :

1. **Lecture du fichier EEG** : `mne.io.read_raw_edf` lit le fichier `.edf` avec préchargement différé (`preload=False`).
2. **Sélection des canaux** : les 18 canaux EEG pertinents sont sélectionnés par nom (pattern `EEG <electrode> `).
3. **Vérification** : exactement 18 canaux doivent être trouvés, sinon le fichier est ignoré avec un message d'avertissement.
4. **Lecture du PERCLOS** : le fichier `.mat` associé est chargé avec `scipy.io.loadmat`, et la variable `perclos` est extraite.
5. **Retrait des 24 premières secondes** : les premiers échantillons EEG correspondant à 24 secondes sont ignorés.
6. **Retrait des 3 premières valeurs PERCLOS** : ces valeurs correspondent aux 24 premières secondes divisées par la taille de fenêtre (8 secondes).
7. **Fenêtrage** : le signal est découpé en fenêtres de 8 secondes (2 400 échantillons à 300 Hz).
8. **Filtrage par bande** : pour chacune des 5 bandes (delta, theta, alpha, beta, gamma), un filtre Butterworth d'ordre 4 en passe-bande est appliqué (`sosfiltfilt` pour un filtrage sans distorsion de phase).
9. **Calcul de l'entropie différentielle (DE)** : pour chaque bloc de fenêtre, la variance du signal filtré est calculée, puis la DE est obtenue par `de = 0.5 * log(2 * pi * e * variance)`.
10. **Assemblage** : les caractéristiques des 5 bandes sont concatenées, produisant 90 caractéristiques par fenêtre (18 canaux × 5 bandes).
11. **Sauvegarde** : les matrices X (caractéristiques) et y (labels PERCLOS) sont sauvegardées dans des fichiers `.npz` dans `results/processed/`.

Une variante basée sur le periodogramme (PSD) est implémentée dans `src/extract_all_psd.py`, produisant des caractéristiques dans `results/processed_psd/`.

## 5.3 Modèle de régression Ridge

Le modèle Ridge est une régression linéaire avec régularisation L2. Dans notre implémentation :
- `alpha = 1,0` (force de régularisation par défaut de scikit-learn).
- Pipeline : `StandardScaler()` suivi de `Ridge(alpha=1.0)`.
- Entraînement sur l'ensemble des sujets `lab` concaténés.
- Prédiction sur chaque sujet `real` individuellement.

Script : `src/baseline.py`  
Résultat : `results/baseline_sans_adaptation.csv`

### 5.3.1 Recherche de l'hyperparamètre alpha par validation croisée

La force de régularisation `alpha` du modèle Ridge n'a pas été fixée arbitrairement. Une recherche d'hyperparamètre a été réalisée sur les données `lab` uniquement, par validation croisée groupée par sujet (Leave-One-Subject-Out : chaque pli laisse un sujet entier de côté pour la validation, les fenêtres d'un même sujet ne se retrouvent jamais à la fois dans l'entraînement et la validation de ce pli).

**Protocole :**
- Données : uniquement les 20 sujets `lab` (aucune donnée `real` n'intervient dans ce choix).
- Méthode : `GroupKFold(n_splits=20)` avec l'identifiant de sujet comme groupe.
- Pour chaque pli : la pipeline `StandardScaler + Ridge(alpha)` est ajustée uniquement sur les données d'entraînement du pli (standardisation calculée sur l'entraînement du pli seulement, puis appliquée à la validation du pli).
- Métrique de sélection : RMSE moyen sur les plis de validation (plus bas = mieux).
- Alphas testés : 0,01 ; 0,1 ; 1,0 ; 10,0 ; 100,0.

**Résultats de la validation croisée sur lab :**

| alpha | RMSE moyen CV | Corrélation moyenne CV | Sujets |
|-------|--------------|------------------------|--------|
| 0,01 | 0,2562 | 0,1754 | 20 |
| 0,1 | 0,2562 | 0,1754 | 20 |
| 1,0 | 0,2557 | 0,1759 | 20 |
| 10,0 | 0,2511 | 0,1808 | 20 |
| **100,0** | **0,2299** | **0,2128** | 20 |

**Sélection :** `alpha = 100,0` (RMSE moyen CV minimal). Ce choix est basé uniquement sur les données `lab`. Les sujets `real` n'ont servi qu'à l'évaluation finale, jamais à la sélection de l'hyperparamètre.

**Limite :** ce gain est une amélioration observée dans cette expérience. Aucun test de significativité statistique n'a été effectué pour comparer alpha = 100 avec alpha = 1,0.

Script : `src/ridge_alpha_search.py`  
Résultat : `results/ridge_alpha_search.csv`

## 5.4 Alignement simple (standardisation par personne)

L'alignement simple consiste à standardiser les caractéristiques de chaque sujet indépendamment avant de les réunir pour l'apprentissage. Cela atténue les variations d'amplitude et d'offset entre sujets.

Procédure :
1. Pour chaque sujet `lab` : calculer la moyenne et l'écart-type par caractéristique, standardiser, puis concatener tous les sujets standardisés.
2. Entraîner un Ridge (α = 1,0) sur ces données lab alignées.
3. Pour chaque sujet `real` : standardiser ses caractéristiques indépendamment (sans utiliser ses labels PERCLOS), puis prédire avec le modèle entraîné.

Script : `src/baseline_alignement.py`  
Résultat : `results/baseline_alignement.csv`

## 5.5 Calibration par sujet (20 % premières fenêtres)

Deux variantes de calibration sont testées :

### 5.5.1 Calibration non supervisée (alignement sur 20 %)

Pour chaque sujet `real` :
- Les 20 % premières fenêtres servent à calculer la moyenne et l'écart-type pour l'alignement du reste du sujet.
- Les 80 % restantes servent au test.
- Le modèle sans adaptation et le modèle aligné sont comparés sur ces 80 %.

Script : `src/check_calibration.py`  
Résultat : `results/calibration_check.csv`

### 5.5.2 Calibration supervisée (extension)

Pour chaque sujet `real` :
- Les 20 % premières fenêtres (avec leurs labels PERCLOS) sont ajoutées aux données d'entraînement lab.
- Le modèle est ré-entraîné sur `lab + début real étiqueté`.
- Les 80 % restantes servent au test.

Script : `src/extension_calibration.py`  
Résultat : `results/extension_calibration.csv`

## 5.6 Variantes MLP (complémentaires)

Des expériences complémentaires utilisent un perceptron multicouche (`MLPRegressor` de scikit-learn) avec :
- Deux couches cachées : 64 et 32 neurones.
- Régularisation L2 : `alpha = 0,001`.
- Nombre maximal d'itérations : 300.
- Graine aléatoire fixe : `random_state = 0`.

Ces expériences utilisent les caractéristiques basées sur le periodogramme (PSD) extraites par `src/extract_all_psd.py`. Elles sont présentées à titre indicatif et ne constituent pas le cœur du projet.

## 5.7 Distinction explicite avec CS2DA

| Élément | Article Luo et al. (2024) | Notre projet R6 |
|---------|---------------------------|-----------------|
| Modèle principal | CS2DA (réseau de neurones profond, apprentissage adverse, MMD) | Ridge (régression linéaire régularisée) |
| Adaptation de domaine | CS2DA complète (adversarial, MMD, MMD conditionnel) | Alignement simple (standardisation par personne) |
| Calibration | Non décrite de manière identique | Calibration par sujet sur les 20 % premières fenêtres étiquetées |
| Données | SEED-VLA / SEED-VRW | SEED-VLA / SEED-VRW (mêmes données) |
| Objectif | Démontrer la supériorité de CS2DA | Comparer Ridge, alignement simple et calibration |

**Nous n'avons pas implémenté CS2DA.** Les résultats de l'article (PCC 0,6636 / RMSE 0,1365 pour CS2DA) ne sont pas atteints par notre approche, ce qui est attendu compte tenu de la simplicité de notre modèle.

\clearpage

# 6. Protocole expérimental

## 6.1 Séparation apprentissage / test

- **Apprentissage (train)** : tous les 20 sujets du scénario `lab`.
- **Test** : chacun des 14 sujets du scénario `real`, évalué individuellement.
- Pas de validation croisée inter-sujet `real` : chaque sujet `real` est un test indépendant.
- Les labels PERCLOS des sujets `real` sont réservés exclusivement à l'évaluation ; ils n'interviennent jamais dans l'entraînement du modèle de base ni dans l'alignement non supervisé.

## 6.2 Pré-traitement détaillé des signaux

Les étapes de pré-traitement sont identiques pour toutes les expériences (sauf la variante PSD) :

| Étape | Paramètre | Justification |
|-------|-----------|---------------|
| Retrait période initiale | 24 secondes | Période d'initialisation non expérimentale |
| Retrait labels initiaux | 3 premières valeurs PERCLOS | Correspondance avec les 24 s retirées |
| Taille de fenêtre | 8 secondes (2 400 échantillons à 300 Hz) | Unité d'observation standard |
| Filtrage | Butterworth ordre 4, passe-bande | Isolation des bandes de fréquence |
| Bandes | Delta 1–3, Theta 4–7, Alpha 8–13, Beta 14–30, Gamma 31–50 Hz | Bandes classiques EEG |
| Caractéristique | Entropie différentielle (DE) | Mesure de la complexité du signal |
| Nombre de caractéristiques | 90 par fenêtre | 18 canaux × 5 bandes |

## 6.3 Métriques d'évaluation

Deux métriques sont utilisées pour chaque sujet `real` :

1. **RMSE (Root Mean Squared Error)** : mesure l'erreur moyenne de prédiction. Plus bas est mieux.
   $$\text{RMSE} = \sqrt{\frac{1}{n} \sum_{i=1}^{n} (y_i - \hat{y}_i)^2}$$

2. **Corrélation de Pearson (PCC)** : mesure la relation linéaire entre les valeurs réelles et prédites. Plus haut est mieux.
   $$r = \frac{\sum (y_i - \bar{y})(\hat{y}_i - \bar{\hat{y}})}{\sqrt{\sum (y_i - \bar{y})^2 \sum (\hat{y}_i - \bar{\hat{y}})^2}}$$

Les moyennes sont calculées sur les 14 sujets `real`, chaque sujet ayant le même poids.

## 6.4 Scripts et réplicabilité

Tous les scripts sont situés dans `src/` et peuvent être réexécutés dans l'ordre suivant :

```bash
python src/extract_all.py
python src/baseline.py
python src/baseline_alignement.py
python src/check_calibration.py
python src/extension_calibration.py
python src/plot_comparison.py
```

Les scripts MLP utilisent `results/processed_psd/` (généré par `extract_all_psd.py`) :

```bash
python src/extract_all_psd.py
python src/mlp_comparison.py
python src/mlp_check_calibration.py
python src/mlp_extension_calibration.py
python src/plot_mlp.py
```

Les fichiers de caractéristiques intermédiaires (`.npz`) sont gitignorés et doivent être régénérés par `extract_all.py` avant d'exécuter les scripts de modélisation.

## 6.5 Environnement technique et dépendances

Les bibliothèques Python requises sont :
- `mne` : lecture des fichiers EDF
- `scipy` : chargement des fichiers .mat, filtrage, statistiques
- `numpy` : manipulation de tableaux
- `scikit-learn` : Ridge, StandardScaler, MLPRegressor, métriques
- `matplotlib` : génération des figures

Commande d'installation :
```bash
python -m pip install mne scipy numpy scikit-learn matplotlib
```

Les versions exactes utilisées doivent être complétées dans le README après installation sur la machine de consultation.

\clearpage

# 7. Résultats obtenus dans le projet R6

Tous les valeurs ci-dessous sont des **moyennes sur les 14 sujets real**, calculées à partir des fichiers CSV présents dans `results/`. Les résultats de l'article de Luo et al. (2024) sont présentés séparément à la section 8.2 et ne sont **pas** des résultats de notre expérience.

## 7.1 Ridge sans adaptation (toutes fenêtres)

Fichier source : `results/baseline_sans_adaptation.csv`  
Script : `src/baseline.py`

| Sujet | Fenêtres | RMSE | Corrélation |
|-------|----------|------|-------------|
| features_real_1 | 623 | 0,147 | 0,233 |
| features_real_10 | 782 | 0,089 | -0,043 |
| features_real_11 | 859 | 0,158 | 0,464 |
| features_real_12 | 360 | 0,377 | 0,045 |
| features_real_13 | 440 | 0,121 | 0,275 |
| features_real_14 | 819 | 0,176 | -0,132 |
| features_real_2 | 855 | 0,138 | 0,240 |
| features_real_3 | 244 | 0,154 | 0,312 |
| features_real_4 | 651 | 0,168 | 0,757 |
| features_real_5 | 676 | 0,272 | 0,571 |
| features_real_6 | 902 | 0,122 | -0,051 |
| features_real_7 | 647 | 0,255 | -0,099 |
| features_real_8 | 696 | 0,199 | 0,180 |
| features_real_9 | 691 | 0,186 | 0,543 |

**Moyennes sur 14 sujets :**
- RMSE moyen : **0,183**
- Corrélation moyenne : **0,235**

### 7.1.1 Ridge sans adaptation avec alpha = 100 (sélectionné par CV sur lab)

Fichier source : `results/ridge_best_alpha_sans.csv`  
Script : `src/ridge_best_alpha.py`

| Sujet | Fenêtres | RMSE | Corrélation |
|-------|----------|------|-------------|
| features_real_1 | 623 | 0,132 | 0,232 |
| features_real_10 | 782 | 0,083 | -0,066 |
| features_real_11 | 859 | 0,160 | 0,469 |
| features_real_12 | 360 | 0,353 | 0,081 |
| features_real_13 | 440 | 0,136 | 0,291 |
| features_real_14 | 819 | 0,161 | -0,091 |
| features_real_2 | 855 | 0,142 | 0,237 |
| features_real_3 | 244 | 0,143 | 0,341 |
| features_real_4 | 651 | 0,158 | 0,761 |
| features_real_5 | 676 | 0,272 | 0,544 |
| features_real_6 | 902 | 0,101 | 0,012 |
| features_real_7 | 647 | 0,246 | -0,176 |
| features_real_8 | 696 | 0,179 | 0,276 |
| features_real_9 | 691 | 0,177 | 0,595 |

**Moyennes sur 14 sujets (alpha = 100) :**
- RMSE moyen : **0,1745**
- Corrélation moyenne : **0,2505**

**Comparaison avec alpha = 1,0 (baseline actuelle) :**
- RMSE : 0,183 → 0,1745 (amélioration de 0,0085)
- Corrélation : 0,235 → 0,2505 (amélioration de 0,0155)

Ce gain est une amélioration observée dans cette expérience. Aucun test de significativité statistique n'a été effectué pour comparer alpha = 100 avec alpha = 1,0. L'alpha = 100 a été sélectionné uniquement sur les données `lab` par validation croisée groupée par sujet ; les sujets `real` ont servi uniquement à l'évaluation finale.

## 7.2 Ridge avec alignement simple (toutes fenêtres)

Fichier source : `results/baseline_alignement.csv`  
Script : `src/baseline_alignement.py`

| Sujet | Fenêtres | RMSE | Corrélation |
|-------|----------|------|-------------|
| features_real_1 | 623 | 0,088 | 0,198 |
| features_real_10 | 782 | 0,090 | 0,129 |
| features_real_11 | 859 | 0,170 | 0,570 |
| features_real_12 | 360 | 0,360 | 0,145 |
| features_real_13 | 440 | 0,159 | 0,151 |
| features_real_14 | 819 | 0,165 | -0,100 |
| features_real_2 | 855 | 0,089 | 0,320 |
| features_real_3 | 244 | 0,127 | 0,320 |
| features_real_4 | 651 | 0,233 | 0,591 |
| features_real_5 | 676 | 0,274 | 0,534 |
| features_real_6 | 902 | 0,121 | -0,209 |
| features_real_7 | 647 | 0,237 | -0,073 |
| features_real_8 | 696 | 0,138 | 0,442 |
| features_real_9 | 691 | 0,206 | 0,493 |

**Moyennes sur 14 sujets :**
- RMSE moyen : **0,176**
- Corrélation moyenne : **0,251**

### 7.2.1 Ridge avec alignement simple avec alpha = 100 (sélectionné par CV sur lab)

Fichier source : `results/ridge_best_alpha_aligne.csv`  
Script : `src/ridge_best_alpha.py`

| Sujet | Fenêtres | RMSE | Corrélation |
|-------|----------|------|-------------|
| features_real_1 | 623 | 0,087 | 0,206 |
| features_real_10 | 782 | 0,088 | 0,117 |
| features_real_11 | 859 | 0,170 | 0,569 |
| features_real_12 | 360 | 0,359 | 0,150 |
| features_real_13 | 440 | 0,156 | 0,189 |
| features_real_14 | 819 | 0,164 | -0,082 |
| features_real_2 | 855 | 0,089 | 0,319 |
| features_real_3 | 244 | 0,126 | 0,313 |
| features_real_4 | 651 | 0,234 | 0,592 |
| features_real_5 | 676 | 0,274 | 0,544 |
| features_real_6 | 902 | 0,118 | -0,196 |
| features_real_7 | 647 | 0,235 | -0,057 |
| features_real_8 | 696 | 0,138 | 0,444 |
| features_real_9 | 691 | 0,205 | 0,509 |

**Moyennes sur 14 sujets (alpha = 100) :**
- RMSE moyen : **0,1745**
- Corrélation moyenne : **0,2584**

**Comparaison avec alpha = 1,0 (baseline actuelle) :**
- RMSE : 0,176 → 0,1745 (amélioration de 0,0015)
- Corrélation : 0,251 → 0,2584 (amélioration de 0,0074)

Ce gain est une amélioration observée dans cette expérience. Aucun test de significativité statistique n'a été effectué pour comparer alpha = 100 avec alpha = 1,0. L'alpha = 100 a été sélectionné uniquement sur les données `lab` par validation croisée groupée par sujet ; les sujets `real` ont servi uniquement à l'évaluation finale.

## 7.3 Calibration sur les 80 % restantes (alignement 20 %)

Fichier source : `results/calibration_check.csv`  
Script : `src/check_calibration.py`

| Sujet | RMSE sans | Corr sans | RMSE calibration | Corr calibration |
|-------|-----------|-----------|------------------|------------------|
| features_real_1 | 0,158 | 0,241 | 0,111 | 0,185 |
| features_real_10 | 0,078 | 0,045 | 0,168 | 0,133 |
| features_real_11 | 0,154 | 0,300 | 0,125 | 0,364 |
| features_real_12 | 0,417 | -0,021 | 0,327 | -0,110 |
| features_real_13 | 0,120 | 0,120 | 0,212 | 0,065 |
| features_real_14 | 0,189 | -0,003 | 0,183 | -0,067 |
| features_real_2 | 0,147 | 0,241 | 0,124 | 0,278 |
| features_real_3 | 0,164 | 0,259 | 0,129 | 0,034 |
| features_real_4 | 0,171 | 0,783 | 0,226 | 0,509 |
| features_real_5 | 0,297 | 0,559 | 0,276 | 0,463 |
| features_real_6 | 0,128 | 0,066 | 0,147 | -0,097 |
| features_real_7 | 0,223 | -0,272 | 0,236 | -0,082 |
| features_real_8 | 0,200 | 0,192 | 0,125 | 0,420 |
| features_real_9 | 0,182 | 0,418 | 0,167 | 0,479 |

**Moyennes sur 14 sujets (sur les 80 % de test) :**
- RMSE sans calibration : **0,188**
- Corrélation sans calibration : **0,209**
- RMSE avec alignement 20 % : **0,183**
- Corrélation avec alignement 20 % : **0,184**

### 7.3.1 Calibration sur les 80 % restantes avec alpha = 100 (sélectionné par CV sur lab)

Fichier source : `results/ridge_best_alpha_cal.csv`  
Script : `src/ridge_best_alpha.py`

| Sujet | Fenêtres test | RMSE | Corrélation | Fenêtres cal |
|-------|--------------|------|-------------|--------------|
| features_real_1 | 499 | 0,138 | 0,229 | 124 |
| features_real_10 | 626 | 0,079 | 0,044 | 156 |
| features_real_11 | 688 | 0,161 | 0,323 | 171 |
| features_real_12 | 288 | 0,382 | -0,053 | 72 |
| features_real_13 | 352 | 0,122 | 0,135 | 88 |
| features_real_14 | 656 | 0,185 | 0,019 | 163 |
| features_real_2 | 684 | 0,149 | 0,238 | 171 |
| features_real_3 | 196 | 0,148 | 0,248 | 48 |
| features_real_4 | 521 | 0,154 | 0,789 | 130 |
| features_real_5 | 541 | 0,301 | 0,514 | 135 |
| features_real_6 | 722 | 0,114 | 0,111 | 180 |
| features_real_7 | 518 | 0,211 | -0,154 | 129 |
| features_real_8 | 557 | 0,158 | 0,285 | 139 |
| features_real_9 | 553 | 0,177 | 0,501 | 138 |

**Moyennes sur 14 sujets (sur les 80 % de test, alpha = 100) :**
- RMSE sans calibration : **0,188**
- Corrélation sans calibration : **0,209**
- RMSE avec calibration supervisée : **0,1771**
- Corrélation avec calibration supervisée : **0,2307**

**Comparaison avec alpha = 1,0 (baseline actuelle) :**
- RMSE avec calibration : 0,185 → 0,1771 (amélioration de 0,0079)
- Corrélation avec calibration : 0,228 → 0,2307 (amélioration de 0,0027)

Ce gain est une amélioration observée dans cette expérience. Aucun test de significativité statistique n'a été effectué pour comparer alpha = 100 avec alpha = 1,0. L'alpha = 100 a été sélectionné uniquement sur les données `lab` par validation croisée groupée par sujet ; les sujets `real` et les 80 % de test n'ont jamais servi à choisir les paramètres.

## 7.4 Calibration supervisée (lab + 20 % début real étiqueté)

Fichier source : `results/extension_calibration.csv`  
Script : `src/extension_calibration.py`

| Sujet | RMSE sans | Corr sans | RMSE calibration | Corr calibration |
|-------|-----------|-----------|------------------|------------------|
| features_real_1 | 0,158 | 0,241 | 0,149 | 0,231 |
| features_real_10 | 0,078 | 0,045 | 0,087 | 0,047 |
| features_real_11 | 0,154 | 0,300 | 0,160 | 0,307 |
| features_real_12 | 0,417 | -0,021 | 0,405 | -0,011 |
| features_real_13 | 0,120 | 0,120 | 0,111 | 0,119 |
| features_real_14 | 0,189 | -0,003 | 0,206 | -0,001 |
| features_real_2 | 0,147 | 0,241 | 0,144 | 0,240 |
| features_real_3 | 0,164 | 0,259 | 0,158 | 0,258 |
| features_real_4 | 0,171 | 0,783 | 0,157 | 0,783 |
| features_real_5 | 0,297 | 0,559 | 0,302 | 0,554 |
| features_real_6 | 0,128 | 0,066 | 0,135 | 0,070 |
| features_real_7 | 0,223 | -0,272 | 0,209 | -0,075 |
| features_real_8 | 0,200 | 0,192 | 0,173 | 0,194 |
| features_real_9 | 0,182 | 0,418 | 0,191 | 0,471 |

**Moyennes sur 14 sujets (sur les 80 % de test) :**
- RMSE sans calibration : **0,188**
- Corrélation sans calibration : **0,209**
- RMSE avec calibration supervisée : **0,185**
- Corrélation avec calibration supervisée : **0,228**

La calibration supervisée réduit légèrement le RMSE moyen (0,188 → 0,185) et augmente la corrélation moyenne (0,209 → 0,228), mais l'effet varie selon les sujets et n'est pas toujours positif.

## 7.5 Variantes MLP basées sur le periodogramme (PSD)

Des expériences complémentaires avec un MLP (`MLPRegressor`, 64-32 neurones) ont été réalisées sur des caractéristiques PSD. Les fichiers sources sont :
- `results/mlp_psd_comparison.csv`
- `results/mlp_psd_check_calibration.csv`
- `results/mlp_psd_extension_calibration.csv`

Ces résultats sont présentés à titre indicatif et ne constituent pas le cœur du projet R6.

## 7.6 Tableaux complets de résultats

Les tableaux complets par sujet sont reproduits dans l'Annexe C. Tous les fichiers CSV sont lisibles dans le dossier `results/` du dépôt.

## 7.7 Figures générées

Les figures suivantes ont été générées par les scripts et sont présentes dans `results/figures/` :

### Figure 1 — Comparaison des méthodes de base (Ridge)

**Figure 1.** Comparaison du RMSE et de la corrélation de Pearson entre le modèle Ridge sans adaptation et le modèle Ridge avec alignement simple, pour les 14 sujets `real`. Source : `results/figures/comparaison_methodes.png`.

![Comparaison des méthodes de base (RMSE et corrélation par sujet real)](results/figures/comparaison_methodes.png)

### Figure 2 — Tracé des valeurs PERCLOS (fichier lab 1)

**Figure 2.** Évolution des valeurs PERCLOS pour l'enregistrement `real/perclos/1.mat` (fichier lab 1), montrant les 597 valeurs numériques extraites. Source : `results/perclos_lab_1.png`.

![Évolution des valeurs PERCLOS — fichier lab 1](results/perclos_lab_1.png)

## 7.8 Tableau récapitulatif des moyennes

| Approche | RMSE moyen | Corrélation moyenne | Source | Alpha |
|----------|------------|---------------------|--------|-------|
| Ridge sans adaptation (toutes fenêtres) | 0,183 | 0,235 | `results/baseline_sans_adaptation.csv` | 1,0 |
| Ridge sans adaptation (toutes fenêtres) | 0,1745 | 0,2505 | `results/ridge_best_alpha_sans.csv` | 100 |
| Ridge avec alignement simple (toutes fenêtres) | 0,176 | 0,251 | `results/baseline_alignement.csv` | 1,0 |
| Ridge avec alignement simple (toutes fenêtres) | 0,1745 | 0,2584 | `results/ridge_best_alpha_aligne.csv` | 100 |
| Alignement 20 % (sur 80 % test) | 0,183 | 0,184 | `results/calibration_check.csv` | 1,0 |
| Calibration supervisée 20 % (sur 80 % test) | 0,185 | 0,228 | `results/extension_calibration.csv` | 1,0 |
| Calibration supervisée 20 % (sur 80 % test) | 0,1771 | 0,2307 | `results/ridge_best_alpha_cal.csv` | 100 |

Les résultats avec alpha = 100 ont été obtenus après sélection de l'hyperparamètre par validation croisée groupée par sujet sur les données `lab` uniquement. Les sujets `real` ont servi exclusivement à l'évaluation finale. Aucun test de significativité statistique n'a été effectué pour comparer alpha = 100 avec alpha = 1,0 ; les gains présentés sont des améliorations observées dans cette expérience.

\clearpage

# 8. Discussion

## 8.1 Interprétation des résultats du projet R6

Nos résultats montrent plusieurs tendances :

1. **L'alignement simple améliore légèrement les performances** : la corrélation moyenne passe de 0,235 à 0,251 et le RMSE moyen de 0,183 à 0,176. Cela suggère que la standardisation par personne atténue une partie des variations inter-sujets.

2. **La calibration supervisée a un effet modéré** : sur les 80 % de test, la corrélation passe de 0,209 à 0,228 et le RMSE de 0,188 à 0,185. L'amélioration est faible et sujet-dépendant. Certains sujets bénéficient nettement de la calibration (ex. subject 1, 8, 9), tandis que d'autres voient leurs performances se dégrader ou stagner (ex. subject 12, 14).

3. **Les corrélations restent modestes** : avec une moyenne maximale de 0,251, nos modèles expliquent une part limitée de la variance du PERCLOS. Cela s'explique par la simplicité du modèle Ridge linéaire, qui ne capture pas les relations non linéaires complexes entre EEG et somnolence.

4. **Grande variabilité inter-sujet** : les performances varient fortement d'un sujet à l'autre (RMSE de 0,089 à 0,377 pour le Ridge sans adaptation), confirmant l'importance de l'adaptation inter-sujet.

## 8.2 Comparaison avec les repères de l'article Luo et al. (2024)

Le tableau ci-dessous présente les repères de l'article et nos résultats, mais **ces deux ensembles ne sont pas directement comparables** :

| Approche | RMSE | Corrélation (PCC) | Source |
|----------|------|-------------------|--------|
| SVR sans adaptation (repère article) | 0,2106 | 0,5236 | Luo et al. 2024, Table 6 |
| CS2DA règle Max (repère article) | 0,1365 | 0,6636 | Luo et al. 2024, Table 6 |
| Ridge sans adaptation (notre projet) | 0,183 | 0,235 | `results/baseline_sans_adaptation.csv` |
| Ridge avec alignement simple (notre projet) | 0,176 | 0,251 | `results/baseline_alignement.csv` |
| Calibration supervisée 20 % (notre projet) | 0,185 | 0,228 | `results/extension_calibration.csv` |

**Écarts à interpréter avec prudence :**
- Notre RMSE sans adaptation (0,183) est inférieur au RMSE du SVR sans adaptation de l'article (0,2106), mais notre corrélation (0,235) est bien inférieure au PCC du SVR (0,5236). Cette apparente contradiction s'explique par des protocoles différents, des jeux de données éventuellement traités différemment, et des métriques qui capturent des aspects différents de la performance.
- Nous n'atteignons **pas** les performances de CS2DA (PCC 0,6636 / RMSE 0,1365), ce qui est attendu car nous n'utilisons pas d'apprentissage adverse, de MMD, ni de réseaux de neurones profonds.

**Aucune valeur de l'article n'est présentée comme résultat de notre expérience.**

## 8.3 Analyse par sujet

L'analyse par sujet révèle des comportements hétérogènes :
- Certains sujets sont bien prédits (ex. subject 4 avec corrélation 0,757 en Ridge sans adaptation).
- D'autres sont mal prédits (ex. subject 12 avec RMSE 0,377 et corrélation proche de 0).
- Les corrélations négatives observées pour certains sujets (ex. subject 6, 7, 10, 14) indiquent que le modèle prédit parfois dans le sens inverse de la réalité, ce qui est préoccupant pour une application pratique.

Cette variabilité justifie l'intérêt de l'adaptation inter-sujet, mais notre approche simple ne suffit pas à la résoudre de manière satisfaisante.

## 8.4 Limites de la comparaison inter-méthodes

La comparaison entre notre projet et l'article de Luo et al. (2024) est limitée par :
- Des modèles différents (Ridge linéaire vs CS2DA profond).
- Des protocoles d'adaptation différents (alignement simple vs adaptation de domaine complexe).
- Des traitements de données potentiellement différents (fenêtrage, caractéristiques, normalisation).
- L'absence de test statistique de significativité dans notre projet.

Aucune conclusion sur la supériorité ou l'infériorité absolue ne peut être tirée de cette comparaison non directe.

\clearpage

# 9. Limites du projet

1. **Modèle simple** : Ridge linéaire ne capture pas les relations non linéaires entre EEG et PERCLOS.
2. **Pas d'implémentation de CS2DA** : nous n'avons pas reproduit la méthode d'adaptation de domaine de l'article (apprentissage adverse, MMD, règles de fusion).
3. **Protocole de calibration partiel** : seuls les 20 % premières fenêtres sont utilisés pour la calibration.
4. **Données non publiques** : les données brutes SEED-VLA / SEED-VRW ne sont pas dans le dépôt (usage pédagogique), ce qui limite la reproductibilité indépendante sans l'autorisation de l'enseignant.
5. **Pas de test statistique** : aucune analyse de significativité n'a été effectuée pour comparer les méthodes entre elles.
6. **Chemins en dur** : les scripts d'extraction utilisent un chemin absolu (`C:\Users\ettaz\OneDrive\...`), ce qui limite la portabilité sur d'autres machines.
7. **Figures incluses dans ce rapport** : les figures de `results/figures/` sont intégrées dans ce document pour illustration.

\clearpage

# 10. Conclusion

Le projet R6 constitue une reproduction partielle et simplifiée du travail de Luo et al. (2024) sur les données SEED-VLA / SEED-VRW. Nous avons mis en place une pipeline complète d'extraction de caractéristiques EEG (entropie différentielle sur 18 canaux, 5 bandes, fenêtres de 8 s) et d'évaluation par sujet de la prédiction du PERCLOS.

Nos résultats montrent qu'un modèle Ridge simple, combiné à un alignement par personne et à une calibration supervisée sur les premières fenêtres, permet d'obtenir des performances modestes (RMSE ≈ 0,18, corrélation ≈ 0,23–0,25) sur 14 sujets en conditions réelles. Ces valeurs sont inférieures aux repères publiés dans l'article (CS2DA : PCC 0,6636, RMSE 0,1365), ce qui est attendu compte tenu de la simplicité de notre approche et de l'absence d'implémentation de CS2DA.

Ce travail valide la faisabilité d'une telle pipeline et laisse ouverte la possibilité d'implémenter CS2DA ou d'autres méthodes d'adaptation de domaine dans des travaux futurs. Le dépôt Git `projet_R6` contient tous les scripts, résultats et documentation nécessaires à la reproduction de nos expériences (sous réserve d'avoir accès aux données brutes fournies par l'enseignant).

\clearpage

# 11. Références

1. Luo Y., Liu W., Li H., Lu Y., Lu B.-L. (2024). *A Cross-scenario and Cross-subject Domain Adaptation Method for Driving Fatigue Detection*. Janvier 2024. Données SEED-VLA et SEED-VRW. Repères : Table 6 (SVR PCC 0,5236 / RMSE 0,2106 ; CS2DA Max PCC 0,6636 / RMSE 0,1365).

2. Fichiers sources du projet R6 (dépôt `projet_R6`, branche `main`) :
   - `src/extract_all.py` — extraction des caractéristiques
   - `src/baseline.py` — Ridge sans adaptation
   - `src/baseline_alignement.py` — Ridge avec alignement simple
   - `src/check_calibration.py` — alignement sur 20 % début
   - `src/extension_calibration.py` — calibration supervisée
   - `results/baseline_sans_adaptation.csv`
   - `results/baseline_alignement.csv`
   - `results/calibration_check.csv`
   - `results/extension_calibration.csv`
   - `reports/Carte1.md` — carte de reproductibilité
   - `reports/extension.md` — rapport d'extension
   - `CR.md` — compte rendu détaillé
   - `README.md` — notice d'installation et d'exécution

\clearpage

# 12. Annexes

## Annexe A — Paramètres détaillés de l'extraction de caractéristiques

| Paramètre | Valeur |
|-----------|--------|
| Échantillonnage EEG | 300 Hz |
| Durée fenêtre | 8 secondes (2 400 échantillons) |
| Nombre de canaux | 18 |
| Nombre de bandes | 5 |
| Bandes de fréquence | Delta 1–3, Theta 4–7, Alpha 8–13, Beta 14–30, Gamma 31–50 Hz |
| Type de filtre | Butterworth, ordre 4, passe-bande |
| Méthode de filtrage | `sosfiltfilt` (filtre avant-arrière, zéro distorsion de phase) |
| Caractéristique | Entropie différentielle (DE) |
| Formule DE | 0.5 × ln(2 × π × e × variance) |
| Nombre de caractéristiques par fenêtre | 90 (18 × 5) |
| Retrait période initiale | 24 secondes |
| Retrait labels PERCLOS initiaux | 3 premières valeurs |

## Annexe B — Étapes de traitement du signal

1. Lecture du fichier `.edf` avec MNE (`preload=False`, `verbose="ERROR"`).
2. Sélection des 18 canaux EEG par nom.
3. Vérification : exactement 18 canaux trouvés.
4. Lecture du fichier `.mat` associé avec `scipy.io.loadmat`.
5. Extraction de la variable `perclos`.
6. Retrait des 3 premières valeurs PERCLOS.
7. Calcul de l'indice de début : 24 secondes × fréquence d'échantillonnage.
8. Extraction du signal EEG sur la durée retenue.
9. Découpage en fenêtres de 8 secondes.
10. Pour chaque bande de fréquence : filtrage, calcul de la variance par fenêtre, calcul de la DE.
11. Concaténation des 5 bandes → 90 caractéristiques.
12. Sauvegarde dans un fichier `.npz` (X, y).

## Annexe C — Tableaux exhaustifs de résultats par sujet

### C.1 Ridge sans adaptation (toutes fenêtres)

Source : `results/baseline_sans_adaptation.csv`

| Sujet | Fenêtres | RMSE | Corrélation |
|-------|----------|------|-------------|
| 1 | 623 | 0,147 | 0,233 |
| 2 | 855 | 0,138 | 0,240 |
| 3 | 244 | 0,154 | 0,312 |
| 4 | 651 | 0,168 | 0,757 |
| 5 | 676 | 0,272 | 0,571 |
| 6 | 902 | 0,122 | -0,051 |
| 7 | 647 | 0,255 | -0,099 |
| 8 | 696 | 0,199 | 0,180 |
| 9 | 691 | 0,186 | 0,543 |
| 10 | 782 | 0,089 | -0,043 |
| 11 | 859 | 0,158 | 0,464 |
| 12 | 360 | 0,377 | 0,045 |
| 13 | 440 | 0,121 | 0,275 |
| 14 | 819 | 0,176 | -0,132 |

### C.2 Ridge avec alignement simple (toutes fenêtres)

Source : `results/baseline_alignement.csv`

| Sujet | Fenêtres | RMSE | Corrélation |
|-------|----------|------|-------------|
| 1 | 623 | 0,088 | 0,198 |
| 2 | 855 | 0,089 | 0,320 |
| 3 | 244 | 0,127 | 0,320 |
| 4 | 651 | 0,233 | 0,591 |
| 5 | 676 | 0,274 | 0,534 |
| 6 | 902 | 0,121 | -0,209 |
| 7 | 647 | 0,237 | -0,073 |
| 8 | 696 | 0,138 | 0,442 |
| 9 | 691 | 0,206 | 0,493 |
| 10 | 782 | 0,090 | 0,129 |
| 11 | 859 | 0,170 | 0,570 |
| 12 | 360 | 0,360 | 0,145 |
| 13 | 440 | 0,159 | 0,151 |
| 14 | 819 | 0,165 | -0,100 |

### C.3 Calibration sur les 80 % restantes (alignement 20 %)

Source : `results/calibration_check.csv`

| Sujet | RMSE sans | Corr sans | RMSE cal | Corr cal |
|-------|-----------|-----------|----------|----------|
| 1 | 0,158 | 0,241 | 0,111 | 0,185 |
| 2 | 0,147 | 0,241 | 0,124 | 0,278 |
| 3 | 0,164 | 0,259 | 0,129 | 0,034 |
| 4 | 0,171 | 0,783 | 0,226 | 0,509 |
| 5 | 0,297 | 0,559 | 0,276 | 0,463 |
| 6 | 0,128 | 0,066 | 0,147 | -0,097 |
| 7 | 0,223 | -0,272 | 0,236 | -0,082 |
| 8 | 0,200 | 0,192 | 0,125 | 0,420 |
| 9 | 0,182 | 0,418 | 0,167 | 0,479 |
| 10 | 0,078 | 0,045 | 0,168 | 0,133 |
| 11 | 0,154 | 0,300 | 0,125 | 0,364 |
| 12 | 0,417 | -0,021 | 0,327 | -0,110 |
| 13 | 0,120 | 0,120 | 0,212 | 0,065 |
| 14 | 0,189 | -0,003 | 0,183 | -0,067 |

### C.4 Calibration supervisée (lab + 20 % début real)

Source : `results/extension_calibration.csv`

| Sujet | RMSE sans | Corr sans | RMSE cal | Corr cal |
|-------|-----------|-----------|----------|----------|
| 1 | 0,158 | 0,241 | 0,149 | 0,231 |
| 2 | 0,147 | 0,241 | 0,144 | 0,240 |
| 3 | 0,164 | 0,259 | 0,158 | 0,258 |
| 4 | 0,171 | 0,783 | 0,157 | 0,783 |
| 5 | 0,297 | 0,559 | 0,302 | 0,554 |
| 6 | 0,128 | 0,066 | 0,135 | 0,070 |
| 7 | 0,223 | -0,272 | 0,209 | -0,075 |
| 8 | 0,200 | 0,192 | 0,173 | 0,194 |
| 9 | 0,182 | 0,418 | 0,191 | 0,471 |
| 10 | 0,078 | 0,045 | 0,087 | 0,047 |
| 11 | 0,154 | 0,300 | 0,160 | 0,307 |
| 12 | 0,417 | -0,021 | 0,405 | -0,011 |
| 13 | 0,120 | 0,120 | 0,111 | 0,119 |
| 14 | 0,189 | -0,003 | 0,206 | -0,001 |

## Annexe D — Détails de reproduction

### D.1 Chemins d'accès

Les scripts d'extraction utilisent un chemin absolu codé en dur :
```
C:\Users\ettaz\OneDrive\Documents\Labidprojet\VLA_VRW
```
Ce chemin doit exister sur la machine où les scripts sont exécutés. Les résultats sont écrits dans le dossier `results/` relatif au répertoire de travail `projet_R6`.

### D.2 Ordre d'exécution recommandé

```
1. python src/extract_all.py        # génère results/processed/*.npz
2. python src/baseline.py           # génère results/baseline_sans_adaptation.csv
3. python src/baseline_alignement.py # génère results/baseline_alignement.csv
4. python src/check_calibration.py  # génère results/calibration_check.csv
5. python src/extension_calibration.py # génère results/extension_calibration.csv
6. python src/plot_comparison.py    # génère results/figures/comparaison_methodes.png
```

### D.3 Dépendances

- Python 3.x
- mne, scipy, numpy, scikit-learn, matplotlib

### D.4 Exclusions Git

Le fichier `.gitignore` exclut :
- `data/*` (données brutes, sauf `data/*.py`)
- `results/processed/` et `results/processed_psd/` (caractéristiques intermédiaires)
- `*.edf`, `*.mat`, `*.npz` (fichiers de données)
- `.vscode/` (configuration IDE)

## Annexe E — Extraits de code significatifs

### E.1 Extrait de `src/baseline.py`

```python
from pathlib import Path
import csv
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from sklearn.metrics import root_mean_squared_error
from scipy.stats import pearsonr

dossier = Path("results/processed")
fichiers_lab = sorted(dossier.glob("features_lab_*.npz"))
fichiers_real = sorted(dossier.glob("features_real_*.npz"))

X_lab = []
y_lab = []
for fichier in fichiers_lab:
    donnees = np.load(fichier)
    X_lab.append(donnees["X"])
    y_lab.append(donnees["y"])

X_train = np.concatenate(X_lab)
y_train = np.concatenate(y_lab)

modele = make_pipeline(StandardScaler(), Ridge(alpha=1.0))
modele.fit(X_train, y_train)
```

### E.2 Extrait de `src/baseline_alignement.py`

```python
def standardiser(X):
    moyenne = X.mean(axis=0)
    ecart_type = X.std(axis=0)
    ecart_type[ecart_type == 0] = 1
    return (X - moyenne) / ecart_type
```

### E.3 Extrait de `src/extension_calibration.py`

```python
n_cal = max(1, int(0.2 * len(y)))
X_cal, y_cal = X[:n_cal], y[:n_cal]
X_test, y_test = X[n_cal:], y[n_cal:]

modele_cal = Ridge(alpha=1.0)
modele_cal.fit(
    np.concatenate([X_lab, X_cal]),
    np.concatenate([y_lab, y_cal])
)
```

---

*Fin du rapport. Ce document est une source modifiable (Markdown). Aucune valeur de l'article de Luo et al. (2024) n'est présentée comme résultat de notre expérience. Notre travail est une reproduction partielle et simplifiée utilisant Ridge, un alignement simple et une calibration par sujet ; CS2DA n'a pas été implémenté.*
