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

Double-cliquer sur **Lancer la demo CICIoT2023.cmd** ou ouvrir le [HTML autonome du kit](../Soutenance/Replay%20CICIoT2023.html). Cliquer sur une vue ou taper **1 → 2 → 3 → 4**. L’overview garde ses trois cartes quand JavaScript est désactivé. Le [conducteur](../Soutenance/Conducteur%20soutenance.md#démo--5-min--keyne-et-arthur) détaille l’oral de cinq minutes.

Le pilote ICMP utilise **16 000 lignes échantillonnées dans 16 CSV**, quatre fichiers par catégorie (bénin, SYN, UDP, ICMP). Les fichiers connus sont répartis entre train, calibration, validation et test ID. Le type ICMP est réservé au test OOD. Les trois groupes de la démo sont bénin (**1 000**), SYN (**961**) et ICMP (**4 000**). Les 932 UDP du test ID de ce pilote sont hors du lot mixte. Les bénins réutilisés dans l’évaluation OOD sont comptés une fois.

L’explorateur choisit des sous-échantillons emboîtés, triés par SHA-256 de l’identifiant avec le préfixe `replay-42:`. Le tri est indépendant des prédictions. Les groupes sont définis par les labels du jeu de test. Dans **Mixed test**, la forêt seule et la règle SL sont évaluées sur les mêmes lignes à chaque composition. La vue UDP utilise un second run sur 68 CSV, avec 136 000 lignes échantillonnées avant filtrage et 43 999 lignes dans le test OOD. Les labels sont dérivés des dossiers et l’indépendance des captures reste à établir.

Les agrégats et les empreintes des deux runs sont dans [public-replay-aggregates.json](public-replay-aggregates.json). L’export vérifie la cohérence des prédictions avec le split et les métriques sauvegardées, puis publie les comptes par groupe et politique ainsi qu’une opinion UDP individuelle, sans identifiants ni données brutes. L’exemple UDP vient du même test que le tableau. Il est sélectionné par le même tri SHA-256, indépendamment de la prédiction.

```powershell
python "Présentation/Demo/export_replay_aggregates.py" --icmp-run "<run ICMP, 16 CSV, seed 42>" --udp-run "<run UDP, 68 CSV, seed 42, 136k>" --output "Présentation/Demo/public-replay-aggregates.json"
python "Présentation/Demo/demo.py" --public --render-only
```

Références des runs. [Pilote ICMP](../../docs/PILOT_REVIEW.md) · [Grand run UDP](../../docs/experiments/cpu-support-68/CPU_SUPPORT_68.md)
