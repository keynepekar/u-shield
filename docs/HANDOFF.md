# Reprendre U-SHIELD

## Soutenance du 23 novembre 2026

Télécharger le [PowerPoint de soutenance](../Pr%C3%A9sentation/Soutenance/U-SHIELD%20-%20Soutenance.pptx), le [conducteur](../Pr%C3%A9sentation/Soutenance/Conducteur%20soutenance.md) et le [kit hors ligne](../Pr%C3%A9sentation/Soutenance/README.md). Les six slides ont des notes orales. Garder **7 min de présentation, 5 min de démo et 5 min de questions**. Ouvrir le replay autonome et répéter **0 → 1 → 4 → 5**. Garder le PNG comme secours et tester le triangle animé en mode diaporama sur le PC de la salle.

Le replay montre trois prédictions choisies et calculées à l’avance sur CICIoT2023. La vue UDP rapporte un autre essai et ses propres dénominateurs.

Le [diapo détaillé](../Pr%C3%A9sentation/Soutenance/U-SHIELD%20-%20Soutenance%204%20parties.pptx) reprend les quatre parties du checkpoint en neuf écrans d’oral et une annexe. Le [conducteur détaillé](../Pr%C3%A9sentation/Soutenance/Conducteur%20-%204%20parties.md) commence la démo par un recalcul synthétique en direct. Les consignes écrites du cours demandent 7 + 5 + 5 minutes, un prototype exécutable et un dépôt source. Elles précisent la forme de la proposition d’octobre. Le [papier](PAPER_DRAFT.md) est un brouillon de rapport final dont le format de remise reste à confirmer. [Consignes du cours](https://drive.google.com/file/d/1zeLKxPgIys3OlJ0UIJ0TpEYZE25CPAtQ/view)

## Comprendre les chiffres

Le projet mesure le coût de l’abstention lorsqu’un sous-type d’attaque est absent du train. Dans le grand test UDP, la forêt seule émet **41 997 alertes correctes sur 42 000**. Le rejet par support en conserve **13**, s’abstient sur **604 bénins sur 1 999** et donne un verdict à **3,20 %** des lignes. L’étude appariée compare deux trains de même taille sur les mêmes lignes de test, avec le sous-type absent ou représenté. Les fichiers sont disjoints. L’indépendance des captures reste à établir. [Résultats appariés](PAIRED_SUBTYPE_RESULTS.md) · [Provenance](experiments/capture-provenance/PROVENANCE.md)

Le nouveau comparateur a passé un premier contrôle sur deux exports UDP publics. Dans le grand test, chaque file contient une alerte correcte retenue par place aux trois capacités mesurées. Ce sont des comptes rétrospectifs. L’efficacité d’un réviseur et l’effet propre de la projection SL restent à mesurer. [Protocole et résultats](ADVISORY_REVIEW.md#premier-contrôle-sur-ciciot2023)

## Reproduire et contribuer

1. Cloner `main` et lire [AGENTS.md](../AGENTS.md). Suivre le [démarrage rapide](../README.md#quick-start), notamment le smoke synthétique, l’évaluateur et les tests. Le smoke et le replay HTML fonctionnent sans le grand ZIP.
2. Pour les runs publics, préparer le `CSV.zip` CICIoT2023 autorisé selon [l’acquisition](../data/README.md) et [la préparation des 68 fichiers](EXPANDED_PILOT.md#reproduce-locally). Le ZIP de référence a le SHA-256 `e211e878d2f39226ea3a854683f91ae6175b628807ee96eeecb7a04a36a28dbd`. Garder le ZIP, les données brutes, les prédictions, les manifests par ligne et les références privées en local.
3. Garder le sous-type réservé hors du train, de la calibration, de la validation et de tout choix de configuration. Faire les essais hors ligne, sur données publiques ou fixtures synthétiques explicitement identifiées. Reporter le SHA du code, les empreintes des sources et du split, les commandes exécutées, les dénominateurs et les limites.
4. Consulter [l’état vérifié](STATUS.md) et [la feuille de route](ROADMAP.md). Prendre un lot sur une branche courte et vérifier le diff avant la PR.

## Derniers lots

Le [plan de batches PC](PC_BATCHES.md) donne la sélection des exports ICMP/SYN, les commandes et les critères de vérification. Le [brouillon du papier](PAPER_DRAFT.md) reprend les mesures publiées et les limites.

| Lot | Contrôle attendu |
| --- | --- |
| Reproduction indépendante | Refaire le pilote ICMP sur 16 CSV puis rapprocher les agrégats des runs de 68 CSV et leurs dénominateurs. [Issue #18](https://github.com/keynepekar/u-shield/issues/18) |
| Parité et coût CPU | Comparer `cdist` et le voisinage exact sur les mêmes splits ICMP et SYN. Relever verdicts, temps et pic RAM. [Issue #23](https://github.com/keynepekar/u-shield/issues/23) |
| Revue et généralisation | Étendre la revue à capacité égale à ICMP et SYN. Chercher le registre des sessions et répéter le split par session si la provenance le permet. [Revue](ADVISORY_REVIEW.md) · [Provenance](experiments/capture-provenance/PROVENANCE.md) |
