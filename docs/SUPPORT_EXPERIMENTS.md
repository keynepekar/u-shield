# Essais CPU des distances et du rejet

## Vérifier les moteurs de recherche exhaustive

Le benchmark compare `math.dist` du support Python, le mode `brute` de
scikit-learn et la distance euclidienne directe de SciPy `cdist`. Les trois
cherchent le cinquième voisin dans la même référence standardisée. Le
test numérique comporte 2 700 vecteurs train à 39 variables corrélées,
des groupes déséquilibrés et deux cas. Le cas mixte a 1 000 lignes de
validation et 1 200 de test. Le second rassemble 100 lignes de validation
et 120 de test autour de références dupliquées avec des perturbations
de l’ordre de `1e-10`. Les répétitions entre partitions sont intentionnelles
pour ce contrôle numérique, qui évalue uniquement le calcul des distances.
[Documentation SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.distance.cdist.html)

Le script rapporte les désaccords d’acceptation après calibration propre
à chaque moteur et lorsqu’on réutilise le seuil Python. La cible est
de 90 % en validation, avec toute égalité conservée. Sur les seeds 42–44
avec le seuil propre à chaque moteur, les résultats sont les suivants.

| Moteur | Cas mixte, décisions différentes / 1 200 | Quasi-doublons, décisions différentes / 120 |
| --- | ---: | ---: |
| scikit-learn `brute` | 0 à chaque seed | 27, 16, 14 |
| SciPy `cdist` par blocs | 0 à chaque seed | 0 à chaque seed |

Dans le cas mixte, le scoring `cdist` prend **0,13 s** contre **2,67 s**
en Python, en temps CPU médian sur les trois seeds et un thread. Les moteurs compilés reçoivent les
requêtes déjà standardisées. Le temps Python inclut la standardisation
des requêtes. Ce chronométrage indique l’ordre de grandeur de la phase
de recherche sur la fixture. Le profil du pilote mesure aussi les coûts
de préparation et de validation. Les écarts de distance près de zéro
peuvent changer les égalités et les rangs malgré une recherche exhaustive.
[Documentation scikit-learn](https://scikit-learn.org/stable/modules/neighbors.html),
[notes de précision Faiss](https://github.com/facebookresearch/faiss/wiki/Implementation-notes)

Le mode expérimental `--support cdist` utilise des blocs de matrice
d’environ 8 Mio au maximum aux tailles du pilote. Il conserve la
multiplicité des références. Le support Python reste la référence du
pilote. Sur le smoke test avec trois classificateurs, les deux modes ont
le même split, les mêmes probabilités et **zéro désaccord de verdict SL**.

Exécuter depuis la racine avec l’[environnement CPU](PROTOTYPE_SUPPORT.md)
et un dossier `artifacts` déjà créé. Choisir des chemins de sortie libres.

```text
python examples/compare_neighbor_backends.py --output artifacts/neighbor-backends.json
python examples/synthetic_pipeline.py --hist-gradient-boosting --support exact --profile --output artifacts/exact
python examples/synthetic_pipeline.py --hist-gradient-boosting --support cdist --profile --output artifacts/cdist
python examples/compare_support.py artifacts/exact artifacts/cdist --output artifacts/paired-cdist.json
```

Sur le PC, prendre les arguments du pilote ICMP seed 42 et relancer avec
`--support cdist --profile` et un nouveau répertoire. Comparer au run
Python sur les mêmes sources et le même environnement. Lire
`support_verdict_disagreements_with_exact` et vérifier le split avec
`review_pilot.py splits`. Répéter sur 68 fichiers et relever temps et RAM.
La cible de parité est zéro désaccord par modèle et partition. Examiner
les écarts avant d’utiliser ce moteur comme témoin des prototypes.
[Commandes du pilote](PUBLIC_PILOT.md), [critères CPU](CPU_RUN_DECISION.md)

## Tester le support Mahalanobis et le rejet par verdict

Le deuxième script utilise 39 variables corrélées, un petit groupe
bénin connu et deux groupes d’attaque synthétiques générés après le gel
des réglages. Il partage logistique et forêt entre les politiques.
Mahalanobis prend la distance au plus proche des deux centres de classe
avec une covariance intra-classe commune régularisée par Ledoit–Wolf, apprise
sur train. Le rejet par verdict utilise des cibles de couverture de
85 % pour les verdicts `BENIGN` et 95 % pour les verdicts `ATTACK`.
Le contrôle global par distance vise la couverture réellement atteinte
sur validation par la règle à deux seuils. Les décisions binaires, les
seuils d’attaque et les exemples de test sont communs.
[Lee et al.](https://papers.neurips.cc/paper_files/paper/2018/hash/abdeb6f575ac5c6676b747bca8d09cc2-Abstract.html),
[Ledoit et Wolf](https://doi.org/10.1016/S0047-259X(03)00096-4),
[classification sélective sous changement de distribution](https://arxiv.org/abs/2405.05160)

```text
python examples/compare_support_variants.py --output artifacts/support-variants.json
```

Pour la forêt en ID, le rejet par verdict a émis **9 à 15 alertes
correctes supplémentaires sur 400 attaques**, avec **15 à 17 abstentions
bénignes supplémentaires sur 420 bénins**, par rapport au contrôle global
apparié en validation. Sur le groupe d’attaque éloigné, il a retenu
toutes les alertes correctes de la forêt (396 à 399 selon la seed), comme
le support global. Mahalanobis et les voisins exacts se sont abstenus
sur les 20 bénins du groupe rare aux trois seeds. Mahalanobis calcule ses
distances rapidement sur la fixture, et son coût par requête ne dépend
pas du nombre de lignes train après ajustement.

Priorité à `cdist` pour le témoin CPU. Pour le rejet, le prochain essai
proposé est de publier **un indicateur d’atypicité à côté du verdict**,
puis de mesurer ce que coûte le maintien d’alertes dans une file de
revue : fausses alertes, rappel et charge de revue par classe. Figer ce
protocole sur validation ID et lire les résultats OOD par sous-type.
La couverture par classe sous changement de distribution reste empirique
dans U-SHIELD. [Han et al., préprint 2026](https://arxiv.org/abs/2607.18088)
