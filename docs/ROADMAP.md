# U-SHIELD — feuille de route après le checkpoint

État vérifié le 19 novembre 2026. Les dépendances ci-dessous déterminent l’ordre des prochains essais. Garder le calcul CPU, les données publiques en local et les expériences hors ligne.

## Point de départ

- La [PR #14](https://github.com/keynepekar/u-shield/pull/14) réunit le pipeline synthétique, le replay, l’inventaire ZIP, l’évaluateur commun et les comparatifs CPU. Les [critères des essais CPU](CPU_RUN_DECISION.md) fixent l’ordre des runs et les budgets.
- Les classificateurs binaires par défaut sont une **régression logistique** avec standardisation apprise sur train et une **forêt aléatoire de 50 arbres**. Les deux sont calibrés par sigmoïde sur une partition distincte avec l’estimateur gelé. Le pilote et le smoke test courant choisissent le seuil d’attaque sur validation ID. Le seuil à 0,5 reste associé aux anciens artefacts smoke. La démo CICIoT2023 montre la forêt. [Baselines](../src/ushield/evaluation/baselines.py), [politiques](../src/ushield/evaluation/policies.py)
- La distance au k-ième voisin d’entraînement estime le support utilisé pour produire l’opinion SL. La probabilité calibrée détermine le verdict binaire. Le rejet peut retenir ce verdict. Avec le mapping actuel, distance et rejet par u donnent le même ordre. Le pilote mesure donc un effet de la règle de support. La projection SL mérite sa propre ablation si elle doit contribuer à la décision. [Évaluation](https://github.com/keynepekar/u-shield/blob/e96b22d/docs/EVALUATION.md)
- Sur les trois seeds du split par fichiers avec ICMP réservé, la forêt seule signale 100 % des ICMP du pilote. Avec rejet par support, elle s’abstient sur 100 % des ICMP et 18,6 % du bénin en moyenne. Parler d’un coût en alertes retenues dans ce scénario. L’indépendance des captures reste à établir et les labels proviennent des dossiers. [Revue du pilote](https://github.com/keynepekar/u-shield/blob/e96b22d/docs/PILOT_REVIEW.md)

## Lots reprenables

### Ordre des prochains batchs

| Batch | Condition de départ | À lancer et à vérifier |
| --- | --- | --- |
| 1. Référence | ZIP ou sources préparées vérifiés sur le PC | Prétest CPU, puis ICMP réservé sur 16 CSV, seed 42, en file-disjoint. Vérifier le split contre les CSV et consigner tout écart face à la référence historique. [#18](https://github.com/keynepekar/u-shield/issues/18) |
| 2. Comparatifs CPU | Batch 1 vérifié | Sur le même split, comparer les trois classificateurs et exact, MiniBatchKMeans et e-means. Poursuivre sur UDP réservé, 68 CSV, seed 42 selon le budget. Consigner temps par phase, RAM et coûts du rejet. [#23](https://github.com/keynepekar/u-shield/issues/23) |
| 3. Matrice publique | Sources 68 CSV vérifiées et coût du premier run mesuré | Compléter les huit combinaisons de référence restantes. Recalculer les rapports de calibration, rejet et revue sur les artefacts existants. [#18](https://github.com/keynepekar/u-shield/issues/18) |
| 4. Exposition au sous-type | Sources gelées et référence reproduite | Le plan apparié est vérifiable sur fixture. Relier le plan aux runs et à la comparaison avant d’essayer un sous-type sur 68 CSV. [Protocole apparié](PAIRED_SUBTYPE.md) |

Les plafonds par processus et les critères des comparaisons CPU sont
définis à l’avance. [Critères des essais CPU](CPU_RUN_DECISION.md)

### A. Reproduire le pilote de référence

**Dépendance** — ZIP local vérifié ou CSV préparés et manifeste associé. **Périmètre** — référence ICMP et contrat d’artefacts.

Le replay et le recalcul des anciens et nouveaux smoke tests sont disponibles. Relancer ICMP file-disjoint seed 42 sur les sources vérifiées et comparer les comptes du run, indépendamment des chemins et horodatages. Les [commandes de préparation et de vérification](PUBLIC_PILOT.md) partent du ZIP attendu. Reporter les écarts dans le [ticket de reproduction #18](https://github.com/keynepekar/u-shield/issues/18).

**Livrable** — commandes et versions, run de référence avec manifeste et vérification des splits. La procédure d’accès aux données doit être reproductible sans publier les CSV ou les identifiants de lignes.

### B. Inventorier et élargir le jeu de données

**Dépendance** — aucune pour l’inventaire. A pour les nouveaux runs avec l’évaluateur commun. **Périmètre** — data/ et outil d’inventaire.

Le ZIP local a le SHA-256 attendu e211e878d2f39226ea3a854683f91ae6175b628807ee96eeecb7a04a36a28dbd. Son index contient **309 CSV**, dont **4 bénins** et **176 CSV de 12 sous-types DDoS**. Le pilote a échantillonné 1 000 lignes de chacun de 16 fichiers. L’inventaire lit le répertoire ZIP et fournit des noms de membres. L’extension expérimentale exige ensuite un audit des contenus.

| Étape | Sélection | Critère de passage |
| --- | --- | --- |
| B1 | 4 bénins + 27 ICMP + 16 SYN + 21 UDP, soit 68 fichiers | [Audit des indicateurs et UDP seed 42 documentés](EXPANDED_PILOT.md). Compléter ICMP et SYN seeds 42–44, UDP seeds 43–44 et les relevés CPU/RAM. |
| B2 | Candidats équilibrés entre nouvelles familles de profils, par exemple TCP, ACK Fragmentation et ICMP Fragmentation | Origine vérifiée au mieux, échantillonnage par fichier et chaque sous-type testé séparément. |
| B3 | Revue des 180 fichiers bénins ou DDoS | Documenter les cas peu représentés, notamment HTTP Flood et SlowLoris qui ont chacun un seul fichier. Les réserver à des analyses compatibles avec leur provenance. |

Lister membre, taille, CRC, schéma, label et justification, puis calculer SHA-256 des membres utilisés. Inspecter les groupes de capture à partir de la documentation et des métadonnées disponibles. À défaut d’un lien vérifié, garder le statut exploratoire par fichier. Exclure toute collision exacte entre partitions, y compris celles liées au sous-type réservé, avec une règle déterministe et des comptes par classe. Rapporter le déséquilibre des quatre fichiers bénins et les éventuelles exclusions induites par la séparation. Mesurer CPU, pic RAM et coût du support sur un budget fixé avant le run. Augmenter d’abord les fichiers, puis les lignes par fichier si le budget le permet. Les catégories DoS, reconnaissance et autres attaques peuvent faire l’objet d’un test de spécificité séparé avec vérité et périmètre explicités.

**Livrable** — inventaire dérivé, règles d’inclusion, matrice de provenance, manifeste daté et comparaison du coût par palier. [Documentation UNB](https://www.unb.ca/cic/datasets/iotdataset-2023.html), [article CICIoT2023](https://doi.org/10.3390/s23135941)

### C. Mesurer l’intérêt de l’abstention sur les runs existants

**Dépendance** — répertoires de runs vérifiés. Peut avancer en parallèle de A et B. **Périmètre** — évaluateur et rapport des politiques.

La comparaison à couverture égale est [documentée sur 16 CSV](MATCHED_COVERAGE.md) pour ICMP, SYN et UDP avec les seeds 42–44. Étendre le rapport à la série B1 lorsqu’elle est complète. Conserver les points indisponibles dus aux ex æquo et les résultats où l’abstention retient des alertes correctes.

Les [pistes de recherche](RESEARCH_IDEAS.md) documentent le diagnostic des scores
avant rejet, le coût des alertes retenues et les contrôles de généralisation.

Comparer forêt et logistique, chacune sans rejet, avec rejet par marge et avec rejet par support. Conserver la distance directe et l’évidence fixe comme contrôles du mécanisme. Réutiliser exactement les mêmes prédictions, exemples et partitions par comparaison. Baser les points de fonctionnement sur les seuils gelés en validation ID. Afficher côte à côte couverture, risque sur les verdicts rendus, rappel sur toutes les attaques, fausses alertes sur tous les bénins et abstentions par classe. Dans les courbes descriptives, traiter ensemble les scores égaux. Une courbe observée sur test ne sert pas à sélectionner un seuil. Si deux politiques atteignent des couvertures différentes, afficher les deux et signaler le domaine comparable. Reporter les plages par seed et par sous-type avant toute moyenne.

**Livrable** — tableau avec dénominateurs, courbes et script reproductible depuis des artefacts existants. Vérifier les cas sans verdict et distinguer abstention et faux négatif dans les comptes. [Geifman et El-Yaniv, NeurIPS 2017](https://arxiv.org/abs/1705.08500)

Le [rapport hors ligne](MATCHED_COVERAGE.md#rejection-costs-and-generalized-risk)
ajoute un risque généralisé, son aire et les coûts aux points comparés.

### D. Comparer sous-type connu et sous-type réservé

**Dépendance** — A et le gel des manifestes B1. **Périmètre** — protocole apparié et rapport.

Réserver les mêmes lignes et fichiers de test dans les deux conditions. A exclut le sous-type cible de tous les réglages et de l’apprentissage. B expose le modèle à ce sous-type en utilisant des fichiers distincts du test. Garder d’abord calibrage et validation communs sans la cible pour isoler l’effet de l’entraînement. Égaliser le budget de train en remplaçant des lignes d’attaques connues. Faire le test d’intégrité après constitution des deux partitions. Conserver le scénario « tous les types sont connus » comme comparaison ID séparée si la provenance et le nombre de fichiers le permettent. Ajouter au plus une baseline CPU tabulaire, par exemple HistGradientBoosting, une fois la comparaison de référence reproductible. Rapporter également Brier et log-loss sur les scores calibrés, sans recalibrer sur OOD.

**Livrable** — manifeste apparié, contrôle de fuite qui échoue sur une fixture contaminée, métriques par sous-type et comparaison à budget commun. [Calibration scikit-learn 1.9.1](https://scikit-learn.org/1.9/modules/calibration.html)

Le [plan apparié](PAIRED_SUBTYPE.md) et ses contrôles sont exécutables sur
fixture. La comparaison des modèles à partir de ce plan reste à câbler.

Le [comparatif CPU](CPU_CLASSIFIERS.md) prépare la baseline optionnelle
HistGradientBoosting et les commandes que le poste avec les CSV peut exécuter.

### E. Tester e-means si le support exact coûte trop cher

**Dépendance** — B1 pour le profil CPU, C pour la comparaison. **Périmètre** — expérience optionnelle, hors parcours d’installation principal.

e-means utilise des mini-lots et une moyenne mobile pour le **clustering non supervisé**. Le préprint soumis le 6 novembre 2026 mesure des gains de 10 à 45 fois sur GPU sur ses jeux d’embeddings. Le gain CPU et la qualité du rejet sur CICIoT2023 restent à mesurer. Tester d’abord le support par voisins exact puis une distance à des prototypes MiniBatchKMeans. Si la compression apporte un bénéfice, remplacer seulement l’algorithme qui apprend les prototypes par e-means. Figer le classificateur, apprendre les prototypes sur train, calibrer le support sur validation ID. Comparer le temps CPU de fit et de scoring, la RAM, les métriques par sous-type et la stabilité par seed. L’inertie du clustering reste un diagnostic. Inclure un contrôle d’un groupe rare, car une issue Faiss documente le déplacement de petits centres par la réactivation. Épingler la version réellement testée et vérifier la disponibilité CPU. Décider à l’avance du budget et des écarts de métriques acceptables.

**Livrable** — décision documentée avec résultats CPU ou motif du report. [Préprint e-means](https://arxiv.org/abs/2611.09501), [implémentation Faiss](https://github.com/facebookresearch/faiss/blob/14392c952788ca1d6980361cf01d1c8736afc4db/contrib/e_means/README.md), [licence MIT de Faiss](https://github.com/facebookresearch/faiss/blob/main/LICENSE), [issue Faiss #5907](https://github.com/facebookresearch/faiss/issues/5907), [MiniBatchKMeans](https://doi.org/10.1145/1772690.1772862)

Le [protocole CPU des prototypes](PROTOTYPE_SUPPORT.md) contient les
commandes de passation, le contrôle des petits groupes et les lectures utiles.
Les [critères des essais CPU](CPU_RUN_DECISION.md) fixent le budget et les
écarts à rapporter avant les nouveaux runs.

### F. Faire du dépôt une porte d’entrée claire

**Dépendance** — A et C pour les figures de résultats publics. Le [README](../README.md) inclut les parcours Linux/macOS et Windows et les liens vers les pilotes.

Le modèle visé est [Unlearning Audit Toolkit](https://github.com/keynepekar/unlearning-audit-toolkit) avec un parcours court, une reproduction et une section développement. Une figure de résultats traçable pourra suivre C. Garder les règles pour agents dans AGENTS.md, l’état historique dans STATUS.md, et le plan courant ici. Éviter les badges non vérifiés et les licences reprises par analogie. Avant tout déplacement de présentation, vérifier les liens et exclure les versions portant des identifiants étudiants. Le checkpoint du Drive enchaîne format des données, split, classificateur, voisins et opinion avant le replay. Pour la prochaine présentation, conserver ce fil et ajouter le tableau sélectif par sous-type avec les dénominateurs. [Support présenté sur Drive](https://drive.google.com/file/d/1qRuzmQ98do-tCsLgJUor8naLjfNnBROH/view)

**Livrable** — README avec quick start et carte du dépôt, liens vérifiés et règle de contribution commune.

## Passation entre agents

Au début de chaque lot, lire AGENTS.md et les documents liés. Préciser le lot, le SHA de départ et les fichiers touchés. Garder une branche par lot. À la fin, fournir la PR, les commandes réellement exécutées, les versions, les limites et l’emplacement des artefacts locaux. Étiqueter chaque résultat synthétique ou exploratoire public dans le rapport. La décision d’intégration s’appuie sur les contrôles et les résultats du lot.

Les références ont été consultées le 17 novembre 2026. La page X n’était pas accessible, et l’analyse e-means repose sur le préprint et les sources Faiss. L’article CICIoT2023 et le ZIP ont des conditions distinctes. Confirmer les conditions du ZIP avant toute redistribution. [Subjective Logic, Jøsang, 2016](https://doi.org/10.1007/978-3-319-42337-1)

