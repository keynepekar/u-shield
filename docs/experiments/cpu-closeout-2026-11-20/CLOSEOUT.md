# Clôture des expériences CPU et de la matrice CICIoT2023

Vérification sur Windows, le 20 novembre 2026, avec un Core i7-12700H, 32 Gio de RAM, Python 3.12.10 et un thread natif par pilote. Les analyses utilisent des fichiers de trafic public enregistrés. L’échantillonnage et les partitions restent figés. Le ZIP et les sorties par ligne restent locaux.

## #18 · Référence ICMP et passage de 16 à 68 CSV

Les 16 membres ont été préparés depuis le ZIP dont l’empreinte est vérifiée. Le nouveau pilote ICMP seed 42 reproduce les partitions et toutes les métriques des deux modèles de la référence. Les manifests diffèrent seulement dans les ratios demandés. L’ajout du troisième classificateur laisse les résultats des deux modèles historiques identiques. Les quatre bras à 16 CSV passent un nouveau contrôle indépendant des sources brutes.

Les neuf cellules sur 68 CSV (trois sous-types, seeds 42 à 44) et le grand pilote UDP de 136 000 lignes reproduisent octet pour octet les splits, les prédictions et les métriques déjà audités. Les nouveaux profils ajoutent le temps mur et le pic mémoire par processus. Le registre conserve les exclusions, les empreintes et les comptes de chaque partition.

Le tableau compare des cohortes distinctes de la forêt aléatoire en test réservé. À côté des dénominateurs, il donne le rappel sans rejet et la proportion de bénins retenus par le support SL au seuil historique. Les points disponibles comparent marge et support à couverture égale **dans chaque run**.

| Sous-type | CSV | Attaques · bénins par run | Rappel forêt seule | Bénins retenus par SL | Points OOD disponibles / 12 |
| --- | ---: | --- | ---: | ---: | ---: |
| ICMP | 16 | 4 000 · 1 000 | 99,975 % à 100,000 % | 13,600 % à 27,800 % | 2 / 12 |
| ICMP | 68 | 27 000 · 999–1 000 | 99,996 % à 100,000 % | 32,432 % à 66,300 % | 0 / 12 |
| SYN | 16 | 3 999–4 000 · 1 000 | 97,225 % à 100,000 % | 14,300 % à 48,700 % | 5 / 12 |
| SYN | 68 | 15 999–16 000 · 1 000 | 92,569 % à 99,987 % | 82,600 % à 88,800 % | 2 / 12 |
| UDP | 16 | 4 000 · 1 000 | 99,650 % à 100,000 % | 6,000 % à 32,500 % | 3 / 12 |
| UDP | 68 | 21 000 · 999–1 000 | 99,976 % à 99,995 % | 28,228 % à 87,900 % | 1 / 12 |

Les cibles sont 25 %, 50 %, 75 % et 90 %, avec une tolérance de cinq points. Les ex æquo entrent ensemble. Le tableau des points indique aussi les cibles sans couverture commune assez proche. Les points descriptifs du test ne servent à aucun réglage. La taille, la composition et la répartition des cohortes changent entre les deux paliers. L’indépendance des captures reste à établir.

[Métriques gelées et dénominateurs](frozen-operating-points.csv) · [Points à couverture égale et indisponibilités](matched-coverage.csv) · [Provenance et audits](run-register.json)

## Résultats par sous-type et par seed

Forêt aléatoire sur le test réservé, 68 fichiers, 1 000 lignes échantillonnées par fichier. Les seuils restent ceux de la validation connue. Les neuf cellules partagent le même jeu de données et mesurent la sensibilité au split et à l’échantillonnage.

| Sous-type réservé | Seed | Alertes forêt seule / attaques | Alertes avec support / attaques | Abstentions bénignes avec support | Couverture avec support |
| --- | ---: | ---: | ---: | ---: | ---: |
| ICMP | 42 | 27,000 / 27,000 | 0 / 27,000 | 537 / 999 | 1.65% |
| ICMP | 43 | 26,999 / 27,000 | 0 / 27,000 | 324 / 999 | 2.41% |
| ICMP | 44 | 27,000 / 27,000 | 0 / 27,000 | 663 / 1,000 | 1.20% |
| SYN | 42 | 15,998 / 16,000 | 0 / 16,000 | 888 / 1,000 | 0.66% |
| SYN | 43 | 15,995 / 15,999 | 0 / 15,999 | 867 / 1,000 | 0.78% |
| SYN | 44 | 14,811 / 16,000 | 0 / 16,000 | 826 / 1,000 | 1.02% |
| UDP | 42 | 20,999 / 21,000 | 0 / 21,000 | 448 / 999 | 2.51% |
| UDP | 43 | 20,995 / 21,000 | 0 / 21,000 | 282 / 999 | 3.26% |
| UDP | 44 | 20,999 / 21,000 | 0 / 21,000 | 879 / 1,000 | 0.55% |

[Données du tableau et autres politiques](frozen-operating-points.csv)

## #23 · Ressources et parité CPU

Les quatre bras de référence tournent en série sur les mêmes 16 CSV, seed 42, avec trois classificateurs et 64 centres pour les méthodes à prototypes. Les profils distinguent entraînement, validation et scoring test. Les temps muraux incluent la lecture et l’échantillonnage. Le pic RAM est le pic du jeu de travail Windows du processus.

| Support · 16 CSV | Temps mur, s | Pic RAM, Mio | Scoring CPU test, s | Verdicts SL différents ID+OOD |
| --- | ---: | ---: | ---: | ---: |
| exact | 24,99 | 269,0 | 3,69 | 0 |
| cdist | 20,91 | 265,0 | 0,45 | 0 |
| minibatch-kmeans | 20,17 | 266,4 | 0,12 | 174 |
| e-means | 19,97 | 276,6 | 0,14 | 204 |

Sur 68 CSV, exact et cdist ont les mêmes verdicts SL pour les trois modèles, en ID et en OOD, sur les **neuf** paires. Le gain CPU de scoring de cdist va de **9,93× à 28,81×** (médiane 10,40×). Les temps muraux du palier 68 incluent jusqu’à quatre pilotes simultanés et les analyses en arrière-plan. Le pic maximal observé est de 1212,9 Mio. Les 23 profils restent sous les plafonds prédéfinis.

Les prototypes accélèrent le scoring et changent la règle effective de support. Sur l’UDP seed 42 à 68 CSV, les trois répétitions déjà publiées dépassaient le critère ID préfixé de +2 points d’abstention bénigne pour MiniBatchKMeans et e-means. La clôture conserve ces comparaisons et réserve les rotations supplémentaires à la parité exact/cdist. Les résultats OOD restent descriptifs.

[Profils et budgets](resource-profiles.csv) · [Écarts par modèle, politique et cohorte sur 16 CSV](support-deltas-16.csv) · [Trois répétitions UDP avec prototypes](../cpu-support-68/CPU_SUPPORT_68.md)

## Diagnostics rétrospectifs

Les trois outils ont relu et recalculé les métriques de 20 exports. Le coût du rejet donne les alertes correctes retenues, le risque généralisé et son aire sous la courbe. Les diagnostics des scores donnent Brier et log-loss avant rejet. La revue consultative classe les verdicts bénins émis, avec les plafonds 5/10/20 %, les erreurs orientées vers la file, les dénominateurs et les bornes d’ex æquo. Ces comptes ne mesurent pas les décisions d’un réviseur.

[Coûts et AUGRC](rejection-costs.csv) · [Diagnostics des scores](score-diagnostics.csv) · [Files consultatives](advisory-review.csv)

## Reproduction

Révision de calcul : ceff233283630c61716992d2dafb179a71e34144. Tests Windows : Ran 93 tests in 31.099s. Préparer le lot de 16 fichiers avec la commande d’acquisition standard et le lot de 68 avec son option all-files. Utiliser le [venv verrouillé](../../PROTOTYPE_SUPPORT.md#passation-au-pc-avec-ciciot2023), le [pilote élargi](../../EXPANDED_PILOT.md) et le [lanceur Win32](../pc-batches-2026-11-20/measure-pilot-windows.py).

Avec PowerShell à la racine du checkout épinglé, le venv activé, les dossiers des CSV préparés et un répertoire de sortie neuf, utiliser ces commandes. Les variables `$raw16`, `$raw68`, `$out` et `$runs` désignent les chemins locaux. La liste `$runs` contient les neuf références à 16 CSV, les neuf références à 68 CSV, le pilote UDP à 136 000 lignes, puis le nouveau bras exact à 16 CSV.

```powershell
$env:PYTHONPATH = (Resolve-Path src).Path
$timer = (Resolve-Path 'docs/experiments/pc-batches-2026-11-20/measure-pilot-windows.py').Path
foreach ($support in @('exact', 'cdist', 'minibatch-kmeans', 'e-means')) {
    $extra = @()
    if ($support -in @('minibatch-kmeans', 'e-means')) { $extra = @('--prototypes', '64') }
    $run = Join-Path $out "16-icmp-42-$support"
    python $timer "$run-timing.json" examples/public_pilot.py --raw-root $raw16 --sources (Join-Path $raw16 'pilot_sources_observed.json') --split file-disjoint --held-out ICMP --seed 42 --per-file 1000 --hist-gradient-boosting --support $support --profile --output $run @extra
    if ($LASTEXITCODE) { throw "Pilot failed for $support" }
}
$arms = @('exact', 'cdist', 'minibatch-kmeans', 'e-means') | ForEach-Object { Join-Path $out "16-icmp-42-$_" }
python examples/review_pilot.py splits @arms --raw-root $raw16 --sources (Join-Path $raw16 'pilot_sources_observed.json') --output (Join-Path $out '16-split-audit.json')
python examples/compare_support.py @arms --output (Join-Path $out '16-support-pairing.json')
python examples/compare_coverage.py @runs --output (Join-Path $out 'coverage.json')
python examples/score_diagnostics.py @runs --output (Join-Path $out 'score-diagnostics.json')
python examples/compare_review_flags.py @runs --capacity-pct 5 --capacity-pct 10 --capacity-pct 20 --output (Join-Path $out 'advisory-review.json')
python -m unittest discover -s tests -v
```

Pour le palier 68, utiliser la même invocation de pilote avec `$raw68`, les neuf couples ICMP/SYN/UDP × 42/43/44 et les deux supports exact/cdist. Passer ensuite les deux chemins de chaque couple à `examples/compare_support.py` et contrôler les différences par modèle et cohorte. Le grand pilote UDP seed 42 utilise seulement cdist et `--per-file 2000`. Les contrôles d’égalité octet pour octet se font sur `split_manifest.json`, `predictions.csv` et `metrics.json` face aux exports archivés. Les manifestes de run gardent la révision et l’environnement propres à chaque exécution.
