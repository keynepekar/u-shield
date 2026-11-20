# Vérifications et mesures sur le PC · CICIoT2023

Session du 20 novembre 2026. CPU Intel Core i7-12700H, 32 Gio de RAM, Windows 11, un thread natif par pilote. Python 3.12.10, scikit-learn 1.9.1. Le ZIP et les sorties par ligne restent locaux. Les 68 fichiers ont des empreintes vérifiées. L’indépendance des sessions de capture reste à établir.

Révisions mesurées : budget [`f40d9fd`](https://github.com/keynepekar/u-shield/commit/f40d9fd236f2bef6c74f1271ab7fcb32091b272f), contrôle de revue et parité [`dcba7a0`](https://github.com/keynepekar/u-shield/commit/dcba7a066fb8c1bcf7a8cd4f4e07c543de0a0bfb). Les anciens exports gardent le SHA enregistré au moment du run. [Provenance et audits](run-provenance.json) · [Matrice des références](baseline-matrix.csv)

## Revue des cas retenus · ICMP et SYN

Les six cellules attendues ont passé le contrôle des sources communes, de l’échantillonnage (1 000 par fichier), du split par fichiers et des décisions gelées. Le comparateur recalcule également les métriques. La file est triée par score d’attaque calibré, les labels servent au comptage rétrospectif.

Forêt aléatoire, test du sous-type réservé, plafond de 1 000. Chaque cellule politique donne "alertes correctes émises + alertes correctes dans la file". La somme donne une borne rétrospective avant les décisions d’un réviseur.

| Rotation | Attaques / bénins | Places utilisées communes | Marge, places communes | SL, places communes | Marge, plafond 1 000 | SL, plafond 1 000 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ICMP-42 | 27 000 / 999 | 111 | 26 969 + 31 | 0 + 111 | 26 969 + 31 | 0 + 1 000 |
| ICMP-43 | 27 000 / 999 | 1 000 | 28 + 1 000 | 0 + 1 000 | 28 + 1 000 | 0 + 1 000 |
| ICMP-44 | 27 000 / 1 000 | 223 | 26 945 + 55 | 0 + 223 | 26 945 + 55 | 0 + 1 000 |
| SYN-42 | 16 000 / 1 000 | 1 000 | 20 + 1 000 | 0 + 1 000 | 20 + 1 000 | 0 + 1 000 |
| SYN-43 | 15 999 / 1 000 | 1 000 | 3 + 1 000 | 0 + 1 000 | 3 + 1 000 | 0 + 1 000 |
| SYN-44 | 16 000 / 1 000 | 1 000 | 0 + 1 000 | 0 + 1 000 | 0 + 1 000 | 0 + 1 000 |

Avec un plafond de 1 000 places et en comptant les alertes déjà émises, la borne de la marge dépasse celle du support SL dans cinq cellules sur six. Elles sont égales sur SYN seed 44. Le rapport complet donne aussi les cohortes ID, les trois modèles, les plafonds 100/500/1 000, les bénins occupés, les tailles de file et les bornes en cas d’ex æquo. [Agrégats des six cellules](icmp-syn-abstention-review.json)

## Rejet avec deux plafonds appris sur validation

La règle supplémentaire réutilise le classement de support et le verdict binaire. Les plafonds de 2 % des alertes correctes gelées et de 10 % des bénins sont annoncés avant les essais. Tous les effectifs de validation des trois rotations et des deux modèles satisfont les plafonds. Les taux du tableau portent sur le test, avec les seuils gelés.

| Rotation · forêt aléatoire | Attaques / bénins | Alertes forêt seule | Marge | Support historique | Support plafonné | Bénins en abstention plafonnée | Couverture plafonnée |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ICMP 42 | 27 000 / 999 | 27 000 | 26 969 | 0 | 17 | 46 | 3.46 % |
| SYN 42 | 16 000 / 1 000 | 15 998 | 20 | 0 | 3 | 157 | 4.98 % |
| UDP 42 | 21 000 / 999 | 20 999 | 20 941 | 0 | 20 665 | 107 | 98.00 % |

Vérification au test OOD pour la forêt. Le plafond en nombre utilise les dénominateurs du test pour illustrer l’écart. Aucun seuil n’a été modifié après lecture de ces sorties.

| Rotation | Alertes correctes retenues / émises par la forêt seule | Excès au-dessus de 2 % | Bénins retenus / total | Excès au-dessus de 10 % |
| --- | ---: | ---: | ---: | ---: |
| ICMP 42 | 26 983 / 27 000 | 26 443 | 46 / 999 | 0 |
| SYN 42 | 15 995 / 15 998 | 15 676 | 157 / 1 000 | 57 |
| UDP 42 | 334 / 20 999 | 0 | 107 / 999 | 8 |

Les plafonds connus se transfèrent différemment aux trois rotations. Sur UDP, le plafond descriptif des alertes est respecté et celui des bénins est dépassé de 8 lignes. ICMP et SYN retiennent encore la quasi-totalité des alertes correctes. Les métriques complètes incluent les fausses alertes, le rappel, la couverture et les comptes ID/OOD des deux modèles et quatre politiques. Le fichier présente aussi les contrôles des plafonds en validation. [Comptes de la politique à plafonds](budget-policy-counts.csv)

## Parité du voisinage exact et de cdist

Trois modèles, seed 42, mêmes empreintes de split. Le comparateur contrôle aussi les scores binaires et les verdicts sous seuil gelé. Deux pilotes en concurrence par vague et ordre inversé entre ICMP et SYN. Les deux bras affectés par la veille Windows ont été relancés. Leurs CSV de prédictions, métriques et manifests de split sont identiques octet pour octet aux premières exécutions. Le tableau utilise les passages sans veille, un par bras. Le temps mur inclut la lecture et l’échantillonnage des 68 CSV. Le gain porte sur le temps CPU de scoring. Le pic est celui du jeu de travail Windows de chaque processus.

| Rotation | Verdicts SL différents ID+OOD | Scoring CPU exact / cdist, s | Gain scoring | Temps pilote exact / cdist, s | Pic RAM exact / cdist, Mio |
| --- | ---: | ---: | ---: | ---: | ---: |
| ICMP 42 | 0 | 59.30 / 6.69 | 8.87× | 149.2 / 86.8 | 754.2 / 741.6 |
| SYN 42 | 0 | 47.86 / 5.39 | 8.88× | 142.9 / 80.6 | 652.3 / 638.9 |

[Parité ICMP](icmp-42-support-parity.json) · [Parité SYN](syn-42-support-parity.json). Les rapports donnent aussi les temps CPU d’apprentissage et validation, les effectifs et les écarts pour chaque modèle.

## Reproduction et reprise

Tests sur les deux checkouts : 93 sur la branche budget et 91 sur la branche revue/parité. Le smoke budget synthétique a produit 456 prédictions et ses métriques ont été recalculées. Les trois tests publics à plafonds ont passé la recomputation et la relecture indépendante des CSV.

Exécuter les trois lots de la [passation PC de la PR #41](https://github.com/keynepekar/u-shield/blob/dcba7a066fb8c1bcf7a8cd4f4e07c543de0a0bfb/docs/PC_BATCHES.md) depuis les deux révisions épinglées. Le chronométrage utilise le pilote normal, instrumenté par [le lanceur](measure-pilot-windows.py) qui lit le pic mémoire Win32 et le temps mur à la sortie.

La vérification de la référence ICMP à 16 CSV et les dix contrôles à 68 CSV (dont l’UDP plus grand) sont conservés dans le registre. Les comparaisons à 1 000 et 2 000 lignes par fichier concernent des échantillons distincts. La provenance des sessions reste ouverte. [Reproduction #18](https://github.com/keynepekar/u-shield/issues/18) · [CPU #23](https://github.com/keynepekar/u-shield/issues/23)
