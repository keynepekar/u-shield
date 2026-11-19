# Pistes de recherche

Point de départ au 19 novembre 2026. Sur le pilote 68 fichiers, UDP seed 42,
la forêt détecte 20 999 attaques sur 21 000 sans rejet. Le rejet par support
en retient 20 999 et émet un verdict bénin sur la dernière. Ce scénario motive
deux évaluations distinctes, la qualité du score probabiliste et l’effet du
rejet sur les décisions. [Pilote 68 fichiers](EXPANDED_PILOT.md)

## 1. Mesurer l’effet de la projection SL

Comparer la probabilité calibrée, la projection SL à évidence fixe et la
projection SL pondérée par support. Utiliser toutes les lignes du même test,
y compris les abstentions. Retenir le Brier et la log-loss par modèle, seed,
sous-type et évaluation, avec les effectifs. Le Brier et la log-loss mesurent
la qualité probabiliste globale et dépendent aussi du pouvoir discriminant.
Un diagramme de fiabilité peut compléter la lecture si les effectifs par
intervalle le permettent. [Calibration scikit-learn](https://scikit-learn.org/stable/modules/calibration.html)

```bash
.venv/bin/python examples/score_diagnostics.py artifacts/synthetic-smoke \
  --output artifacts/score-diagnostics.json
```

Le script lit des répertoires de runs existants. Chaque run contient son
manifeste, le manifeste de split lié, les prédictions et les métriques. La
log-loss borne la probabilité de la vraie classe à
`[1e-15, 1 - 1e-15]`. Les seuils et les prédictions restent ceux des runs.

Pour une future comparaison de décisions, fixer le protocole avant le run.
Avec une base neutre, la projection vaut `0.5 + (1 - u) * (p - 0.5)`.
Lorsque `u < 1`, elle préserve le côté du seuil mathématique 0,5.
Une opinion vacueuse donne exactement 0,5. Pour apprendre un seuil de
projection, utiliser uniquement la validation ID et relever les cas
d’arrondi et d’égalité au seuil. L’étude de Rabanser et Papernot motive un
contrôle du classement séparé de la qualité probabiliste. [NeurIPS 2025](https://proceedings.neurips.cc/paper_files/paper/2025/hash/71460926102fade443ea7ec89ae8a73a-Abstract-Conference.html)

## 2. Rapporter le coût des alertes retenues

Garder les points à couverture égale et les seuils gelés. Ajouter le risque
généralisé, erreurs sur verdicts rendus divisées par toutes les lignes, et
son aire sur la courbe de couverture comme résumé descriptif. Reporter à
côté les alertes correctes retenues, les abstentions bénignes et les erreurs
acceptées. Vérifier les ex æquo et la couverture nulle sur des exemples
calculés à la main avant le premier rapport. [Traub et al., NeurIPS 2024](https://proceedings.neurips.cc/paper_files/paper/2024/hash/047c84ec50bd8ea29349b996fc64af4b-Abstract-Conference.html)

Un futur point de fonctionnement peut fixer sur validation ID un budget
d’abstentions bénignes et une cible de rappel. Vérifier ensuite les deux sur
chaque sous-type réservé. Une méthode de contrôle du risque demanderait une
calibration représentative et des hypothèses d’échantillonnage explicites.
Le changement de sous-type et les captures potentiellement partagées limitent
la portée de ces garanties. [Learn then Test](https://www.gsb.stanford.edu/faculty-research/publications/learn-then-test-calibrating-predictive-algorithms-achieve-risk), [Guide MAPIE](https://github.com/scikit-learn-contrib/MAPIE/blob/master/doc/content/getting-started/choosing-algorithm.md)

## 3. Tester la généralisation hors du corpus

Commencer par figer la version du jeu, les groupes, les unités et la
correspondance des champs. Sur CICIoT2023, préparer une ablation préenregistrée
des indicateurs de protocole qui servent aussi à vérifier la cohérence des
labels de dossier. Garder les mêmes lignes et partitions. Envisager un autre
corpus seulement après les comparaisons appariées du lot D. Un article de 2026
étudie l’harmonisation de cinq corpus via Zeek. Il motive la vérification de
la sémantique des colonnes et des conditions de capture avant tout transfert.
[CROSS-IoT, 2026](https://onlinelibrary.wiley.com/doi/full/10.1002/dac.70565)
