# Optimisations CPU et pistes pour le support

## Réutiliser les distances exactes

Le pipeline calcule les distances de validation une fois pour l’échelle et
le seuil. Il réutilise dans l’évaluation OOD les distances des lignes
bénignes déjà calculées pour l’ID. Dans le test synthétique à 39 variables
avec 2 500 références, 1 500 requêtes de validation, 1 800 requêtes ID dont
600 partagées et 2 500 requêtes OOD supplémentaires, le temps CPU de cette
phase est passé de **9,14 s à 6,62 s**. Les distances et les échelles
étaient identiques. C’est une mesure locale sur une fixture gaussienne.

Les sorties `predictions.csv`, `split_manifest.json` et `metrics.json` du
smoke test avec trois classificateurs correspondent octet pour octet aux
sorties antérieures pour les voisins exacts, MiniBatchKMeans et e-means.
Les 73 tests passent avec Python 3.12.14 et les dépendances CPU verrouillées.

## Quoi mesurer ensuite

| Piste | Test et garde-fou |
| --- | --- |
| Recherche exhaustive compilée | `NearestNeighbors(algorithm="brute")` a traité les 5 800 requêtes gaussiennes en **0,070 s** sur un thread après préparation des vecteurs. Le plus grand écart absolu était d’environ `3,55e-15` sur ces requêtes. Sur un contrôle à très courte distance, les valeurs sont passées de `2,49e-9` à `8,43e-8`. Avant d’en faire une référence, vérifier doublons, quasi-doublons, ex æquo et ensembles acceptés autour du seuil. [scikit-learn](https://scikit-learn.org/stable/modules/neighbors.html), [notes numériques de Faiss](https://github.com/facebookresearch/faiss/wiki/Implementation-notes) |
| Échantillonnage des CSV | Sur 500 000 rangs SHA-256 synthétiques, remplacer l’inversion des octets en Python par l’opposé d’un entier non signé lu en big-endian a pris **0,80 s** contre **2,32 s** pour le calcul des rangs et la sélection au tas. Les 1 000 lignes retenues étaient identiques. Mesurer ensuite le gain avec lecture et parsing CSV inclus. Pour répéter un split entre méthodes, un échantillon local indexé par digest des sources, seed et taille évite aussi de reparcourir les fichiers. |
| Support par covariance régularisée | Comparer la distance de Mahalanobis minimale aux deux classes connues, avec covariance régularisée apprise sur train. Le calcul par requête reste indépendant du nombre de lignes train. Vérifier les variables corrélées et les classes multimodales sur la fixture du groupe rare, puis comparer aux voisins avec le même classificateur et les seuils gelés en validation ID. [Lee et al., NeurIPS 2018](https://papers.neurips.cc/paper_files/paper/2018/hash/abdeb6f575ac5c6676b747bca8d09cc2-Abstract.html), [Ledoit et Wolf](https://doi.org/10.1016/S0047-259X(03)00096-4) |
| Alerte et atypicité | Comparer une règle de revue par verdict binaire, avec un budget d’abstentions fixé en validation ID, à la marge et au support global. Garder les probabilités et verdicts binaires pour isoler le rejet. Vérifier simultanément les alertes correctes retenues, les erreurs acceptées, le rappel et les fausses alertes. La couverture réalisée sous changement de sous-type reste une mesure empirique. [Selective Classification Under Distribution Shifts](https://arxiv.org/abs/2405.05160), [préprint 2026 sur la couverture par classe](https://arxiv.org/abs/2607.18088) |

Les chronos excluent la lecture des vraies données, l’entraînement des
classificateurs et l’écriture des rapports. Les mesures publiques suivent
les [critères CPU](CPU_RUN_DECISION.md) sur le poste qui possède les CSV.

Les [essais reproductibles des variantes](SUPPORT_EXPERIMENTS.md) donnent
les mesures de parité des moteurs et les résultats du rejet par verdict.
