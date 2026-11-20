---
title: "U-SHIELD: The Cost of Support-Based Abstention on Held-Out IoT DDoS Subtypes"
subtitle: "Course paper draft · Introduction to Cybersecurity"
author: "Robin Benoist, Arthur Bonnefont, Vignesh Mourouganandame, Keyne Pekar and Maéva Kouomo"
date: "November 2026"
geometry: margin=0.85in
fontsize: 11pt
---

## Abstract

A detector may issue a confident attack score on traffic with little support in its training data. We built U-SHIELD to examine what happens when a calibrated IoT DDoS detector withholds verdicts on such records. The prototype compares a random forest with no rejection, margin rejection and rejection using a support-based Subjective Logic opinion. We evaluated the policies offline on file-disjoint splits of CICIoT2023 with ICMP, SYN or UDP reserved in separate experiments. On a held-out UDP test with 42,000 attack records, the forest issued 41,997 correct alerts. Margin and support rejection yielded 9 and 13 alerts respectively. In nine paired experiments, changing whether the target subtype was represented in training substantially increased recall under support rejection, while benign abstention remained high. At 1,000 review slots in the large UDP cohort, even recovering all correct alerts in the support queue would raise the total to 1,013. These results show why an abstention policy should be evaluated with the correct alerts it withholds and the workload needed to review them.

## 1. Introduction

Binary intrusion detectors can issue an alert or accept a record as benign. A third outcome, abstention, allows the system to withhold its decision and route the record to review. That action has two consequences. It can prevent some incorrect decisions from being issued, and it can delay or suppress correct alerts. Coverage and error among issued verdicts describe only part of this trade-off, especially when a reserved attack subtype accounts for most test records.

We ask how much support-based rejection changes alerting when the attack subtype is absent from training. We also ask how this effect changes when a fixed training budget includes some records from the target subtype, and how many withheld alerts would enter review under a fixed capacity. We study distribution shift through reserved subtypes of recorded laboratory traffic. The experiment concerns offline decisions over tabular features. A live adversary, a deployed network and a human reviewer are outside its measured scope.

## 2. Related work

Selective classification describes the trade-off between coverage and prediction errors among accepted examples [1]. Generalized risk extends the reporting perspective by counting errors on accepted examples over the full population [2]. In this study, end-to-end attack recall and withheld correct alerts make the cost of rejection explicit. A detector that answers only on familiar benign records can attain low accepted risk while failing to issue attack alerts.

Nearest-neighbour distance has been used to detect out-of-distribution inputs in learned image representations [3]. We use neighbour distance as a support signal on tabular network features and evaluate the corresponding abstention policy. Subjective Logic represents belief, disbelief and uncommitted uncertainty in an opinion [4]. Its uncertainty mass provides an interpretable display of the evidence mapping. The rejection experiment compares a distance-monotone rule, so its results apply to the support rule and its operating point. Testing the independent effect of the SL projection on binary decisions would require a separate ablation.

## 3. Method

### 3.1. Detection, support and rejection

The principal classifier is a 50-tree random forest. It fits on the training partition and uses sigmoid calibration on disjoint calibration rows. The binary operating threshold is selected on known validation data by balanced accuracy. A separate support estimator uses the distance to the fifth nearest training neighbour in a scaled feature space. It fixes the distance scale from the known validation distances.

Let $p$ be the calibrated attack score, $d$ the neighbour distance and $s$ the validation distance scale. The support-dependent evidence is $N=10\exp(-d/s)$. With prior weight $W=2$, the opinion is $b=Np/(N+W)$, $d_b=N(1-p)/(N+W)$ and $u=W/(N+W)$, with neutral base rate $a=0.5$. The display also reports the projected probability $b+au$. The binary decision in these experiments uses the calibrated score. Support rejection ranks by $\log(W)-\log(N)$, which preserves the ordering of $u$ without collapsing extremely low evidence into floating-point ties.

Both margin and support rejection freeze their cutoffs on known validation data at a target coverage of 90%. The whole boundary tie is accepted. Margin rejection ranks by proximity to the binary attack threshold. Support rejection ranks by neighbour distance through the evidence mapping. The policies share the same binary predictions in each comparison. They differ in the records they withhold.

### 3.2. Data and partitions

CICIoT2023 provides recorded traffic and derived features [5]. The expanded selection contains 68 CSV files spanning benign traffic and three DDoS subtypes. The experiment derives labels from the distribution's folders and checks their protocol indicators. A split keeps each CSV file on one side of a partition boundary. It excludes invalid rows and exact feature-vector collisions where required by the split procedure. In the held-out condition, the target subtype enters neither training, calibration nor validation. An ID test uses known traffic, while the target test combines the reserved attacks with the benign ID test rows. The file checks verify split boundaries at the file level. Capture-session identities remain unverified.

The large UDP result uses 136,000 sampled rows before filtering and an OOD cohort of 43,999 rows, including 42,000 UDP attack records and 1,999 benign records. The paired study uses a separate selection of 1,000 sampled rows per file and three seeds. Each target has two training arms with the same class counts, calibration, validation and test rows. The exposed arm replaces some known attack training records with target records from files outside the common target test. Fit and calibration are repeated within each arm. Thresholds remain based on the common known validation rows.

### 3.3. Metrics and retrospective review

We report end-to-end recall over all attack records, coverage over all records and benign abstention over all benign records. A correct alert is a record with attack truth and an issued `ATTACK` verdict. A withheld correct alert is an attack that the binary classifier would have flagged and that the rejection policy withheld.

The review calculation ranks abstentions by descending calibrated attack score. A stable hash of the record identifier breaks ties. At a specified capacity, it counts withheld correct alerts and benign records among the selected rows. We report the candidate group size, used slots and sensitivity to ties. Adding selected true alerts to those already issued gives an upper bound for perfect recovery within the selected queue. This calculation does not estimate how an actual reviewer would resolve the cases.

## 4. Results

### 4.1. Held-out UDP at the frozen operating point

| Policy | Correct UDP alerts / 42,000 | Benign abstentions / 1,999 | Coverage / 43,999 |
|---|---:|---:|---:|
| Forest alone | 41,997 | 0 | 100.00% |
| Margin rejection | 9 | 0 | 4.57% |
| SL support rejection | 13 | 604 | 3.20% |

Table 1 uses the same random forest and test rows across policies. Support rejection withheld 41,984 of the forest's 41,997 correct alerts. The 3.20% coverage includes issued benign verdicts and therefore differs from attack recall. Both rejection rules were frozen on known validation data. The operating points show how sharply the validation coverage target can diverge from coverage on a reserved subtype.

### 4.2. Paired training exposure

![Random-forest results over seeds 42–44. Bars are means and whiskers are the observed min–max range across seeds.](figures/paired-subtype-exposure.png){ width=95% }

With support rejection, the held-out arm yielded zero recall for each of the three target subtypes across the reported seeds. With target examples in training, mean recall was 99.4% for ICMP, 85.0% for SYN and 99.1% for UDP. For exposed SYN, mean benign abstention was still 87.8%. The comparison keeps the test rows fixed, so the improvement in alerts under rejection occurs on the same evaluation populations. Changes to the training composition also change the fitted classifier and support reference. The paired design measures their combined effect.

### 4.3. Review at fixed capacity

| Policy in the large UDP test | Correct alerts issued | Correct alerts in 1,000 slots | Upper bound after review |
|---|---:|---:|---:|
| Margin rejection | 9 | 1,000 | 1,009 |
| SL support rejection | 13 | 1,000 | 1,013 |

In the 43,999-row cohort, both queues contained one withheld correct alert per used slot at capacities of 100, 500 and 1,000. Support's upper bound at 1,000 slots is still only 2.4% of the 42,000 attacks. The smaller UDP cohort illustrates another effect: its margin queue exhausts at 110 eligible records, while its support queue keeps filling the larger requested budgets. A queue's yield and the share of all attack alerts that can be issued answer different operational questions.

### 4.4. CPU implementation

On the separate verified 68-file UDP benchmark split, the compiled exhaustive Euclidean backend reproduced the reference verdicts and reduced median test support scoring time by 9.55×. The timing uses three repetitions and refers to the scoring phase. The two prototype methods scored faster in that benchmark while exceeding the exploratory tolerance for additional benign abstentions on the ID test. This motivates checking compiled/reference parity for other subtypes before broadening the performance claim.

## 5. Discussion and conclusion

The central result is that a rule intended to withhold uncertain decisions can withhold most of the correct alerts in a high-shift cohort. Exposing the detector and support reference to some target records changed that outcome, even with a fixed training-size budget. High benign abstention for SYN shows why recall alone is insufficient. A useful evaluation of a rejection policy should report issued alerts, withheld correct alerts, coverage and the review workload together.

The data come from one laboratory corpus and the labels follow archive folders. The runs separate CSV files and verify split membership. A split by independent capture session would require additional provenance. The paired seeds reuse the same file collection. Their ranges are descriptive rather than confidence intervals. The review result is a retrospective ceiling and concerns a restricted set of eligible records. Further experiments could predeclare limits on withheld correct alerts and benign abstentions on validation, freeze the resulting cutoff, and retest on reserved subtypes. Whether those budgets hold after a subtype shift is an empirical question.

## Reproducibility

The [project revision containing the integrated results](https://github.com/keynepekar/u-shield/tree/87b1bea5809554c9a7cc74bc894cc7daf2cb6b2d) includes the CPU environment, linked run format, study protocol, plots and aggregate results. See the [paired study](https://github.com/keynepekar/u-shield/blob/87b1bea5809554c9a7cc74bc894cc7daf2cb6b2d/docs/PAIRED_SUBTYPE_RESULTS.md), the [review aggregate](https://github.com/keynepekar/u-shield/blob/87b1bea5809554c9a7cc74bc894cc7daf2cb6b2d/docs/experiments/udp-abstention-review.json), the [CPU benchmark](https://github.com/keynepekar/u-shield/blob/87b1bea5809554c9a7cc74bc894cc7daf2cb6b2d/docs/experiments/cpu-support-68/CPU_SUPPORT_68.md) and the [provenance audit](https://github.com/keynepekar/u-shield/blob/87b1bea5809554c9a7cc74bc894cc7daf2cb6b2d/docs/experiments/capture-provenance/PROVENANCE.md). Synthetic smoke tests exercise the end-to-end implementation without the raw archive. Public evaluation uses recorded data offline.

## References

1. Y. Geifman and R. El-Yaniv. [Selective Classification for Deep Neural Networks](https://arxiv.org/abs/1705.08500). NeurIPS, 2017.
2. J. Traub et al. [Overcoming Common Flaws in the Evaluation of Selective Classification Systems](https://proceedings.neurips.cc/paper_files/paper/2024/hash/047c84ec50bd8ea29349b996fc64af4b-Abstract-Conference.html). NeurIPS, 2024.
3. Y. Sun et al. [Out-of-Distribution Detection with Deep Nearest Neighbors](https://proceedings.mlr.press/v162/sun22d.html). ICML, 2022.
4. A. Jøsang. [Subjective Logic: A Formalism for Reasoning Under Uncertainty](https://doi.org/10.1007/978-3-319-42337-1). Springer, 2016.
5. E. C. P. Neto et al. [CICIoT2023: A Real-Time Dataset and Benchmark for Large-Scale Attacks in IoT Environment](https://doi.org/10.3390/s23135941). Sensors 23(13), 5941, 2023.
