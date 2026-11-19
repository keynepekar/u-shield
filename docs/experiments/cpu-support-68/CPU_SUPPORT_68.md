# Benchmark CPU du support · 68 CSV · UDP réservé

Mesuré sur CICIoT2023 public le 20 novembre 2026. Trois passages pour chaque méthode sur **le même split, seed 42**. Les répétitions mesurent la variabilité d’exécution. Les rotations ICMP et SYN nécessitent des comparatifs distincts.

## Décision pour la prochaine expérience

- **cdist** préserve tous les verdicts SL des trois modèles, avec un scoring médian **9.55×** plus rapide. À conserver comme option exacte pour les prochaines mesures CPU, avec la référence exacte pour les contrôles.
- **MiniBatchKMeans** et **e-means** accélèrent le scoring de **86.19×** et **83.92×**. Ils dépassent le plafond exploratoire de deux points sur les abstentions bénignes dès le test ID, avec des hausses de **7.11** et **13.51** points. Les écarts OOD décrivent le test réservé.

## Conditions et contrôles

- Windows 11 (build 26300), Intel Core i7-12700H, 31,7 Gio visibles, Python 3.12.10, scikit-learn 1.9.1, NumPy 2.5.5, SciPy 1.18.1, Faiss CPU 1.16.0. Un thread natif. Chaque passage lance un processus Windows distinct.
- 1 000 lignes échantillonnées par fichier. Après filtrage, 9 183 lignes de train, 9 273 de calibration, 9 049 de validation ID, 8 197 de test ID (7 198 attaques, 999 bénins) et 21 999 de test OOD (21 000 UDP réservés, mêmes 999 bénins). Les groupes de capture restent à établir.
- Logistique, Random Forest et HistGradientBoosting sont réentraînés dans chaque processus. Les méthodes à prototypes utilisent 64 centres. Le scale et le seuil de rejet sont établis pour chaque méthode sur la validation ID, à une cible de couverture de 90 %. Les réglages, modèles, scores et prédictions binaires sont identiques dans les trois comparatifs appariés.
- Code mesuré `5d45e7e77b2ff7afbe1f5c7c032a15d42a4c664e`. Source `CSV.zip` SHA-256 `e211e878d2f39226ea3a854683f91ae6175b628807ee96eeecb7a04a36a28dbd`. Manifeste de split SHA-256 `f4af792849ab09a37370d5064cdbbafeed4b682ad26d2a5effcaf950c64aeb68` pour les 12 runs, identique au run exact UDP seed 42 de la série 68 fichiers antérieure.
- Temps CPU mesurés par phase dans `profile.json`. Temps écoulé de l’entrée de l’évaluateur à la fin de la vérification et de l’export, hors lecture du cache et démarrage Python. Pic du jeu de travail Windows pour le processus entier. Les quatre méthodes tiennent dans le budget de 60 min et 8 Gio par passage.

## Temps et mémoire

Chaque cellule donne les passages 1, 2 et 3, puis la **médiane**. Le dernier ratio compare les médianes du scoring test.

| Support | Fit CPU, s | Validation CPU, s | Test CPU, s | Run écoulé, s | Pic mémoire, Mio | Accélération test |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| exact | 0.16 / 0.17 / 0.17 (**0.17**) | 15.31 / 17.09 / 15.61 (**15.61**) | 48.69 / 49.83 / 52.39 (**49.83**) | 70.53 / 73.32 / 75.93 (**73.32**) | 667.6 / 668.5 / 666.7 (**667.6**) | 1.00× |
| cdist | 0.17 / 0.17 / 0.20 (**0.17**) | 1.56 / 1.59 / 1.67 (**1.59**) | 5.14 / 5.22 / 5.33 (**5.22**) | 13.18 / 13.65 / 13.73 (**13.65**) | 654.9 / 655.9 / 656.3 (**655.9**) | 9.55× |
| minibatch-kmeans | 0.20 / 0.20 / 0.19 (**0.20**) | 0.17 / 0.19 / 0.19 (**0.19**) | 0.58 / 0.62 / 0.58 (**0.58**) | 7.09 / 7.59 / 7.25 (**7.25**) | 654.2 / 655.2 / 653.2 (**654.2**) | 86.19× |
| e-means | 0.20 / 0.22 / 0.20 (**0.20**) | 0.19 / 0.17 / 0.19 (**0.19**) | 0.58 / 0.61 / 0.59 (**0.59**) | 7.48 / 7.27 / 7.33 (**7.33**) | 662.0 / 658.3 / 661.2 (**661.2**) | 83.92× |

## Verdicts gelés sur validation

Les trois passages produisent les mêmes résultats. Le comparateur compte les changements par modèle et par test. Les taux d’attaque portent sur toutes les attaques, les taux bénins sur tous les bénins.

| Support | Test | Couverture | Attaques signalées | Fausses alertes | Abstentions bénignes | Verdicts SL changés par modèle |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| exact | ID | 93.13% | 7,083 / 7,198 | 0 / 999 | 448 / 999 | 0 |
| exact | OOD | 2.51% | 0 / 21,000 | 0 / 999 | 448 / 999 | 0 |
| cdist | ID | 93.13% | 7,083 / 7,198 | 0 / 999 | 448 / 999 | 0 |
| cdist | OOD | 2.51% | 0 / 21,000 | 0 / 999 | 448 / 999 | 0 |
| minibatch-kmeans | ID | 91.81% | 7,046 / 7,198 | 0 / 999 | 519 / 999 | 230 |
| minibatch-kmeans | OOD | 2.18% | 0 / 21,000 | 0 / 999 | 519 / 999 | 172 |
| e-means | ID | 91.64% | 7,096 / 7,198 | 0 / 999 | 583 / 999 | 248 |
| e-means | OOD | 1.89% | 0 / 21,000 | 0 / 999 | 583 / 999 | 190 |

Les trois modèles ont les mêmes comptes et nombre de verdicts modifiés. La forêt sans rejet signale 20 999 des 21 000 lignes UDP du test OOD. Pour les quatre supports, les 20 999 alertes correctes sont retenues, une attaque reçoit un verdict bénin, et le risque généralisé OOD est de 1 / 21 999. Les coûts détaillés sont dans les trois JSON appariés. La couverture réellement atteinte sur validation vaut 90.01% pour exact et cdist, 90.01% pour MiniBatchKMeans et 90.01% pour e-means.

## Reproduction

Le script construit le split avec `public_pilot.py`, puis lance quatre processus par passage. Le SHA du manifeste vient d’un snapshot local reconstruit. Tous les fichiers de calcul utilisés dans `src/` et `examples/public_pilot.py` correspondent au [commit GitHub 51895da](https://github.com/keynepekar/u-shield/commit/51895da2385cb60ed1385bd03601de3c31e0a40d).

Préparez les 68 CSV selon la [procédure du pilote étendu](../../EXPANDED_PILOT.md). Activez le venv Python 3.12.10 avec les versions ci-dessus. Lancez depuis la racine de la branche qui contient ce rapport et indiquez le chemin du checkout mesuré et du dossier des CSV.

```powershell
$code = (Resolve-Path (Read-Host 'Checkout du commit 51895da')).Path
$raw = (Resolve-Path (Read-Host 'Dossier des 68 CSV et du manifeste')).Path
$experiment = Join-Path (Get-Location) 'docs/experiments/cpu-support-68'
$env:PYTHONPATH = @((Join-Path $code 'src'), (Join-Path $code 'examples')) -join ';'
$output = Join-Path (Get-Location) "artifacts/support-68-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
New-Item -ItemType Directory -Path $output -ErrorAction Stop | Out-Null
Push-Location $output
try {
    python (Join-Path $experiment 'support-68-benchmark.py') $raw
    if ($LASTEXITCODE) { throw 'Échec du benchmark' }
    foreach ($i in 1..3) {
        python (Join-Path $code 'examples/compare_support.py') "$i-exact" "$i-cdist" "$i-minibatch-kmeans" "$i-e-means" --output "paired-$i.json"
        if ($LASTEXITCODE) { throw "Échec du comparateur au passage $i" }
    }
    python (Join-Path $experiment 'summarize_support.py') $output $output
    if ($LASTEXITCODE) { throw 'Échec du rapport' }
} finally {
    Pop-Location
}
```

Le ZIP, la copie du split par ligne, les prédictions et les logs complets restent locaux. Les comparaisons agrégées (`paired-1.json`, `paired-2.json`, `paired-3.json`) et `timings.csv` conservent les résultats par exécution. Le script `summarize_support.py` refait le rapport depuis le dossier complet des runs.
