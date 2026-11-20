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

## Comparer à capacité de revue égale

Le rapport peut aussi réserver 5 %, 10 % ou 20 % de toutes les lignes
de l’évaluation, arrondies à l’entier inférieur. Chaque méthode remplit
au plus ce nombre de places avec les verdicts prédits `BENIGN`, classés
par score de rejet décroissant. Les scores utilisent les réglages
gelés en validation ID. Le tri à capacité fixe est une comparaison
rétrospective sur un lot. Le rapport des seuils gelés reste disponible.

Si plusieurs scores sont égaux à la dernière place, l’ordre du SHA-256
de l’identifiant de ligne, puis de l’identifiant, départage le groupe.
Le rapport indique le nombre d’ex æquo retenus et le minimum et maximum
d’attaques manquées qui auraient pu entrer en revue selon le départage.
Les labels interviennent dans ce calcul après la sélection. Ces bornes
décrivent la sensibilité au départage. Les capacités restent les mêmes
pour les deux méthodes, même si le nombre de verdicts bénins est inférieur
au nombre de places.

Sur les fixtures précédentes, 10 % équivalent à **82 places sur 820**.
Voici les attaques manquées par la forêt qui entrent en revue quand les
attaques sont proches des bénins pour le classificateur.

| Seed | Attaques manquées au total | Support | Marge | Marge, bornes au départage |
| --- | ---: | ---: | ---: | ---: |
| 42 | 399 | 82 | 47 | 45–50 |
| 43 | 398 | 82 | 48 | 44–51 |
| 44 | 395 | 82 | 48 | 45–52 |

Pour les attaques éloignées, les deux méthodes font entrer en revue les
1 à 4 attaques manquées à cette capacité. En ID, la marge fait entrer
0, 1 et 3 attaques manquées pour les trois seeds. Le support en fait
entrer 0, 0 et 3, sur des totaux respectifs de 0, 1 et 3. Les verdicts
émis restent ceux du classificateur. Les archives CICIoT2023 permettront
d’estimer la charge et le rendement de cette comparaison pour le pilote.

## Revoir les abstentions après rejet

`examples/compare_abstention_review.py` part des décisions gelées de la
marge et du support SL. Chaque politique met en file uniquement ses
propres `ABSTAIN`. Le rapport compte les alertes correctes retenues qui
entreraient en revue, les autres attaques et les cas bénins qui occupent
des places. Une alerte correcte retenue est une attaque pour laquelle le
classificateur aurait émis `ATTACK` avant le rejet. Le résultat mesure la
population accessible à la revue. Il faut une expérience séparée pour
mesurer les décisions des réviseurs.

Pour comparer les politiques, fixer les nombres de places avant de lire
le test. Le tri utilise la probabilité d’attaque calibrée décroissante,
puis le SHA-256 de l’identifiant et l’identifiant pour les ex æquo. Le
tableau `policies` compare le même nombre de places utilisées, limité par
la plus petite file. `policies_at_requested_cap` montre aussi chaque
politique au plafond demandé. Quand une file est vide, la première
comparaison utilise zéro place. La seconde montre ce que l’autre file
permet de revoir au même plafond.

Les comptes incluent les populations de test, les abstentions éligibles,
les alertes correctes déjà émises et les bornes au départage des ex æquo.
Le rapport indique aussi le nombre moyen d’alertes correctes en revue
attendu sous tirage uniforme dans la même file et à la même taille. Il
recalcule les décisions à partir des seuils gelés et vérifie les métriques
enregistrées avant de produire le rapport agrégé.

```text
python examples/compare_abstention_review.py artifacts/expanded-udp-file-42 --slots 100 --slots 500 --slots 1000 --output artifacts/udp-abstention-review.json
```

### Premier contrôle sur CICIoT2023

Le comparateur a contrôlé les métriques et les décisions gelées de deux
exports avec UDP réservé et seed 42, le 20 novembre 2026. Les [sorties
agrégées](experiments/udp-abstention-review.json) conservent les données
de chaque classificateur, les empreintes de split et les limites sur les
ex æquo.

| Test OOD · Random Forest | Places demandées | Places utilisées à égalité | Alertes retenues en revue, marge / support |
| --- | ---: | ---: | ---: |
| 43 999 lignes, dont 42 000 attaques | 100 / 500 / 1 000 | 100 / 500 / 1 000 | 100 / 100 · 500 / 500 · 1 000 / 1 000 |
| 21 999 lignes, dont 21 000 attaques | 100 / 500 / 1 000 | 100 / 110 / 110 | 58 / 100 · 58 / 110 · 58 / 110 |

Dans le test de 21 999 lignes, la file de la marge sature à 110 places.
La marge a déjà émis 20 941 alertes correctes et le support zéro. Lire
le contenu de chaque file avec les alertes déjà émises. Les labels
interviennent dans le comptage rétrospectif. Les décisions d’un réviseur
et la généralisation par session restent à mesurer. Les entrées brutes
restent locales.

Sur ce petit test, au plafond demandé de 1 000, la marge utilise ses 110 places disponibles et le support en utilise 1 000. Les comparaisons à places effectivement égales restent limitées à 110. Dans le grand test, à 1 000 places, le support a déjà émis 13 alertes correctes et la file en contient 1 000 autres. Les récupérer toutes donnerait au plus 1 013 sur 42 000, soit 2,4 % des attaques.

## Reproduire et appliquer au pilote

Utiliser l’[environnement CPU](PROTOTYPE_SUPPORT.md), créer un dossier
`artifacts` et choisir des chemins de sortie libres. Le premier script
génère les expériences synthétiques. Le second accepte des répertoires
de runs existants, publics ou synthétiques, avec leurs manifestes,
prédictions et métriques.

```text
python examples/compare_support_variants.py --output artifacts/advisory-support-variants.json
python examples/compare_review_flags.py artifacts/icmp-file-42 --output artifacts/icmp-42-review.json
python examples/compare_review_flags.py artifacts/icmp-file-42 --capacity-pct 5 --capacity-pct 10 --capacity-pct 20 --output artifacts/icmp-42-review-capacity.json
python examples/compare_review_flags.py artifacts/icmp-file-42 --per-record --output artifacts/icmp-42-flags.csv
```

L’export CSV conserve le verdict, le score classificateur et les deux
indicateurs de revue par ligne. Garder cet export et ses identifiants hors
Git. Le JSON agrégé donne le résultat des deux routes par seed, modèle et
partition. Pour la passation, exécuter ce rapport sur ICMP seed 42 puis
sur UDP seed 42 à 68 fichiers. Fixer les capacités qui correspondent à la
revue disponible avant de lire les résultats OOD.
[Passation #23](https://github.com/keynepekar/u-shield/issues/23)
