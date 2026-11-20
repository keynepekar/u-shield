# Reprise des essais sur le PC avec CICIoT2023

Le dépôt contient déjà les comparaisons appariées, les agrégats de revue UDP et les mesures CPU UDP. Le prochain résultat à produire est la revue des abstentions sur ICMP et SYN à partir des exports existants. Le tableau UDP de la présentation utilise 42 000 attaques et le plafond à 1 000 places donne 1 013 alertes correctes au mieux après revue. Conserver ces chiffres comme référence. [Agrégats UDP](experiments/udp-abstention-review.json)

## Préparer la session

1. Lire [AGENTS.md](../AGENTS.md) et [la passation](HANDOFF.md). Vérifier la branche et `git rev-parse HEAD`. Suivre le venv CPU Windows verrouillé. Conserver les sorties par ligne et l’archive sur le PC. [Environnement](PROTOTYPE_SUPPORT.md)
2. Repérer la sélection de 68 CSV, le fichier `pilot_sources_observed.json` et les répertoires d’artefacts existants. Pour chaque run, `manifest.json`, `split_manifest.json`, `predictions.csv` et `metrics.json` doivent accompagner les résultats. Garder les sorties dans des chemins neufs dans `artifacts/`.
3. Noter les commandes et versions, le SHA du code utilisé et les empreintes du split. Les budgets et règles sont fixés sur la validation connue avant de consulter les nouveaux résultats OOD.

## Batch 1 · Revue ICMP et SYN à partir des six exports

Utiliser les runs avec 68 sources, 1 000 lignes échantillonnées par fichier, stratégie `exploratory_file_disjoint`, et seeds 42 à 44 pour chacun de ICMP et SYN. Chercher ces valeurs dans `split_manifest.json` sous `sources`, `sampling`, `group_strategy`, `seed` et `held_out_subtype`. Si plusieurs runs correspondent à la même cellule, identifier l’export de référence via son empreinte de split et le registre local. Vérifier les six cellules avant la commande.

```powershell
$env:PYTHONPATH = (Resolve-Path src).Path
# Remplacer les six valeurs par les dossiers des exports existants.
$runs = @(
  'artifacts/icmp-42', 'artifacts/icmp-43', 'artifacts/icmp-44',
  'artifacts/syn-42', 'artifacts/syn-43', 'artifacts/syn-44'
)
foreach ($run in $runs) {
  python -m ushield.evaluation $run
  if ($LASTEXITCODE -ne 0) { throw "Invalid run: $run" }
}
python examples/compare_abstention_review.py @runs --slots 100 --slots 500 --slots 1000 --output artifacts/icmp-syn-abstention-review.json
if ($LASTEXITCODE -ne 0) { throw 'Review comparison failed' }
```

Le comparateur contrôle les décisions gelées. Pour chaque modèle, seed et test, donner les effectifs ID/OOD, les alertes correctes déjà émises, celles présentes dans la file et les bénins revus. Donner le total `émises + correctes dans la file` comme borne rétrospective de la revue. Garder les deux comparaisons, à places utilisées identiques (`policies`) et à plafond demandé commun (`policies_at_requested_cap`). Noter les files vides, les saturations et les bornes des ex æquo. Toute cellule manquante peut être reproduite ensuite avec la commande du pilote. [Politique de revue](ADVISORY_REVIEW.md#revoir-les-abstentions-après-rejet)

## Batch 2 · Rejet avec deux plafonds en validation

Utiliser la branche `experiments/support-alert-budget` ou une révision de `main` qui contient `--support-budget`. Fixer les valeurs avant de lancer la série. La proposition exploratoire est de retenir au plus **2 % des alertes correctes en validation** et **10 % des lignes bénignes en validation**. Le dénominateur du premier plafond est le nombre d’attaques que le modèle signale correctement sur validation. Le second couvre tous les bénins de la partition. L’arrondi du nombre maximal se fait à l’entier inférieur. [PR #40](https://github.com/keynepekar/u-shield/pull/40)

```powershell
python examples/synthetic_pipeline.py --support-budget 2 10 --output artifacts/support-budget-smoke
python -m ushield.evaluation artifacts/support-budget-smoke
$raw = Read-Host 'Chemin du dossier des 68 CSV préparés'
$sources = Join-Path $raw 'pilot_sources_observed.json'
python examples/public_pilot.py --raw-root $raw --sources $sources --split file-disjoint --held-out UDP --seed 42 --per-file 1000 --support cdist --support-budget 2 10 --output artifacts/udp-42-support-budget
python -m ushield.evaluation artifacts/udp-42-support-budget
```

Comparer forêt seule, marge, support au réglage historique et `sl_support_budget` dans le même run. Vérifier dans `manifest.json` que les deux comptes `withheld` de chaque modèle ne dépassent pas leurs `max_count` sur validation. Rapporter le rappel, les fausses alertes, l’abstention bénigne et la couverture sur ID et OOD. Si les budgets sont dépassés sur OOD, publier l’écart avec les effectifs. Ne pas revenir sur validation en fonction de ce que montre le test. Répéter ensuite les réglages figés sur ICMP et SYN. Le tableau du papier reste celui de l’étude terminée tant que ces essais ne sont pas vérifiés.

## Batch 3 · Vérifier le support compilé sur ICMP et SYN

Commencer en seed 42. Depuis le même checkout et le même venv, lancer la référence `exact` et `cdist` sur chaque sous-type avec `--profile`. Les deux bras utilisent les mêmes sources, la même seed et 1 000 lignes échantillonnées par fichier. Si le Batch 2 vient d’être exécuté, garder le même réglage de politique dans les deux bras, ou omettre `--support-budget` dans les deux.

```powershell
$raw = Read-Host 'Chemin du dossier des 68 CSV préparés'
$sources = Join-Path $raw 'pilot_sources_observed.json'
foreach ($subtype in @('ICMP', 'SYN')) {
  $tag = $subtype.ToLowerInvariant()
  foreach ($backend in @('exact', 'cdist')) {
    $run = "artifacts/${tag}-42-${backend}"
    python examples/public_pilot.py --raw-root $raw --sources $sources --split file-disjoint --held-out $subtype --seed 42 --per-file 1000 --support $backend --profile --output $run
    if ($LASTEXITCODE -ne 0) { throw "Pilot failed: $run" }
  }
  python examples/compare_support.py "artifacts/${tag}-42-exact" "artifacts/${tag}-42-cdist" --output "artifacts/${tag}-42-support-parity.json"
  if ($LASTEXITCODE -ne 0) { throw "Parity check failed: $tag" }
}
```

Vérifier le split, le calibrage et les verdicts. Relever temps CPU par phase dans `profile.json`, le temps mur et le pic RAM avec le même outil Windows. Documenter le CPU et les répétitions. Le gain de 9,55× déjà obtenu concerne le scoring test sur la référence UDP uniquement. [Budgets CPU](CPU_RUN_DECISION.md) · [Benchmark UDP](experiments/cpu-support-68/CPU_SUPPORT_68.md)

## Clôturer le dossier expérimental

- Rattacher les agrégats des runs et le contrôle ICMP de référence à [#18](https://github.com/keynepekar/u-shield/issues/18). Rattacher commandes, temps, pic RAM et parité à [#23](https://github.com/keynepekar/u-shield/issues/23). Garder les références par ligne et le ZIP hors Git.
- Pour aller vers une évaluation par session, chercher le registre d’origine du corpus reliant les fichiers à leurs captures. Les 68 empreintes CSV vérifiées et les chemins PCAP candidats documentent les fichiers. Les groupes de capture restent indéterminés. [Provenance](experiments/capture-provenance/PROVENANCE.md)
- Si le projet s’arrête à la soutenance, garder ces lots comme questions expérimentales ouvertes. Le manuscrit rapporte les expériences terminées et situe les limites de l’étude. [Brouillon du papier](PAPER_DRAFT.md)
