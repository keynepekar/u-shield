# Démo U-SHIELD — brief pour Arthur

## Ce qui tourne

Double-cliquer sur **Lancer la demo.cmd**. Le lanceur crée un venv Python 3.15 si nécessaire et ouvre dans le navigateur une vue hors ligne de trois prédictions enregistrées. Les points du triangle, les projections et les jauges sont calculés à partir des masses du CSV. Le CSV embarqué est un extrait du run synthétique vérifié, seed 42, forêt aléatoire. Garder les trois fichiers du lanceur ensemble.

Pour montrer le calcul de bout en bout, préparer depuis ce dossier dans un clone à jour, avant l’oral.

```powershell
.\'Lancer la demo.cmd' --render-only
.\.venv\Scripts\python.exe -m ensurepip
.\.venv\Scripts\python.exe -m pip install "scikit-learn==1.9.1"
```

Puis exécuter en salle.

```powershell
.\'Lancer la demo.cmd' --recalculate
```

Le script régénère la fixture, entraîne et calibre les deux classifieurs, fixe les seuils sur validation, calcule les prédictions et ouvre le visuel à partir du nouveau CSV. Le recalcul prend environ 3,6 s sur le PC de test, sur Python 3.15.2. Le temps dépend du PC. Le double-clic simple sert de secours. Si le dossier est hors du clone, ajouter `--repo "chemin du clone U-SHIELD à jour"`.

## Combien de données

| Étape | Enregistrements |
|---|---:|
| Fixture générée | 75 |
| Exclus (une ligne invalide et un doublon de caractéristiques du type réservé) | 2 |
| Train | 24 |
| Calibration | 8 |
| Validation | 8 |
| Test ID (5 bénins, 4 attaques Alpha) | 9 |
| Attaques Bêta réservées au test | 24 |

Il reste **73 enregistrements uniques inclus**. Le test OOD compte **29 lignes**, car il reprend les 5 bénins du test ID et y ajoute les 24 Bêta. Le recalcul écrit **380 lignes de prédictions**, soit (9 + 29) × 2 classifieurs × 5 politiques. L’écran montre **3 prédictions de la forêt aléatoire avec rejet par support SL**. Cette fixture sert à expliquer le comportement du prototype. Le pilote CICIoT2023 apporte des mesures exploratoires sur données publiques, avec ses limites de provenance et de capture. [Revue du pilote](../../docs/PILOT_REVIEW.md)

## Texte à dire

> “This is a small synthetic dataset. We generate 75 records, use 73 after checks, and show three test predictions. Alpha is an attack subtype the model has seen during training. Beta is held out until testing. Beta has much less support from the training data, so the system abstains. We evaluate this trade-off separately on CICIoT2023.”

En mode recalcul, ajouter “We are fitting and running the models now.” En mode replay, dire “These predictions were computed before the demo.”

## Option données réelles — CICIoT2023

Double-cliquer sur **Lancer la demo CICIoT2023.cmd**. Le navigateur affiche une ligne bénigne acceptée, un SYN flood détecté et un ICMP flood sur lequel le système s’abstient. Ce sont trois exemples choisis pour illustrer les trois verdicts parmi les prédictions de la forêt avec rejet par support SL. La vue embarque seulement les masses et scores dérivés, sans lignes réseau brutes ni identifiants.

Pour projeter, cliquer sur une vue ou taper `0` pour les trois cartes, `1` pour le bénin, `2` pour SYN, `3` pour ICMP, `4` pour comparer SYN et ICMP côte à côte et `5` pour afficher le résultat agrégé d’un autre run, sur UDP réservé. Les trois cartes restent visibles si le navigateur désactive JavaScript. Le [kit de soutenance](../Soutenance/README.md) contient le HTML autonome et une capture de secours.

Le run sous-jacent utilise un **échantillon de 16 000 lignes tirées de 16 CSV**, dont quatre fichiers pour chaque catégorie (bénin, SYN, UDP, ICMP). Les fichiers connus sont répartis entre train, calibration, validation et test ID. Les lignes de caractéristiques identiques partagées par plusieurs fichiers connus sont écartées. ICMP est réservé au test OOD. Les trois exemples proviennent du split par fichiers du seed 42, recalculé et revérifié localement au commit e96b22d. Les labels sont dérivés des dossiers et l’indépendance des captures reste à établir.

Avec un seul CSV par catégorie, on ne peut pas séparer par fichier les quatre partitions connues. La démo conserve donc le split vérifié et montre un exemple de chaque verdict. C’est un replay hors ligne de prédictions calculées sur des données enregistrées.

> “These are three recorded examples from CICIoT2023. The model accepts the benign record, flags a known SYN flood, and abstains on an ICMP flood it never saw during training. The classifier scores both attacks very highly, but the held-out ICMP example has much higher uncertainty.”
