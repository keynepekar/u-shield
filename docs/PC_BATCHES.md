# Reprise des essais sur le PC avec CICIoT2023

Le dépôt contient déjà les comparaisons appariées, les agrégats de revue UDP et les mesures CPU UDP. Le prochain résultat à produire est la revue des abstentions sur ICMP et SYN à partir des exports existants. Le tableau UDP de la présentation utilise 42 000 attaques et le plafond à 1 000 places donne 1 013 alertes correctes au mieux après revue. Conserver ces chiffres comme référence. [Agrégats UDP](experiments/udp-abstention-review.json)

## Préparer la session

Lire [AGENTS.md](../AGENTS.md) et [la passation](HANDOFF.md). Utiliser le checkout de [#41](https://github.com/keynepekar/u-shield/pull/41) pour les contrôles de revue et de parité. Pour entraîner la politique à plafonds, utiliser [#40](https://github.com/keynepekar/u-shield/pull/40). Après intégration, `main` suffit lorsque les options apparaissent dans `--help`. Si les branches sont encore distinctes, conserver les deux checkouts et leurs SHA. Préparer le [venv CPU Windows verrouillé](PROTOTYPE_SUPPORT.md#passation-au-pc-avec-ciciot2023), puis démarrer depuis la racine du checkout utilisé.

```powershell
$ErrorActionPreference = 'Stop'
$env:PYTHONPATH = (Resolve-Path src).Path
$pythonExe = (Resolve-Path (Read-Host 'Chemin vers python.exe du venv CPU')).Path
function Invoke-UShield {
  & $script:pythonExe @args
  if ($LASTEXITCODE -ne 0) { throw "Python a échoué ($LASTEXITCODE) sur $($args[0])" }
}
Invoke-UShield --version
git rev-parse HEAD
if ($LASTEXITCODE -ne 0) { throw 'Démarrer depuis le checkout U-SHIELD' }
New-Item -ItemType Directory -Path artifacts -Force | Out-Null
$session = Join-Path 'artifacts' ('pc-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory -Path $session | Out-Null
```

Noter les commandes, versions, SHA du code et empreintes des splits. Les chemins du lot sont propres à la session. En cas d’erreur, garder les résultats déjà produits et reprendre la cellule dans un nouveau chemin. Le premier batch travaille sur les exports existants. Les lots d’entraînement utilisent ensuite les **68 CSV préparés** et `pilot_sources_observed.json`. Garder l’archive, les CSV et les données par ligne sur le PC.

## Batch 1 · Revue ICMP et SYN à partir des six exports

Utiliser les runs avec 68 sources, 1 000 lignes échantillonnées par fichier, stratégie `exploratory_file_disjoint`, et seeds 42 à 44 pour chacun de ICMP et SYN. Chercher ces valeurs dans `split_manifest.json` sous `sources`, `sampling`, `group_strategy`, `seed` et `held_out_subtype`. Si plusieurs runs correspondent à la même cellule, identifier l’export de référence via son empreinte de split et le registre local. Chaque dossier contient `manifest.json`, `split_manifest.json`, `predictions.csv` et `metrics.json`.

```powershell
# Remplacer les six valeurs par les dossiers des exports existants.
$runs = @(
  'artifacts/icmp-42', 'artifacts/icmp-43', 'artifacts/icmp-44',
  'artifacts/syn-42', 'artifacts/syn-43', 'artifacts/syn-44'
)
Invoke-UShield examples/compare_abstention_review.py @runs --require-expanded-icmp-syn --slots 100 --slots 500 --slots 1000 --output (Join-Path $session 'icmp-syn-abstention-review.json')
```

L’option vérifie la présence des six cellules distinctes, la sélection des 68 CSV, leurs empreintes communes, le split par fichiers et les paramètres d’échantillonnage avant de lire les prédictions. Le comparateur recalcule ensuite les métriques et contrôle les décisions gelées. Pour chaque modèle, seed et test, donner les effectifs ID/OOD, les alertes correctes émises, celles présentes dans la file et les bénins revus. Donner le total `émises + correctes dans la file` comme borne rétrospective. Garder les deux comparaisons, à places utilisées identiques (`policies`) et à plafond demandé commun (`policies_at_requested_cap`). Noter les files vides, les saturations et les bornes des ex æquo. Pour une cellule manquante, consigner le trou, puis utiliser le pilote pour la produire avec les sources vérifiées. [Politique de revue](ADVISORY_REVIEW.md#revoir-les-abstentions-après-rejet)

Si seules certaines cellules sont disponibles, un rapport provisoire peut utiliser leurs chemins sans `--require-expanded-icmp-syn`. Le nommer `icmp-syn-abstention-review-partial.json` et lister les cellules absentes dans la passation. Produire le rapport final avec le contrôle des six cellules.

## Batch 2 · Rejet avec deux plafonds en validation

Utiliser la branche `experiments/support-alert-budget` ou une révision de `main` qui contient `--support-budget`. Fixer les valeurs avant de lancer la série. La proposition exploratoire est de retenir au plus **2 % des alertes correctes en validation** et **10 % des lignes bénignes en validation**. Le dénominateur du premier plafond est le nombre d’attaques que le modèle signale correctement sur validation. Le second couvre tous les bénins de la partition. L’arrondi du nombre maximal se fait à l’entier inférieur. [PR #40](https://github.com/keynepekar/u-shield/pull/40)

```powershell
$smoke = Join-Path $session 'support-budget-smoke'
Invoke-UShield examples/synthetic_pipeline.py --support-budget 2 10 --output $smoke
Invoke-UShield -m ushield.evaluation $smoke
$raw = (Resolve-Path (Read-Host 'Chemin du dossier des 68 CSV préparés')).Path
$sources = (Resolve-Path (Join-Path $raw 'pilot_sources_observed.json')).Path
$run = Join-Path $session 'udp-42-support-budget'
Invoke-UShield examples/public_pilot.py --raw-root $raw --sources $sources --split file-disjoint --held-out UDP --seed 42 --per-file 1000 --support cdist --support-budget 2 10 --output $run
Invoke-UShield -m ushield.evaluation $run
Invoke-UShield examples/review_pilot.py splits $run --raw-root $raw --sources $sources --output (Join-Path $session 'udp-42-split-check.json')
```

Comparer forêt seule, marge, support au réglage historique et `sl_support_budget` dans le même run. Vérifier dans `manifest.json` que les deux comptes `withheld` de chaque modèle ne dépassent pas leurs `max_count` sur validation. Rapporter le rappel, les fausses alertes, l’abstention bénigne et la couverture sur ID et OOD. Si les budgets sont dépassés sur OOD, publier l’écart avec les effectifs. Ne pas revenir sur validation en fonction de ce que montre le test. Répéter ensuite les réglages figés sur ICMP et SYN. Le tableau du papier reste celui de l’étude terminée tant que ces essais ne sont pas vérifiés.

## Batch 3 · Vérifier le support compilé sur ICMP et SYN

Commencer en seed 42. Les deux bras emploient le même SHA de code, le même venv, les mêmes sources, la même seed et 1 000 lignes échantillonnées par fichier. Ce comparateur vérifie les verdicts de la politique historique `sl_support`. Utiliser les politiques par défaut pour cette mesure.

```powershell
$raw = (Resolve-Path (Read-Host 'Chemin du dossier des 68 CSV préparés')).Path
$sources = (Resolve-Path (Join-Path $raw 'pilot_sources_observed.json')).Path
foreach ($subtype in @('ICMP', 'SYN')) {
  $tag = $subtype.ToLowerInvariant()
  foreach ($backend in @('exact', 'cdist')) {
    $run = Join-Path $session "${tag}-42-${backend}"
    $timer = [Diagnostics.Stopwatch]::StartNew()
    Invoke-UShield examples/public_pilot.py --raw-root $raw --sources $sources --split file-disjoint --held-out $subtype --seed 42 --per-file 1000 --hist-gradient-boosting --support $backend --profile --output $run
    $timer.Stop()
    "${tag} ${backend}: $($timer.Elapsed.TotalSeconds) seconds" | Add-Content (Join-Path $session 'wall-times.txt')
  }
  Invoke-UShield examples/compare_support.py (Join-Path $session "${tag}-42-exact") (Join-Path $session "${tag}-42-cdist") --require-identical-verdicts --output (Join-Path $session "${tag}-42-support-parity.json")
}
```

Le code de retour `0` confirme la parité des verdicts `sl_support`. Le code `1` signifie que des verdicts diffèrent et le JSON détaille ces écarts par modèle et test. Le code `2` signale un export ou un appariement invalide. Conserver le rapport et les runs pour expliquer une différence avant de comparer les temps. Relever le temps CPU par phase dans `profile.json`, le temps mur total du pilote et le pic RAM avec le même outil Windows dans les deux bras. Le temps mur du pilote comprend la lecture et l’échantillonnage des CSV. Pour comparer le gain de 9,55× documenté sur UDP, utiliser les temps de scoring test de `profile.json`. [Budgets CPU](CPU_RUN_DECISION.md) · [Benchmark UDP](experiments/cpu-support-68/CPU_SUPPORT_68.md)

## Clôturer le dossier expérimental

- Rattacher les agrégats des runs et le contrôle ICMP de référence à [#18](https://github.com/keynepekar/u-shield/issues/18). Rattacher commandes, temps, pic RAM et parité à [#23](https://github.com/keynepekar/u-shield/issues/23). Garder les références par ligne et le ZIP hors Git.
- Pour aller vers une évaluation par session, chercher le registre d’origine du corpus reliant les fichiers à leurs captures. Les 68 empreintes CSV vérifiées et les chemins PCAP candidats documentent les fichiers. Les groupes de capture restent indéterminés. [Provenance](experiments/capture-provenance/PROVENANCE.md)
- Si le projet s’arrête à la soutenance, garder ces lots comme questions expérimentales ouvertes. Le manuscrit rapporte les expériences terminées et situe les limites de l’étude. [Brouillon du papier](PAPER_DRAFT.md)

Résumé de session à laisser au prochain agent : SHA et version Python, six cellules trouvées ou manquantes, étapes terminées et raisons des arrêts, chemins des résultats agrégés, écarts de verdicts et éventuels dépassements de budget. Distinguer les contrôles synthétiques des mesures CICIoT2023.
