# Comparer les classificateurs sur CPU

Le comparatif ajoute `HistGradientBoostingClassifier` de scikit-learn à la
régression logistique et à la forêt de 50 arbres. Le nouveau modèle est
optionnel. Sa configuration est fixée avant l’expérience et enregistrée dans
le manifeste. Elle limite les arbres à 15 feuilles et l’entraînement à
100 itérations, avec arrêt anticipé désactivé. Les trois modèles partagent
le même split. Le classificateur est ajusté sur train, la calibration
sigmoïde reste séparée et les seuils viennent de la validation ID.
[Documentation scikit-learn](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingClassifier.html)

Grinsztajn et al. (2022) et TabArena (2025) motivent un témoin à arbres
boostés avec un budget explicite. Leurs benchmarks portent sur d’autres
protocoles et jeux tabulaires. Le test U-SHIELD porte sur le comportement
face à un sous-type réservé. Si le coût CPU le permet après cette expérience,
CatBoost ou LightGBM sont des candidats pour une étude distincte avec le
même split et un budget de réglage fixé. [Grinsztajn et al.](https://proceedings.neurips.cc/paper_files/paper/2022/hash/0378c7692da36807bdec87ab043cdadc-Abstract-Datasets_and_Benchmarks.html),
[TabArena](https://proceedings.neurips.cc/paper_files/paper/2025/hash/1697e3fb412da11dc9488249f9e7bbc9-Abstract-Datasets_and_Benchmarks_Track.html)

## Smoke test sans dataset

```bash
python -m pip install -e '.[smoke]'
python examples/synthetic_pipeline.py --hist-gradient-boosting --profile --output artifacts/cpu-boosted-smoke
python -m ushield.evaluation artifacts/cpu-boosted-smoke
```

La fixture seed 42 produit 570 lignes de prédictions. `profile.json`
indique le temps CPU du processus par phase et modèle. Le calcul natif est
limité à un thread. Le profil sépare l’apprentissage et la calibration
groupés, le passage sur validation et la prédiction des probabilités de test.
Le temps de chargement, le temps d’écriture et le pic mémoire ne figurent
pas dans ce profil.

## Sur le PC avec le dataset

Après la [reproduction de référence](PUBLIC_PILOT.md), utiliser le même
manifeste de sources dans toutes les expériences. Lancer d’abord ICMP seed 42.
Ces commandes utilisent le Python de l’environnement activé et fonctionnent
depuis la racine du dépôt, y compris sous PowerShell.

```text
python examples/public_pilot.py --raw-root data/raw/icmp-reference --sources data/raw/icmp-reference/pilot_sources_observed.json --split file-disjoint --held-out ICMP --seed 42 --per-file 1000 --hist-gradient-boosting --profile --output artifacts/cpu-boosted-icmp-42
python examples/review_pilot.py splits artifacts/cpu-boosted-icmp-42 --raw-root data/raw/icmp-reference --sources data/raw/icmp-reference/pilot_sources_observed.json --output artifacts/cpu-boosted-icmp-42-check.json
python -m ushield.evaluation artifacts/cpu-boosted-icmp-42 --curves artifacts/cpu-boosted-icmp-42-curves.csv
python examples/compare_coverage.py artifacts/cpu-boosted-icmp-42 --output artifacts/cpu-boosted-icmp-42-coverage.json
```

Comparer sans rejet les comptes d’alertes correctes, fausses alertes et
attaques manquées. Comparer ensuite marge et support, avec couverture et
abstentions par classe. Compléter les seeds 43–44 et les sous-types SYN et UDP
avant de résumer la stabilité. Garder chaque résultat par seed et conserver
les dénominateurs. Préfixer le lancement par `/usr/bin/time -v` sous Linux,
ou relever le pic de mémoire du processus Python dans le Moniteur de
ressources sous Windows. Noter le CPU, les versions et le protocole de mesure.
