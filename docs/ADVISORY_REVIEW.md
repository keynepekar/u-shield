# Verdict binaire avec indicateur de revue

L’expérience rejoue les seuils déjà gelés de la marge et du support SL.
Chaque ligne garde le verdict binaire du classificateur. Une abstention
de la politique d’origine devient un indicateur de revue. Deux files
permettent de mesurer la charge : toutes les lignes signalées, ou seulement
celles dont le verdict prédit est `BENIGN`. La seconde permet de cibler des
attaques manquées. Les fausses alertes prédites `ATTACK` n’entrent pas dans
cette file. Les labels servent à mesurer les résultats a posteriori.

Le rapport vérifie le digest du split, les métriques, l’empreinte des
seuils gelés et les décisions recalculées avant l’export. Il indique les
verdicts émis, la taille des files, les erreurs en revue et hors revue, les
alertes correctes et fausses, et les attaques manquées en revue, avec les
dénominateurs. Le rappel et le taux de fausses alertes des verdicts émis
restent ceux du classificateur sans rejet. L’évaluation ne simule ni le
traitement humain ni une correction des verdicts transmis.

## Test synthétique

Forêt aléatoire, cinq voisins, seeds 42–44, seuil de support fixé à la
cible de couverture de 90 % sur validation ID. Chaque scénario ci-dessous
contient 400 attaques synthétiques et les mêmes 420 bénins ID. Les plages
sont les minima et maxima des trois seeds.

| Scénario | Alertes correctes émises avec rejet | Avec indicateur | File entière / 820 | File des verdicts bénins / 820 |
| --- | ---: | ---: | ---: | ---: |
| Attaques éloignées | 0 | 396–399 | 447–459 | 48–60 |
| Attaques proches des bénins pour le classificateur | 0 | 1–5 | 447–459 | 442–457 |

Pour ces deux scénarios, la file fondée sur les verdicts bénins contient
toutes les attaques manquées par la forêt : **1 à 4** parmi les attaques
éloignées, **395 à 399** parmi les attaques proches. Les fausses alertes
émises sur les bénins vont de **0 à 1 sur 420**, soit les comptes du
classificateur sans rejet. Le contrôle montre que la charge de revue peut
dépasser la moitié du trafic testé malgré la cible fixée sur validation ID.
Ce sont des résultats de fixtures gaussiennes.

## Reproduire et appliquer au pilote

Utiliser l’[environnement CPU](PROTOTYPE_SUPPORT.md), créer un dossier
`artifacts` et choisir des chemins de sortie libres. Le premier script
génère les expériences synthétiques. Le second accepte des répertoires
de runs existants, publics ou synthétiques, avec leurs manifestes,
prédictions et métriques.

```text
python examples/compare_support_variants.py --output artifacts/advisory-support-variants.json
python examples/compare_review_flags.py artifacts/icmp-file-42 --output artifacts/icmp-42-review.json
python examples/compare_review_flags.py artifacts/icmp-file-42 --per-record --output artifacts/icmp-42-flags.csv
```

L’export CSV conserve le verdict, le score classificateur et les deux
indicateurs de revue par ligne. Garder cet export et ses identifiants hors
Git. Le JSON agrégé donne le résultat des deux routes par seed, modèle et
partition. Pour la passation, exécuter ce rapport sur ICMP seed 42 puis
sur UDP seed 42 à 68 fichiers. Si la charge observée dépasse le budget
de revue disponible, le prochain essai peut comparer des files à capacité
égale avec un ordre de priorité fixé avant les mesures OOD.
[Passation #23](https://github.com/keynepekar/u-shield/issues/23)
