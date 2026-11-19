# Revue assistée à capacité égale sur CICIoT2023

Mesures du 20 novembre 2026. Dix runs vérifiés à partir des 68 CSV, dont neuf runs de 68 000 lignes sur ICMP, SYN et UDP aux seeds 42–44, et un run UDP à 136 000 lignes au seed 42. Trois classificateurs, tests ID et sous-type réservé, et trois capacités donnent 180 comparaisons. Les analyses réutilisent les prédictions du commit 51895da2385cb60ed1385bd03601de3c31e0a40d.

Le classificateur émet son verdict et la revue classe les lignes prédites bénignes par marge ou par support. Chaque file dispose de 5 %, 10 % ou 20 % du nombre total de lignes en places. Une fois ces places fixées, le comparateur mesure les attaques manquées qui entrent dans la file. Les labels servent au comptage rétrospectif. Le calcul de revue conserve les verdicts et ne mesure que le contenu de la file. Le protocole de départ et le traitement des ex æquo figurent dans [ADVISORY_REVIEW.md](ADVISORY_REVIEW.md).

## Sous-types réservés

| Capacité | Cas où le support remonte plus d’attaques | Égalités | Cas où la marge remonte plus d’attaques | File couvrant tous les verdicts bénins éligibles |
| --- | ---: | ---: | ---: | ---: |
| 5 % | 2 | 26 | 2 | 19 / 30 |
| 10 % | 0 | 28 | 2 | 27 / 30 |
| 20 % | 0 | 28 | 2 | 28 / 30 |

Les 30 cas de chaque ligne correspondent aux dix runs et aux trois classificateurs. Les deux gains observés du support à 5 % correspondent chacun à une attaque supplémentaire. La plupart des files à 10 % couvrent tous les candidats. Cette saturation rend les deux classements équivalents dans ces cas.

| Exemple à 10 % | Places utilisées | Attaques manquées | En revue par marge | En revue par support | Espérance de la revue uniforme |
| --- | ---: | ---: | ---: | ---: | ---: |
| Forêt, SYN, seed 44 | 1 700 | 1 189 | 1 189 | 1 189 | 923,4 |
| Logistique, UDP, seed 43 | 2 199 | 4 296 | 2 199 | 2 011 | 1 784,1 |
| Logistique, UDP, seed 44 | 2 200 | 20 418 | 2 200 | 1 928 | 2 097,3 |

L’espérance uniforme vaut places utilisées × attaques manquées / verdicts bénins éligibles. C’est le compte moyen attendu sous un tirage uniforme parmi les verdicts bénins, à la même taille de file. La plage des ex æquo est disponible dans le JSON de comparaison. Avec UDP et la logistique, la marge remplit toute la file avec des attaques manquées dans les deux exemples, et le rendement du support varie selon le seed. Les résultats sont exploratoires. Les labels viennent des dossiers et l’indépendance des captures reste à établir.

## Reproduction

Sous Windows, avec le venv CPU du projet, appeler le script de comparaison sur les dix sorties vérifiées. Le rapport vérifie le split, les seuils gelés, les verdicts et les métriques enregistrées avant de calculer les files. L’analyse locale a aussi comparé le nombre de places utilisées et le nombre total d’attaques manquées entre les deux politiques pour chaque point.

```powershell
$env:PYTHONPATH = Join-Path (Get-Location) 'src'
$runs = (Get-ChildItem '<dossier des dix runs>' -Directory |
    Where-Object { Test-Path (Join-Path $_.FullName 'metrics.json') }).FullName
python examples/compare_review_flags.py @runs --capacity-pct 5 --capacity-pct 10 --capacity-pct 20 --output artifacts/review-capacity.json
```

Les sorties détaillées restent locales. Python 3.12.10, exécution CPU.
