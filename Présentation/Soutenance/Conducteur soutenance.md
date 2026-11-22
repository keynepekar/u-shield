# U-SHIELD · conducteur du 23 novembre

Gardez ce fichier ouvert sur le téléphone. Les slides et le replay sont en anglais, comme le checkpoint. Le texte à dire est en anglais, les repères en français.

## Présentation · 7 min

| Chrono | Écran | Point à dire |
| --- | --- | --- |
| 0:00–0:45 | Titre et trois verdicts | “When should a DDoS detector abstain? We test how the rule changes alerting on an attack subtype it never saw during training.” Pointer `ABSTAIN`. |
| 0:45–2:00 | Schéma de décision et GIF | “The forest proposes a verdict. The distance to training neighbours can make us withhold it.” Pointer le triangle animé et expliquer à quoi sert le support. |
| 2:00–3:10 | Schéma du split public | “We split by file and hold out ICMP, SYN or UDP in separate runs. We set the thresholds on validation before scoring the test.” Pointer la réutilisation des bénins du test ID. Les 68 CSV ne permettent pas de vérifier l’indépendance des sessions de capture. |
| 3:10–4:40 | Tableau UDP | “On 42,000 held-out UDP attack records, the forest flags 41,997. Margin rejection leaves nine alerts. Support rejection leaves thirteen, and withholds 604 of 1,999 benign verdicts.” Pointer les deux dénominateurs et la couverture. |
| 4:40–6:10 | Figure appariée | “The two arms use the same test rows and the same training size. When we replace some training attacks with examples of the target subtype, mean recall with rejection rises from zero to about 99% for ICMP and UDP and 85% for SYN.” Pointer les 87.8 % d’abstentions bénignes pour SYN exposé. |
| 6:10–7:00 | Conclusion | “Support rejection withheld many correct alerts. At a fixed review capacity, we can count how many of those alerts reach a reviewer and how many benign records also take a slot.” Garder le résultat détaillé de la revue des verdicts bénins pour les questions. |

## Démo · 5 min

Préparer le venv CPU du [démarrage rapide](../../README.md#quick-start) avant la séance. Depuis la racine du dépôt, tester le recalcul sans ouvrir le navigateur en répétition.

```powershell
& .\.venv\Scripts\python.exe 'Présentation/Demo/demo.py' --recalculate --render-only
```

En salle, relancer la commande sans `--render-only` pour afficher le résultat du calcul. Garder le [replay HTML autonome](Replay%20CICIoT2023.html) déjà ouvert dans un autre onglet. Les touches `0` → `1` → `4` → `5` suivent le conducteur. Les boutons donnent accès aux mêmes vues. Garder le PNG comme secours.

| Chrono | Action | Phrase repère |
| --- | --- | --- |
| 0:00–1:20 | Lancer le calcul synthétique | “We are fitting and running the models now on a synthetic fixture.” Pointer les 380 prédictions calculées, puis le verdict affiché. |
| 1:20–2:00 | `0` puis `1` · Passer au replay public | “These are selected predictions we computed beforehand on CICIoT2023.” Montrer les trois cartes et agrandir le cas bénin. |
| 2:00–3:30 | `4` · Comparer SYN et ICMP | “Both attack scores exceed 99%. The rule issues the SYN alert and withholds the ICMP alert.” Pointer les deux valeurs de `u` et le sous-type réservé. |
| 3:30–4:30 | `5` · Montrer le tableau UDP | “This is a separate aggregate test. The forest flags 41,997 of 42,000 attacks. With support rejection, thirteen alerts remain.” Pointer aussi les 604 abstentions bénignes. |
| 4:30–5:00 | Passer aux questions | “We measured the review queues on UDP, ICMP and SYN. They tell us which alerts enter review and how many places that uses.” Les décisions d’un réviseur restent une question ouverte. |

Le replay est produit depuis trois prédictions enregistrées du pilote public ICMP, seed 42. Le run a échantillonné 1 000 lignes par fichier sur 16 CSV, soit 16 000 avant filtrage et 15 649 après filtrage. Le test ID compte 2 893 lignes. Le test OOD réunit 4 000 attaques ICMP réservées et les 1 000 lignes bénignes du test ID. Les graphes montrent **une ligne par carte**. Les résultats de benchmark affichés sur les diapositives viennent d’autres runs, avec leurs propres dénominateurs.

## Questions · 5 min

- **What does uncertainty mean here?** “It increases as a record gets farther from training support. We would need a separate evaluation to interpret it as a probability of error.”
- **Why hold out an attack subtype?** “It tests a harder scenario where the kind of attack is absent from training. The paired test also measures what changes when that kind is represented.”
- **Does a high attack score guarantee an alert?** “A record can receive a high attack score and be withheld by the support rule. The review cost is visible in coverage and abstention counts.”
- **What did the equal-capacity review measure?** “It ranked records the classifier initially called benign. At five percent capacity, support and margin tied in 26 of 30 comparisons. At ten percent, 27 of the 30 queues already contained every eligible record.” [Résultats de revue](https://github.com/keynepekar/u-shield/pull/33)
- **How much data was used?** “The three-seed paired experiment uses a selection of 68 source CSV files. The large UDP slide uses 136,000 sampled rows across the experiment and 43,999 rows in its OOD test.”
- **Can we claim capture independence?** “The train, validation and test files are disjoint. We still need publisher metadata to establish which files come from independent capture sessions.”
- **Did the validation caps transfer to held-out traffic?** “Both caps held on known validation. On the 21,000-attack UDP test, budgeted support issued 20,665 correct alerts. It still withheld most correct alerts on ICMP and SYN.” Le run UDP de la diapo contient 42 000 attaques. [Résultats des trois rotations](../../docs/experiments/pc-batches-2026-11-20/PC_BATCH_RESULTS.md#rejet-avec-deux-plafonds-appris-sur-validation)

## Préparation de la salle

1. Ouvrir **U-SHIELD - Soutenance.pptx** en mode diaporama. Les six écrans suivent le conducteur. Vérifier la lecture du GIF du triangle sur le PC de la salle.
2. Préparer le terminal dans le clone, lancer le contrôle `--recalculate --render-only` avec le venv de la salle et ouvrir le replay dans un onglet séparé. Garder le PNG sur le bureau.
3. Faire la répétition orale à deux avec un minuteur **7:00 → 5:00 → 5:00**. Les repères ci-dessus permettent de sauter le détail d’un score si l’on dépasse le temps.
