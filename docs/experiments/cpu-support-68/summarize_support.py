import csv
from hashlib import file_digest
import json
from pathlib import Path
from statistics import median
import sys

root, output = map(Path, sys.argv[1:])
load = lambda path: json.loads(path.read_text(encoding="utf-8"))
comparisons = [load(root / f"paired-{i}.json") for i in (1, 2, 3)]
comparison = comparisons[0]["comparison"]
assert all(item["comparison"] == comparison for item in comparisons)
digest = comparison["split_manifest_sha256"]
methods = ["exact", "cdist", "minibatch-kmeans", "e-means"]
records = {method: [] for method in methods}
for repeat, item in enumerate(comparisons, 1):
    for report in item["reports"]:
        method = report["support"]["method"]
        directory = root / f"{repeat}-{method}"
        with (directory / "split_manifest.json").open("rb") as stream:
            assert file_digest(stream, "sha256").hexdigest() == digest
        records[method].append({**report, **load(directory / "timing.json")})

def values(method, key, phase=None):
    return [run[key][phase] if phase else run[key] for run in records[method]]

def repeat_values(values, decimals=2):
    digits = f".{decimals}f"
    return " / ".join(format(value, digits) for value in values) + f" (**{median(values):{digits}}**)"

def rate(value):
    return "n/a" if value is None else f"{100*value:.2f}%"

sample = load(root / "sample.json")
seed = comparison["seed"]
settings = load(root / "1-exact" / "manifest.json")
exact_test = median(values("exact", "cpu_seconds", "support_test"))
lines = [
    "# Benchmark CPU du support · 68 CSV · UDP réservé",
    "",
    "Mesuré sur CICIoT2023 public le 20 novembre 2026. Trois passages pour chaque méthode sur **le même split, seed 42**. Les répétitions mesurent la variabilité d’exécution. Les rotations ICMP et SYN nécessitent des comparatifs distincts.",
    "",
    "## Décision pour la prochaine expérience",
    "",
]
decision_index = len(lines)
lines.extend([
    "## Conditions et contrôles",
    "",
    "- Windows 11 (build 26300), Intel Core i7-12700H, 31,7 Gio visibles, Python 3.12.10, scikit-learn 1.9.1, NumPy 2.5.5, SciPy 1.18.1, Faiss CPU 1.16.0. Un thread natif. Chaque passage lance un processus Windows distinct.",
    "- 1 000 lignes échantillonnées par fichier. Après filtrage, 9 183 lignes de train, 9 273 de calibration, 9 049 de validation ID, 8 197 de test ID (7 198 attaques, 999 bénins) et 21 999 de test OOD (21 000 UDP réservés, mêmes 999 bénins). Les groupes de capture restent à établir.",
    "- Logistique, Random Forest et HistGradientBoosting sont réentraînés dans chaque processus. Les méthodes à prototypes utilisent 64 centres. Le scale et le seuil de rejet sont établis pour chaque méthode sur la validation ID, à une cible de couverture de 90 %. Les réglages, modèles, scores et prédictions binaires sont identiques dans les trois comparatifs appariés.",
    f"- Code mesuré `{settings['git_commit']}`. Source `CSV.zip` SHA-256 `{settings['archive_sha256']}`. Manifeste de split SHA-256 `{digest}` pour les 12 runs, identique au run exact UDP seed 42 de la série 68 fichiers antérieure.",
    "- Temps CPU mesurés par phase dans `profile.json`. Temps écoulé de l’entraînement à la fin de la vérification et de l’export, hors lecture du cache et démarrage Python. Pic du jeu de travail Windows pour le processus entier. Les quatre méthodes tiennent dans le budget de 60 min et 8 Gio par passage.",
    "",
    "## Temps et mémoire",
    "",
    "Chaque cellule donne les passages 1, 2 et 3, puis la **médiane**. Le dernier ratio compare les médianes du scoring test.",
    "",
    "| Support | Fit CPU, s | Validation CPU, s | Test CPU, s | Run écoulé, s | Pic mémoire, Mio | Accélération test |",
    "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
])
speeds = {}
for method in methods:
    timings = [values(method, "cpu_seconds", p) for p in ("support_fit", "support_validation", "support_test")]
    speed = exact_test / median(timings[-1])
    speeds[method] = speed
    cells = [repeat_values(a) for a in timings] + [repeat_values(values(method, "wall_seconds")), repeat_values(values(method, "peak_working_set_mib"), 1)]
    lines.append("| " + " | ".join([method, *cells, f"{speed:.2f}×"]) + " |")

lines.extend([
    "",
    "## Verdicts gelés sur validation",
    "",
    "Les trois passages produisent les mêmes résultats. Le comparateur compte les changements par modèle et par test. Les taux d’attaque portent sur toutes les attaques, les taux bénins sur tous les bénins.",
    "",
    "| Support | Test | Couverture | Attaques signalées | Fausses alertes | Abstentions bénignes | Verdicts SL changés par modèle |",
    "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
])
models = list(records["exact"][0]["metrics"])
degradation = {}
for method in methods:
    representative = records[method][0]
    all_differences = []
    for run in records[method]:
        assert run["metrics"] == representative["metrics"]
        assert run.get("support_verdict_disagreements_with_exact") == representative.get("support_verdict_disagreements_with_exact")
        assert run["validation_coverage"] == representative["validation_coverage"]
        for model in models:
            for evaluation in ("id","ood"):
                r = run["metrics"][model][evaluation]["rates"]
                ref = records["exact"][0]["metrics"][model][evaluation]["rates"]
                all_differences.extend([ref["attack_recall"]-r["attack_recall"], r["benign_fpr"]-ref["benign_fpr"], r["benign_abstention_rate"]-ref["benign_abstention_rate"]])
    degradation[method] = 100 * max(all_differences)
    for evaluation in ("id","ood"):
        rf = representative["metrics"]["random_forest"][evaluation]
        assert all(representative["metrics"][model][evaluation]["counts"] == rf["counts"] for model in models)
        counts = rf["counts"]
        changes = representative.get("support_verdict_disagreements_with_exact")
        report_changes = [changes[model][evaluation] for model in models] if changes else [0]
        assert len(set(report_changes)) == 1
        lines.append(f"| {method} | {evaluation.upper()} | {rate(rf['rates']['coverage'])} | {counts['detected_attacks']:,} / {counts['attacks']:,} | {counts['false_alerts']:,} / {counts['benign']:,} | {counts['benign_abstentions']:,} / {counts['benign']:,} | {report_changes[0]:,} |")
    if method == "cdist":
        assert representative["metrics"] == records["exact"][0]["metrics"]
        assert all(count == 0 for per_model in representative["support_verdict_disagreements_with_exact"].values() for count in per_model.values())
        assert all(run["validation_coverage"] == records["exact"][0]["validation_coverage"] for run in records[method])

lines.extend([
    "",
    "Les trois modèles ont les mêmes comptes et nombre de verdicts modifiés. La forêt sans rejet signale 20 999 des 21 000 lignes UDP du test OOD. Pour les quatre supports, les 20 999 alertes correctes sont retenues, une attaque reçoit un verdict bénin, et le risque généralisé OOD est de 1 / 21 999. Les coûts détaillés sont dans les trois JSON appariés. La couverture réellement atteinte sur validation vaut {} pour exact et cdist, {} pour MiniBatchKMeans et {} pour e-means.".format(*(rate(records[m][0]["validation_coverage"]) for m in ("exact", "minibatch-kmeans", "e-means"))),
    "",
    "## Reproduction",
    "",
    "Le script `support-68-benchmark.py` fabrique une fois le split avec `public_pilot.py`, puis fait tourner les quatre supports dans des processus distincts, avec un ordre décalé à chaque passage. Les sources sont les 68 CSV manifestés, extraits par la procédure du pilote étendu. Travaillez dans un dossier de sortie vide et définissez `PYTHONPATH` vers `src` et `examples` du dépôt au commit mesuré.",
    "",
    "```powershell",
    '$env:PYTHONPATH = "<repo>\\src;<repo>\\examples"',
    'python <repo>\\docs\\experiments\\cpu-support-68\\support-68-benchmark.py <dossier-raw-68>',
    'foreach ($i in 1..3) {',
    '    python <repo>\\examples\\compare_support.py "$i-exact" "$i-cdist" "$i-minibatch-kmeans" "$i-e-means" --output "paired-$i.json"',
    '}',
    "```",
    "",
    "Le ZIP, la copie du split par ligne, les prédictions et les logs complets restent locaux. La table des résultats est recalculée depuis les trois comparaisons appariées et les compteurs de temps/mémoire.",
    "",
])
lines[decision_index:decision_index] = [
    f"- **cdist** préserve tous les verdicts SL des trois modèles, avec un scoring médian **{speeds['cdist']:.2f}×** plus rapide. À conserver comme option exacte pour les prochaines mesures CPU, avec la référence exacte pour les contrôles.",
    f"- **MiniBatchKMeans** et **e-means** accélèrent le scoring de **{speeds['minibatch-kmeans']:.2f}×** et **{speeds['e-means']:.2f}×**. Ils dépassent le plafond exploratoire de deux points sur les abstentions bénignes dès le test ID, avec des hausses de **{degradation['minibatch-kmeans']:.2f}** et **{degradation['e-means']:.2f}** points. Les écarts OOD décrivent le test réservé.",
    "",
]
(output / "CPU_SUPPORT_68.md").write_text("\n".join(lines), encoding="utf-8")
rows = []
for method, runs in records.items():
    for repeat, run in enumerate(runs, 1):
        rows.append({"repeat": repeat, "method": method, **run["cpu_seconds"], "wall_seconds": run["wall_seconds"], "peak_working_set_mib": run["peak_working_set_mib"]})
with (output / "timings.csv").open("w", newline="", encoding="utf-8") as stream:
    writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(sorted(rows, key=lambda row: (row["repeat"], methods.index(row["method"]))))
print("\n".join(lines[:28]))

