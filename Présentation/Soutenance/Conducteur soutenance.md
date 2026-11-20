# U-SHIELD · conducteur du 23 novembre

Gardez ce fichier ouvert sur le téléphone. Les slides et le replay sont en anglais, comme le checkpoint. Le texte à dire est en anglais, les repères en français.

## Présentation · 7 min

| Chrono | Écran | Point à dire |
| --- | --- | --- |
| 0:00–0:45 | SYN et ICMP | “Both records score above 99%. The detector alerts on SYN and abstains on held-out ICMP. How many correct alerts does that rule withhold?” Préciser que ce sont deux exemples choisis. |
| 0:45–2:00 | Schéma de décision | “The forest proposes a verdict. The distance to training neighbours can make us withhold it.” Suivre les deux chemins jusqu’à la décision. Le triangle revient dans la démo. |
| 2:00–3:10 | Schéma du split public | “We split by file and hold out ICMP, SYN or UDP in separate runs. We set the thresholds on validation before scoring the test.” Pointer la réutilisation des bénins du test ID. Les 68 CSV ne permettent pas de vérifier l’indépendance des sessions de capture. |
| 3:10–4:40 | Tableau UDP | “On 42,000 held-out UDP attack records, the forest flags 41,997. Margin rejection leaves nine alerts. Support rejection leaves thirteen, and withholds 604 of 1,999 benign verdicts.” Pointer les deux dénominateurs et la couverture. |
| 4:40–6:10 | Figure appariée | “The two arms use the same test rows and the same training size. When we replace some training attacks with examples of the target subtype, mean recall with rejection rises from zero to about 99% for ICMP and UDP and 85% for SYN.” Pointer les 87.8 % d’abstentions bénignes pour SYN exposé. |
| 6:10–7:00 | Conclusion | “Support rejection withheld many correct alerts. At a fixed review capacity, we can count how many of those alerts reach a reviewer and how many benign records also take a slot.” Garder le résultat détaillé de la revue des verdicts bénins pour les questions. |

## Démo · 5 min

Ouvrir **Lancer le replay.cmd**. Le HTML est autonome. En projection, les touches `0` → `1` → `4` → `5` suivent le déroulé ci-dessous. Les touches `2` et `3` isolent SYN et ICMP. Les boutons donnent accès aux mêmes vues. Ouvrir **Replay CICIoT2023.png** si le navigateur ne s’ouvre pas.

| Chrono | Action | Phrase repère |
| --- | --- | --- |
| 0:00–0:40 | `0` · Montrer les trois cartes | “These are three selected examples from the CICIoT2023 public dataset. The replay loads predictions we computed beforehand. Each card shows one record.” |
| 0:40–1:20 | `1` · Agrandir Benign | “The forest gives this record a low attack score. The support is sufficient, so the final verdict is benign.” Il s’agit d’un exemple du test ID. |
| 1:20–2:15 | `4` · Comparer SYN et ICMP | “The forest leans strongly toward attack for both records. The SYN example gets an alert. The rule withholds the ICMP alert because it has low training support.” SYN vient du test ID. ICMP est le sous-type réservé pour le test OOD. |
| 2:15–3:05 | Pointer les deux scores et les valeurs b, d, u | “The forest attack score says how strongly the forest leans toward attack. The SL projection combines belief in attack with half of the uncertainty. The decision to abstain uses support.” C’est la séparation entre le diagnostic et la décision qui compte. |
| 3:05–4:15 | `5` · Montrer le tableau UDP | “This is a separate aggregate test. On 42,000 held-out UDP attack records, the forest flags 41,997. With support rejection, thirteen alerts remain.” Laisser quelques secondes pour lire le coût sur les bénins et la couverture. |
| 4:15–5:00 | Passer aux questions | “We learned where the current rejection rule is too conservative. We checked the abstention queues at fixed capacity on UDP. We would repeat the check on ICMP and SYN and measure what a reviewer can recover.” |

Le replay est produit depuis trois prédictions enregistrées du pilote public ICMP, seed 42. Le run a échantillonné 1 000 lignes par fichier sur 16 CSV, soit 16 000 avant filtrage et 15 649 après filtrage. Le test ID compte 2 893 lignes. Le test OOD réunit 4 000 attaques ICMP réservées et les 1 000 lignes bénignes du test ID. Les graphes montrent **une ligne par carte**. Les résultats de benchmark affichés sur les diapositives viennent d’autres runs, avec leurs propres dénominateurs.

## Questions · 5 min

- **What does uncertainty mean here?** “It increases as a record gets farther from training support. We would need a separate evaluation to interpret it as a probability of error.”
- **Why hold out an attack subtype?** “It tests a harder scenario where the kind of attack is absent from training. The paired test also measures what changes when that kind is represented.”
- **Does a high attack score guarantee an alert?** “A record can receive a high attack score and be withheld by the support rule. The review cost is visible in coverage and abstention counts.”
- **What did the equal-capacity review measure?** “It ranked records the classifier initially called benign. At five percent capacity, support and margin tied in 26 of 30 comparisons. At ten percent, 27 of the 30 queues already contained every eligible record.” [Résultats de revue](https://github.com/keynepekar/u-shield/pull/33)
- **How much data was used?** “The three-seed paired experiment uses a selection of 68 source CSV files. The large UDP slide uses 136,000 sampled rows across the experiment and 43,999 rows in its OOD test.”
- **Can we claim capture independence?** “The train, validation and test files are disjoint. We still need publisher metadata to establish which files come from independent capture sessions.”

## Préparation de la salle

1. Ouvrir **U-SHIELD - Soutenance.pptx** en mode diaporama. Les six écrans suivent le conducteur. Vérifier la lecture du GIF du triangle sur le PC de la salle.
2. Ouvrir le replay et le garder dans un onglet séparé. Garder aussi le PNG sur le bureau. Le replay et le PNG n’ont aucune dépendance Python.
3. Faire la répétition orale à deux avec un minuteur **7:00 → 5:00 → 5:00**. Les repères ci-dessus permettent de sauter le détail d’un score si l’on dépasse le temps.
