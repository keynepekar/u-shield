# U-SHIELD · kit de soutenance du 23 novembre

Le [diapo en quatre parties](U-SHIELD%20-%20Soutenance%204%20parties.pptx) propose neuf écrans d’oral et une annexe CPU. Son [conducteur](Conducteur%20-%204%20parties.md) inclut le calcul synthétique en direct, puis le replay public. Le [diapo compact de six écrans](U-SHIELD%20-%20Soutenance.pptx) reste disponible pour l’équipe.

## Problématique

**Quand un détecteur DDoS IoT rencontre un sous-type absent de son entraînement, l’abstention fondée sur le support d’entraînement concentre-t-elle les cas à revoir sans retenir trop d’alertes correctes ?**

On compare les verdicts binaires d’une même forêt à deux politiques d’abstention, marge et support. Les seuils sont réglés sur validation. Le test tient un sous-type entier à l’écart. L’expérience appariée réintroduit le sous-type dans un autre train de même taille et évalue les deux bras sur les mêmes lignes. Les mesures suivent les alertes correctes, les fausses alertes et les abstentions sur chaque classe.

**Réponse actuelle.** Le support indique quels enregistrements ressemblent moins au train. Le réglage exploré retient beaucoup d’alertes correctes sur ces sous-types réservés. Dans le grand test UDP, la forêt signale 41 997 attaques sur 42 000 et la règle SL conserve 13 alertes. Une analyse distincte classe les verdicts bénins émis par le classificateur. À 5 % de capacité, le support place une attaque manquée supplémentaire dans la file dans deux comparaisons sur 30. Un premier [contrôle des files d’abstention](../../docs/ADVISORY_REVIEW.md#premier-contrôle-sur-ciciot2023) couvre deux runs UDP. [Revue à capacité égale](https://github.com/keynepekar/u-shield/pull/33)

## Projeter et répéter

1. Projeter [le PowerPoint de soutenance](U-SHIELD%20-%20Soutenance.pptx). Les six slides suivent le conducteur et le GIF du triangle est embarqué. [Les deux slides de résultats](Resultats%20U-SHIELD.pptx) restent disponibles pour réutilisation.
2. Télécharger ce dossier pour la salle. Sur Windows, ouvrir [Lancer le replay.cmd](Lancer%20le%20replay.cmd) ou [le HTML autonome](Replay%20CICIoT2023.html). Taper `0` pour la vue d’ensemble, `1` pour le bénin, `4` pour projeter SYN et ICMP côte à côte et `5` pour afficher le résultat agrégé UDP. Les touches `2` et `3` isolent SYN et ICMP. Les mêmes vues sont accessibles au clic. Le [PNG de secours](Replay%20CICIoT2023.png) affiche la vue d’ensemble.
3. Suivre [le conducteur 7 + 5 + 5](Conducteur%20soutenance.md). Tester la projection et l’animation du triangle en mode diaporama sur le PC de la salle, puis faire la répétition parlée en binôme.

Le replay affiche trois lignes choisies du pilote public ICMP, 16 CSV, seed 42, 1 000 lignes échantillonnées par fichier avant filtrage. Les trois lignes ont été retrouvées à l’identique dans l’export de test de la forêt. Les résultats des slides viennent d’autres runs.

## Répétition technique exécutée

| Vérification | Résultat |
| --- | --- |
| `python "Présentation/Demo/demo.py" --public --render-only` | HTML généré à partir des prédictions publiques enregistrées. Contrôle HTML sans ressource externe. |
| Edge headless, HTML en `file://`, résolution réseau neutralisée | Capture réussie en 0,87 s sur ce PC. Le temps inclut le démarrage et la capture, à titre indicatif pour ce passage. |
| `python "Présentation/Demo/demo.py" --recalculate --render-only` | Smoke synthétique distinct, 380 prédictions calculées en 2,60 s et HTML généré. |
| `python -m unittest discover -s tests -v` | 88 tests réussis sur Python 3.12.10, 19,27 s. |
| Présentation PowerPoint | Deux slides ouvertes et rendues avec PowerPoint 16.0 sur ce PC. Rendu inspecté, structure et réimportation validées. Les chiffres de la première slide ont été recoupés avec les métriques de son run. |

Les chronos concernent la répétition PC du replay initial. Dans Chromium hors ligne, les touches `0` à `5` et le clic ont été vérifiés. Le comparatif tient côte à côte en 1 024 pixels. Les trois cartes restent visibles si JavaScript est désactivé. [Empreintes du kit](Repetition-verification.json)

Pour régénérer le replay HTML depuis la racine du dépôt, exécuter `python "Présentation/Demo/demo.py" --public --render-only`. Le script affiche le chemin du fichier à copier dans ce dossier.

## Reprise par un autre agent

- [Comparatif CPU sur UDP réservé](../../docs/experiments/cpu-support-68/CPU_SUPPORT_68.md). Reproduire avec le ZIP local et les commandes répertoriées. `cdist` est la voie rapide équivalente sur ce split. Les prototypes changent fortement la charge d’abstention bénigne. Les réplications sur ICMP et SYN restent ouvertes.
- [Provenance des 68 CSV](../../docs/experiments/capture-provenance/PROVENANCE.md). La prochaine preuve utile est un registre des sessions du distributeur. Les correspondances candidates ne renseignent aucun groupe de capture.
- [Expérience d’exposition appariée](https://github.com/keynepekar/u-shield/pull/32) et [revue à charge fixée](https://github.com/keynepekar/u-shield/pull/33). L’abstention envoie les cas en revue. Elle ne constitue pas une alerte. À budget de revue égal, compter les vraies alertes récupérées, les faux signalements et les cas sans verdict. Garder les tests réservés hors de toute sélection de paramètres.
