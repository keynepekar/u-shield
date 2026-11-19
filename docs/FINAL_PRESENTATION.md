# U-SHIELD — soutenance du lundi 23 novembre

Les consignes du cours prévoient **7 minutes de présentation, 5 minutes de démo et 5 minutes de questions**. Reprendre le design du checkpoint et condenser le rappel de Subjective Logic.

> “When the detector sees a type of traffic it has never trained on, can it tell us when its verdict needs a second look?”

## Présentation · 7 minutes

| Temps | Diapo | Contenu à projeter |
| --- | --- | --- |
| 0:00–0:45 | Can the detector tell when to abstain? | Un détecteur binaire qui signale une attaque DDoS, rend un verdict bénin ou s’abstient. Une observation distante du train peut recevoir un score élevé de la forêt. |
| 0:45–2:00 | From a score to an opinion | GIF du triangle puis un schéma. Forêt calibrée → score. Voisins du train → support → incertitude. La règle de rejet retient le verdict si le support est trop faible. |
| 2:00–3:10 | Test on an unseen attack subtype | Un schéma train, calibration, validation → test par fichiers. Montrer les trois rotations ICMP, SYN et UDP, 68 CSV et trois seeds. Les labels proviennent des dossiers et l’indépendance des captures reste à établir. |
| 3:10–4:40 | Abstention can withhold correct alerts | Tableau UDP à 136 000 lignes. Forêt seule 41 997 alertes justes, marge 9, support SL 13, sur les mêmes 42 000 attaques. Afficher aussi le nombre de bénins en abstention et la couverture. |
| 4:40–6:10 | What changes when training sees the subtype? | Comparaison appariée à lire avec le tableau ci-dessous. Deux trains à budget égal, mêmes fichiers de test, calibration et validation communes. |
| 6:10–7:00 | What the experiment tells us | La règle actuelle détecte un manque de support et retient des verdicts, y compris des alertes correctes. Évaluer la revue assistée à charge comparable. Vérifier les groupes de capture avant de généraliser. |

## Démo · 5 minutes

1. **0:00–0:40** — ouvrir le replay CICIoT2023 déjà calculé. Situer les trois exemples, bénin et SYN de fichiers ID, ICMP tenu à l’écart du train. Indiquer que les cas ont été choisis pour illustrer les trois verdicts.
2. **0:40–2:20** — comparer SYN et ICMP à l’écran. Tous deux obtiennent un score d’attaque supérieur à 99 %. Montrer les jauges b, d et u. Dire “The forest score tells us how strongly the model leans toward attack. The SL projection summarizes the opinion. The support rule decides whether to withhold the verdict.”
3. **2:20–3:30** — retourner au tableau UDP. Expliquer la différence entre une abstention et une alerte. Rapporter les comptes sur toutes les attaques et tous les bénins.
4. **3:30–4:30** — afficher une sortie locale qui indique la provenance, le split et une prédiction vérifiée. Le replay et ses contrôles illustrent le parcours du prototype. Si le format impose un calcul en direct, lancer en plus le smoke synthétique sur le PC répété.
5. **4:30–5:00** — laisser le visuel affiché et faire la transition vers les questions.

Test de secours en amont. Lancer le replay hors connexion sur le PC de la salle et garder les mêmes captures d’écran ou la page HTML déjà générée.

## Questions · 5 minutes

- **“Why not rely on accuracy?”** Un rejet change la population couverte. Donner le rappel sur toutes les attaques, le taux de fausses alertes sur tous les bénins, la couverture et les abstentions par classe.
- **“What does the GPU do?”** Il a recalculé le support sur 29 197 lignes de test du pilote UDP, avec zéro décision d’abstention différente de la référence CPU. Le modèle et les seuils sont appris sur CPU.
- **“Do you have ground truth?”** CICIoT2023 est un jeu public de laboratoire. Pour cette sélection, les labels dérivent des dossiers et passent un contrôle de cohérence. La séparation suit les fichiers et la provenance des captures reste à établir.
- **“What did you use e-means for?”** Il apprend des prototypes comme référence de support. L’essai ICMP local valide l’exécution, avec 33 décisions OOD différentes du voisinage exact par modèle. Le placer en annexe si la discussion porte sur le coût du voisinage.
- **“Why hold out a subtype?”** Pour mesurer la généralisation hors entraînement. Le split apparié compare la même population de test quand la cible est présente ou absente du train.

## Derniers lots avant lundi

| Lot | Livrable |
| --- | --- |
| Vérification scientifique | Reprendre les tableaux depuis les JSON vérifiés. Relire les dénominateurs, les seeds et la distinction entre seuil validé et courbe descriptive. |
| Diapos | Réutiliser le GIF, le schéma de split, le tableau UDP et la figure appariée. Conserver les références et toutes les limites sur une diapo annexe. |
| Démo | Répéter le replay et le smoke sur le PC de présentation. Placer le lanceur, la version HTML et les chiffres du run dans le même dossier accessible hors connexion. |
| Questions | Préparer une réponse d’une phrase sur le support, l’abstention, le split par fichier et les résultats CPU/GPU. |

## Chiffres à copier sur les deux diapositives de résultats

**UDP réservé, échantillon de 136 000 lignes, seed 42.** Les trois politiques partagent la même forêt et les mêmes lignes de test. Les couvertures sont calculées sur 43 999 lignes de test.

| Politique | UDP signalés sur 42 000 | Bénins sans verdict sur 1 999 | Couverture du test |
| --- | ---: | ---: | ---: |
| Forêt seule | 41 997 | 0 | 100,00 % |
| Rejet par marge | 9 | 0 | 4,57 % |
| Rejet par support SL | 13 | 604 | 3,20 % |

**Comparaison appariée, 68 CSV, seed 42.** Les effectifs de test ci-dessous diffèrent de ceux du tableau UDP précédent. Les deux bras de chaque paire sont comparés sur les mêmes lignes.

| Sous-type | Forêt seule avec cible absente → représentée | Forêt + rejet SL avec cible absente → représentée |
| --- | ---: | ---: |
| ICMP, 14 000 attaques | 14 000 → 14 000 | 0 → 13 908 |
| SYN, 8 000 attaques | 7 998 → 7 999 | 0 → 7 011 |
| UDP, 11 000 attaques | 11 000 → 11 000 | 0 → 10 953 |

> “The forest already flags almost every target attack in both conditions. Seeing examples of the target subtype in training mostly changes which alerts survive the support-based rejection rule.”

Présenter ce tableau comme le détail du seed 42. Pour la diapo, utiliser la figure sur les trois seeds. Avec le rejet SL, le rappel passe de 0 % à une moyenne de 99,4 % pour ICMP, 85,0 % pour SYN et 99,1 % pour UDP quand le train contient la cible. Le coût reste visible sur les bénins, avec 87,8 % d’abstention en moyenne pour le scénario SYN exposé. Dans le bras exposé, le sous-type est connu pendant l’entraînement. Les fichiers et lignes de test restent réservés.

[Figure en anglais](figures/paired-subtype-exposure.png) · [Rapport de l’essai](PAIRED_SUBTYPE_RESULTS.md)

