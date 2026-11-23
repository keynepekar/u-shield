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

## Démo · 5 min · Keyne et Arthur

Sur la diapo **CICIoT2023 offline replay**, basculer vers l’onglet déjà ouvert avec **Lancer le replay.cmd**. Après cette transition, tout le texte se dit devant le site. Les touches **1 → 2 → 3 → 4** et les boutons ouvrent les mêmes vues.

### 1. Overview · 0:00–1:25 · Keyne puis Arthur

**Keyne** · Pointer les trois verdicts.

> “We’re replaying predictions computed on recorded CICIoT2023 data. These three cards each show one test record. The model saw SYN floods during training. We kept ICMP floods out of training and only used them in testing.”

**Arthur** · Pointer les deux scores, puis le sommet du triangle ICMP.

> “The forest attack score tells us how strongly the forest leans toward attack. The SL projection is a second score. It adds the belief in attack to half of the uncertainty. The triangle shows belief in attack, belief in benign traffic, and uncertainty.”
>
> “The forest gives SYN and ICMP high attack scores. On this ICMP record, the model finds little support in its training examples, so the support rule withholds the alert.”

### 2. Explore · 1:25–2:20 · Arthur

**Arthur** · Garder **100** au départ, puis sélectionner **All available**. Pointer les deux graphiques.

> “The left chart counts the decisions. The right chart shows how much uncertainty the model assigned. We started with 100 records from each group. Now we’re showing all 1,000 benign records, 961 SYN records and 4,000 ICMP records available for these three groups.”
>
> “Each record is a row of features from the CSV files. The predictions are already computed. Changing the selector changes which rows we count.”

### 3. Mixed test · 2:20–3:35 · Keyne

**Keyne** · Montrer **Balanced** et lire la ligne ICMP, puis le total.

> “Here we put normal traffic, known attacks and held-out attacks in the same batch. Both policies see the same 300 records. The forest alone alerts on all 200 attacks in this sample. With the support rule, 97 SYN alerts remain. It withholds all 100 ICMP alerts, three SYN alerts, and 18 benign verdicts.”

Passer sur **Mostly benign** si vous êtes dans les temps.

> “With more benign traffic, 136 benign records also end up without a verdict. That matters if a person has to review the queue.”

### 4. UDP result · 3:35–4:45 · Arthur puis Keyne

**Arthur** · Montrer les barres et les nombres. Le total **43,999** inclut **42,000 UDP** et **1,999 bénins**.

> “This is a separate, larger test. Here, UDP was the subtype held out from training. The same forest scores the same records for all three policies. On 42,000 UDP attacks, the forest alone raises 41,997 correct alerts. Margin rejection leaves nine. Support rejection leaves thirteen.”

**Keyne** · Pointer les **604** bénins et la colonne **Coverage**.

> “ICMP and UDP tell a similar story here. The forest already detects almost all of these attacks. Our rule holds back most of those correct alerts. Some benign records are withheld too. We can send abstentions for review, but our experiment counts the workload rather than testing how well people review it.”

Passer aux questions vers **4:45**. Avec 30 secondes de retard, sauter **Mostly benign** et lire uniquement les deux nombres principaux du graphique UDP.

### Repères si le prof demande les nombres

- **Overview, Explore et Mixed test** utilisent le même pilote public ICMP, seed 42. **16 CSV**, **16 000 lignes échantillonnées** avant filtrage, **15 649** retenues. Le test ID inclut **1 000 bénins**, **961 SYN** et **932 UDP**. Le test OOD inclut **4 000 ICMP** et reprend les **1 000 bénins** du test ID. Le lot mixte réunit uniquement bénin, SYN et ICMP, avec chaque ligne une seule fois.
- **UDP result** utilise un autre entraînement, avec UDP entièrement réservé. Les **136 000 lignes de 68 CSV** couvrent le run complet avant filtrage. Les **43 999** du tableau correspondent au test OOD, comparé à l’identique pour la forêt seule, le rejet par marge et le rejet par support SL.
- **Coverage** désigne la part des lignes qui reçoivent un verdict bénin ou attaque. À **3,20 %** pour SL sur le test UDP, presque tout reste sans verdict. Une abstention peut être envoyée en revue. Sa valeur dépend de la charge et du nombre d’alertes que la revue récupère.
- **Ce que le modèle sait** · Il prédit en binaire, bénin ou attaque. La règle de support peut retenir son verdict. Le nom des sous-types vient des données et sert à constituer et lire les tests. Un score élevé peut être juste sur un sous-type inédit. Un faible support peut aussi concerner du trafic bénin.

## Questions · 5 min

- **What does uncertainty mean here?** “It increases as a record gets farther from training support. We would need a separate evaluation to interpret it as a probability of error.”
- **Why hold out an attack subtype?** “It tests a harder scenario where the kind of attack is absent from training. The paired test also measures what changes when that kind is represented.”
- **Does a high attack score guarantee an alert?** “A record can receive a high attack score and be withheld by the support rule. The review cost is visible in coverage and abstention counts.”
- **What did the equal-capacity review measure?** “It ranked records the classifier initially called benign. At five percent capacity, support and margin tied in 26 of 30 comparisons. At ten percent, 27 of the 30 queues already contained every eligible record.” [Résultats de revue](https://github.com/keynepekar/u-shield/pull/33)
- **How much data was used?** “The three-seed paired experiment uses a selection of 68 source CSV files. The large UDP slide uses 136,000 sampled rows across the experiment and 43,999 rows in its OOD test.”
- **Can we claim capture independence?** “The train, validation and test files are disjoint. We still need publisher metadata to establish which files come from independent capture sessions.”

## Préparation de la salle

1. Ouvrir **U-SHIELD - Soutenance.pptx** en mode diaporama. Les six premiers écrans suivent le conducteur. Le septième introduit le replay. Vérifier la lecture du GIF du triangle sur le PC de la salle.
2. Ouvrir le replay et le garder dans un onglet séparé. Garder aussi le PNG sur le bureau. Le replay et le PNG n’ont aucune dépendance Python.
3. Faire la répétition orale à deux avec un minuteur **7:00 → 5:00 → 5:00**. Les repères ci-dessus permettent de sauter le détail d’un score si l’on dépasse le temps.
