# R6 — Reproduction du modèle CS2DA

Ce dossier contient une implémentation séparée du modèle CS2DA décrit par Luo et al. dans « A Cross-scenario and Cross-subject Domain Adaptation Method for Driving Fatigue Detection » (2024). Les essais Ridge/MLP précédents restent dans leur dossier. Les données EEG et PERCLOS originales restent dans VLA_VRW et ne sont pas copiées ici.

## Protocole implémenté

- Les 20 sujets SEED-VLA du laboratoire forment les domaines source étiquetés.
- Chaque pli laisse de côté un des 14 sujets SEED-VRW.
- Les 13 autres sujets réels forment les domaines cibles étiquetés d’entraînement.
- L’EEG du sujet test, sans ses labels PERCLOS, est fourni au discriminateur cible et à l’alignement MK-MMD. Ses labels ne servent qu’à calculer les scores après entraînement.
- Un extracteur commun alimente deux discriminateurs de domaine et trois régresseurs : source, cible et combiné.
- L’apprentissage combine les pertes de régression, les pertes adversariales avec gradient reversal, le MK-MMD et le CMMD.
- L’évaluation calcule les sept règles de fusion de l’article : Source Only, Target Only, All, Sum, Max, Proportion et SoftMax.
- Les résultats sont calculés pour chacun des 14 sujets réels et résumés par moyenne et écart-type du PCC et du RMSE.

## Préparation des données

L’article utilise 18 canaux, cinq bandes et des fenêtres de 8 secondes. Le README des données recommande de retirer le début de l’enregistrement — par exemple 24 secondes — et d’aligner les signaux en les tronquant à la durée la plus courte. Le script d’extraction :

1. retire 24 secondes et les trois labels PERCLOS correspondants ;
2. sélectionne les 18 électrodes dans l’ordre de l’article ;
3. applique un passe-bande Butterworth 0,1–70 Hz ;
4. calcule une période de Hann sur chaque fenêtre EEG de 8 secondes puis les DE delta, thêta, alpha, bêta et gamma ;
5. conserve le nombre commun de fenêtres EEG et PERCLOS.

L’article indique que le PERCLOS est lissé, sans donner le filtre ni sa largeur. Le réglage par défaut désactive donc le lissage. L’option --smooth-windows permet d’essayer une moyenne glissante ; sa largeur est exprimée en labels de 8 secondes et apparaît dans le manifeste.

Le dossier de données attendu est Documents/Labidprojet/VLA_VRW. Si les données sont ailleurs, définir la variable R6_DATA_ROOT ou utiliser --data-root. Les fichiers sources sont lus sur place ; les caractéristiques dérivées sont enregistrées dans ce dossier et exclues de Git.

## Installation et exécution complète

Depuis le dossier R6_CS2DA :

    python -m pip install -r requirements.txt
    python src/prepare_features.py
    python src/run_loso.py --features-dir results/features --epochs 20
    python src/plot_results.py

Pour lire les caractéristiques PSD/Hann déjà calculées dans le projet précédent sans les copier :

    python src/run_loso.py --features-dir "C:\Users\ettaz\OneDrive\Documents\Labidprojet\projet_R6\results\processed_psd"

Le script lit alors les fichiers existants et écrit les nouveaux résultats dans le dossier results de cette reproduction.

Options utiles :

- --device auto|cpu|cuda choisit le processeur.
- --epochs, --batch-size et --steps-per-epoch règlent la durée d’apprentissage.
- --width, --depth, --dropout, --learning-rate et --weight-decay règlent l’architecture et l’optimisation.
- --max-folds N lance uniquement les N premiers sujets, pour une première exécution.
- --verbose affiche la perte d’apprentissage à chaque époque.

## Paramètres et limites de reproductibilité

L’article donne les plages de recherche aléatoire, mais pas le nombre d’essais, les architectures finales retenues pour chaque module, les poids des pertes ni les noyaux exacts du MK-MMD. L’implémentation utilise donc une configuration fixe, documentée et située dans les plages publiées : deux couches cachées de 64 neurones, dropout 0,3, batch de 128, Adam à 1e-4, weight decay 1e-4 et cinq intervalles PERCLOS. Les noyaux RBF multi-échelles ont des poids égaux ; les pertes de régression, de domaine, MK-MMD et CMMD ont chacune un poids de 1 par défaut.

Les caractéristiques sont standardisées avec les données d’entraînement seulement : 20 sujets source et 13 sujets cibles. Le sujet test n’est pas utilisé pour calculer le scaler ; son EEG intervient uniquement dans l’adaptation non supervisée décrite plus haut.

Cette implémentation couvre le modèle CS2DA et son protocole LOSO, avec des décisions explicites là où l’article reste imprécis. Les scores obtenus constituent une reproduction méthodologique, pas la répétition exacte de l’entraînement des auteurs.

## Fichiers produits

- results/features/ : caractéristiques par sujet et manifeste de préparation, ignorés par Git.
- results/cs2da_loso_by_subject.csv : scores de chaque pli et de chaque règle de fusion.
- results/cs2da_loso_summary.csv : moyennes et écarts-types entre sujets.
- results/cs2da_run_config.json : paramètres et traitement du sujet test.
- results/cs2da_comparison.png : figure de comparaison avec les références de l’article.

## Références de l’article

Pour l’évaluation sur les sujets réels, le tableau 5 rapporte un PCC de 0,5236 ± 0,1551 pour le SVR source-only et de 0,6636 ± 0,1321 pour CS2DA Max. Le tableau 6 rapporte un RMSE de 0,2106 ± 0,0793 pour le SVR source-only et de 0,1365 ± 0,0689 pour CS2DA Max. La comparaison des scores reste sensible aux choix de prétraitement et d’apprentissage non détaillés dans l’article.

## Résultats de cette reproduction

Exécution complète du 8 décembre 2026 : 14 plis LOSO, 20 époques par pli, seed 0, CPU à un thread. Les valeurs sont des moyennes ± écarts-types entre sujets.

| Résultat | PCC (plus élevé = meilleur) | RMSE (plus bas = meilleur) |
|---|---:|---:|
| Article — SVR source-only | 0,5236 ± 0,1551 | 0,2106 ± 0,0793 |
| Article — CS2DA Max | 0,6636 ± 0,1321 | 0,1365 ± 0,0689 |
| Reproduction — CS2DA Max | 0,0243 ± 0,0957 | 0,1774 ± 0,0882 |
| Meilleur PCC de la reproduction — SoftMax | 0,0252 ± 0,0957 | 0,1765 ± 0,0886 |
| Meilleur RMSE de la reproduction — Source Only | 0,0069 ± 0,0889 | 0,1739 ± 0,0929 |

Cette exécution ne dépasse donc pas les résultats publiés : la corrélation est nettement plus faible et même le meilleur RMSE obtenu reste supérieur à celui de CS2DA Max dans l’article. Pour le sujet real 4, les prédictions sont constantes et le PCC est indéfini pour les sept règles de fusion ; le calcul des moyennes PCC l’ignore, tandis que les RMSE couvrent les 14 sujets. Les détails par sujet se trouvent dans `results/cs2da_loso_by_subject.csv` et les agrégats dans `results/cs2da_loso_summary.csv`.

Ce résultat valide l’exécution du pipeline implémenté, pas une reproduction numérique exacte des auteurs. Les paramètres finaux issus de leur recherche, les poids des pertes, le noyau MK-MMD et le lissage PERCLOS ne sont pas complètement spécifiés ; ici, le lissage PERCLOS est désactivé et une configuration fixe est utilisée.
