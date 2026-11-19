# U-SHIELD · conducteur du 23 novembre

Gardez ce fichier ouvert sur le téléphone. Les slides et le replay sont en anglais, comme le checkpoint. Le texte à dire est en anglais, les repères en français.

## Présentation · 7 min

| Chrono | Écran | Point à dire |
| --- | --- | --- |
| 0:00–0:45 | Titre, question | “Can a DDoS detector tell us when to withhold its verdict on traffic unlike its training examples?” On classe chaque ligne en attaque ou bénin, avec une possibilité d’abstention. |
| 0:45–2:00 | GIF du triangle et schéma | “The forest estimates how attack-like the record looks. Nearby training examples provide support. The opinion shows belief in attack, belief in benign, and uncertainty. Low support can trigger abstention.” Montrer une seule trajectoire dans le GIF. |
| 2:00–3:10 | Schéma du split | “We split by file, reserve a target attack subtype for testing, and set thresholds using validation. The experiments cover 68 CSV files. Capture-session independence is still unverified.” Montrer le chemin train, calibration, validation, test et la flèche du sous-type réservé. |
| 3:10–4:40 | Résultats, diapo 1 | “On 42,000 held-out UDP attack records, the forest flags 41,997. Adding margin rejection leaves nine alerts. Support-based rejection leaves thirteen, and withholds 604 of 1,999 benign verdicts.” Montrer les deux dénominateurs et la couverture. |
| 4:40–6:10 | Résultats, diapo 2 | “Here the test rows stay fixed. We change whether the training set includes the target subtype. For the support policy, mean recall rises from zero to roughly 99% for ICMP and UDP, and 85% for SYN. Benign abstention still deserves attention.” Pointer la colonne au coût SYN. |
| 6:10–7:00 | Conclusion | “The support rule can withhold correct alerts. In a separate review of benign predictions, at five percent capacity, support put one more missed attack in the queue in two of thirty comparisons. Reviewing abstentions is the next experiment.” Garder la limite sur les captures pour les questions. |

## Démo · 5 min

Ouvrir **Lancer le replay.cmd**. Le HTML est autonome. En projection, les touches `0` → `1` → `4` → `5` suivent le déroulé ci-dessous. Les touches `2` et `3` isolent SYN et ICMP. Les boutons donnent accès aux mêmes vues. Ouvrir **Replay CICIoT2023.png** si le navigateur ne s’ouvre pas.

| Chrono | Action | Phrase repère |
| --- | --- | --- |
| 0:00–0:40 | `0` · Montrer les trois cartes | “These are three selected examples from the CICIoT2023 public dataset. The replay loads predictions we computed beforehand. Each card shows one record.” |
| 0:40–1:20 | `1` · Agrandir Benign | “The forest gives this record a low attack score. The support is sufficient, so the final verdict is benign.” Il s’agit d’un exemple du test ID. |
| 1:20–2:15 | `4` · Comparer SYN et ICMP | “The forest leans strongly toward attack for both records. The SYN example gets an alert. The rule withholds the ICMP alert because it has low training support.” SYN vient du test ID. ICMP est le sous-type réservé pour le test OOD. |
| 2:15–3:05 | Pointer les deux scores et les valeurs b, d, u | “The forest attack score says how strongly the forest leans toward attack. The SL projection combines belief in attack with half of the uncertainty. The decision to abstain uses support.” C’est la séparation entre le diagnostic et la décision qui compte. |
| 3:05–4:15 | `5` · Montrer le tableau UDP | “This is a separate aggregate test. On 42,000 held-out UDP attack records, the forest flags 41,997. With support rejection, thirteen alerts remain.” Laisser quelques secondes pour lire le coût sur les bénins et la couverture. |
| 4:15–5:00 | Passer aux questions | “We learned where the current rejection rule is too conservative. Next we would count which alerts a review queue for abstentions could recover at a fixed capacity.” |

Le replay est produit depuis trois prédictions enregistrées du pilote public ICMP, seed 42. Le run a échantillonné 1 000 lignes par fichier sur 16 CSV, soit 16 000 avant filtrage et 15 649 après filtrage. Le test ID compte 2 893 lignes. Le test OOD réunit 4 000 attaques ICMP réservées et les 1 000 lignes bénignes du test ID. Les graphes montrent **une ligne par carte**. Les résultats de benchmark affichés sur les diapositives viennent d’autres runs, avec leurs propres dénominateurs.

## Questions · 5 min

- **What does uncertainty mean here?** “It increases as a record gets farther from training support. We would need a separate evaluation to interpret it as a probability of error.”
- **Why hold out an attack subtype?** “It tests a harder scenario where the kind of attack is absent from training. The paired test also measures what changes when that kind is represented.”
- **Does a high attack score guarantee an alert?** “A record can receive a high attack score and be withheld by the support rule. The review cost is visible in coverage and abstention counts.”
- **What did the equal-capacity review measure?** “It ranked records the classifier initially called benign. At five percent capacity, support and margin tied in 26 of 30 comparisons. At ten percent, 27 of the 30 queues already contained every eligible record.” [Résultats de revue](https://github.com/keynepekar/u-shield/pull/33)
- **How much data was used?** “The three-seed paired experiment uses a selection of 68 source CSV files. The large UDP slide uses 136,000 sampled rows across the experiment and 43,999 rows in its OOD test.”
- **Can we claim capture independence?** “The train, validation and test files are disjoint. We still need publisher metadata to establish which files come from independent capture sessions.”

## Préparation de la salle

1. Insérer les deux diapos de **Resultats U-SHIELD.pptx** après le split ou ouvrir le fichier séparément. Vérifier le GIF du deck principal.
2. Ouvrir le replay et le garder dans un onglet séparé. Garder aussi le PNG sur le bureau. Le replay et le PNG n’ont aucune dépendance Python.
3. Faire la répétition orale à deux avec un minuteur **7:00 → 5:00 → 5:00**. Les repères ci-dessus permettent de sauter le détail d’un score si l’on dépasse le temps.
