# Exposition au sous-type cible et coût du rejet

Expérience exploratoire sur 68 CSV CICIoT2023, 1 000 lignes échantillonnées par fichier et seed 42. Les trois cibles ICMP, SYN et UDP sont traitées séparément. La régression logistique, la forêt aléatoire et le boosting d’histogrammes partagent les partitions. Le support utilise la distance exhaustive compilée cdist sur CPU.

Chaque paire conserve les mêmes lignes de calibration, validation et test. Le train exposé remplace un quart au plus des attaques de train, soit 2 028 ICMP, 2 343 SYN ou 2 045 UDP. Les lignes d’exposition viennent de fichiers distincts du test cible. Les vecteurs qui apparaissent dans ces deux ensembles sont écartés de la réserve d’exposition. Les modèles, les échelles de support et les seuils sont ajustés dans chaque bras, avec le train, la calibration et la validation prévus à cet effet.

| Cible | Attaques au test | Alertes forêt seule, cible absente → représentée | Alertes avec rejet SL, cible absente → représentée | Abstentions SL sur le bénin, cible absente → représentée |
| --- | ---: | ---: | ---: | ---: |
| ICMP | 14 000 | 14 000 → 14 000 | 0 → 13 908 | 537 → 526 sur 999 |
| SYN | 8 000 | 7 998 → 7 999 | 0 → 7 011 | 888 → 902 sur 1 000 |
| UDP | 11 000 | 11 000 → 11 000 | 0 → 10 953 | 448 → 377 sur 999 |

La forêt reconnaît déjà presque toutes les attaques des trois tests cibles dans les deux conditions. À budget égal, introduire la cible dans le train change surtout les alertes que le rejet retient dans ces essais. Le coût pour les bénins reste important et varie selon la cible. La comparaison porte sur un seed, des labels dérivés des dossiers et des splits par fichier. L’indépendance des captures reste à établir.

## Exécution et vérification

Le script local examples/paired_fit.py utilise le constructeur de la PR #31 et l’évaluateur commun du commit GitHub 51895da2385cb60ed1385bd03601de3c31e0a40d. Le venv est celui du prétest Windows CPU, avec Python 3.12.10. Ajouter src et examples du dépôt à PYTHONPATH, puis lancer le script depuis un dossier de sortie neuf en lui passant le dossier des 68 CSV et de leur manifeste. Chaque comparaison JSON contient les métriques ID et cible des trois modèles, dont rappel, couverture, fausses alertes, abstentions, Brier et log-loss.

Le constructeur valide les deux plans avant l’entraînement. Le script d’exécution a recomputé les métriques des fichiers de prédictions. La relecture distincte examples/verify_paired_exports.py a contrôlé les empreintes des plans, l’identité des ensembles de test et les 60 groupes de prédictions par cible. Les identifiants et les sorties détaillées restent locaux. Le nom ood dans les artefacts de l’évaluateur désigne le test cible commun. Le bras exposé a vu le sous-type pendant l’entraînement.

## Vérification sur les seeds 43 et 44

Les répétitions appliquent le même plan et les mêmes contrôles à deux nouveaux échantillons et à deux nouvelles répartitions de fichiers. Les 18 entraînements des 9 paires sont terminés. Les 540 groupes de prédictions exportés ont passé les contrôles d’empreinte, de population et de comptes.

| Cible | Rappel SL avec cible absente, trois seeds | Rappel SL avec cible représentée, moyenne [min–max] | Moyenne des abstentions SL sur le bénin, absente → représentée |
| --- | ---: | ---: | ---: |
| ICMP | 0 % | 99,4 % [99,3–99,6] | 50,8 % → 48,5 % |
| SYN | 0 % | 85,0 % [80,7–87,6] | 86,0 % → 87,8 % |
| UDP | 0 % | 99,1 % [98,5–99,6] | 53,7 % → 50,3 % |

La forêt sans rejet repère la quasi-totalité des attaques dans la plupart des paires. Sur SYN au seed 44, elle passe de 6 989 à 8 000 attaques signalées sur 8 000 quand la cible entre dans le train. Les plages du graphique sont les valeurs minimum et maximum observées sur les trois seeds. La série utilise les mêmes 68 fichiers.

Les répétitions se lancent dans deux dossiers neufs en passant 43 ou 44 comme second argument à examples/paired_fit.py. Les sorties agrégées sont dans les fichiers comparison.json de chaque scénario et les résultats du contrôle dans les logs verify.log. [Figure en anglais](figures/paired-subtype-exposure.png)


## Commandes de reproduction

Dans un PowerShell à la racine du dépôt, avec le venv des dépendances CPU activé, préparer d’abord les 68 CSV en suivant le [pilote élargi](EXPANDED_PILOT.md). Adapter le chemin raw et utiliser un nouveau dossier de sortie.

```powershell
$repo = (Get-Location).Path
$env:PYTHONPATH = "$repo/src;$repo/examples"
$raw = 'C:/path/to/raw-expanded'
$work = New-Item -ItemType Directory 'artifacts/paired-42-44'
Set-Location $work.FullName
foreach ($seed in 42..44) {
    if ($seed -ne 42) {
        $subdir = New-Item -ItemType Directory "seed-$seed"
        Set-Location $subdir.FullName
    }
    python "$repo/examples/paired_fit.py" $raw $seed
    if ($LASTEXITCODE) { throw "Paired fit failed for seed $seed" }
    python "$repo/examples/verify_paired_exports.py"
    if ($LASTEXITCODE) { throw "Paired export verification failed for seed $seed" }
    Set-Location $work.FullName
}
python "$repo/examples/plot_paired_results.py"
```

Le dernier script utilise Matplotlib et produit la figure des trois seeds dans le dossier de sortie courant.

Les outils standard peuvent relire les deux bras avec `python -m ushield.evaluation ICMP/exposed` ou `python -m ushield.replay ICMP/exposed --evaluation ood`. Conserver `ICMP/plan.json` à côté des dossiers `held_out` et `exposed`. Les deux commandes contrôlent l’empreinte du plan et affichent le bras lu. Dans ce contexte `ood` désigne le test cible commun.
