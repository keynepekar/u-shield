# U-SHIELD · kit de soutenance du 23 novembre

## Problématique

**Quand un détecteur DDoS IoT rencontre un sous-type absent de son entraînement, l’abstention fondée sur le support d’entraînement concentre-t-elle les cas à revoir sans retenir trop d’alertes correctes ?**

On compare les verdicts binaires d’une même forêt à deux politiques d’abstention, marge et support. Les seuils sont réglés sur validation. Le test tient un sous-type entier à l’écart. L’expérience appariée réintroduit le sous-type dans un autre train de même taille et évalue les deux bras sur les mêmes lignes. Les mesures suivent les alertes correctes, les fausses alertes et les abstentions sur chaque classe.

**Réponse actuelle.** Le support sépare les cas familiers de ceux qui ressemblent moins au train. Le réglage exploré est trop conservateur sur ces sous-types réservés. Dans le grand test UDP, la forêt signale 41 997 attaques sur 42 000 et la règle SL conserve 13 alertes. L’intérêt opérationnel dépend de ce qu’une revue à capacité fixe récupère parmi les verdicts retenus. Ce bénéfice reste à mesurer.

## Projeter et répéter

1. Insérer [les deux diapositives de résultats](Resultats%20U-SHIELD.pptx) après la méthode et le split. La seconde slide affiche [la figure appariée](Resultats%20apparies.png).
2. Télécharger ce dossier pour la salle. Sur Windows, ouvrir [Lancer le replay.cmd](Lancer%20le%20replay.cmd). On peut aussi ouvrir directement [le HTML autonome](Replay%20CICIoT2023.html). Le [PNG de secours](Replay%20CICIoT2023.png) affiche les trois mêmes cartes.
3. Suivre [le conducteur 7 + 5 + 5](Conducteur%20soutenance.md). Il reste à faire la répétition parlée en binôme et à vérifier le GIF dans le deck principal.

Le replay affiche trois lignes choisies du pilote public ICMP, 16 CSV, seed 42, 1 000 lignes échantillonnées par fichier avant filtrage. Les trois lignes ont été retrouvées à l’identique dans l’export de test de la forêt. Les résultats des slides viennent d’autres runs.

## Répétition technique exécutée

| Vérification | Résultat |
| --- | --- |
| `python "Présentation/Demo/demo.py" --public --render-only` | HTML généré à partir des prédictions publiques enregistrées. Contrôle HTML sans ressource externe. |
| Edge headless, HTML en `file://`, résolution réseau neutralisée | Capture réussie en 0,87 s sur ce PC. Le temps inclut le démarrage et la capture, à titre indicatif pour ce passage. |
| `python "Présentation/Demo/demo.py" --recalculate --render-only` | Smoke synthétique distinct, 380 prédictions calculées en 2,60 s et HTML généré. |
| `python -m unittest discover -s tests -v` | 88 tests réussis sur Python 3.12.10, 19,27 s. |
| Présentation PowerPoint | Deux slides ouvertes et rendues avec PowerPoint 16.0 sur ce PC. Rendu inspecté, structure et réimportation validées. Les chiffres de la première slide ont été recoupés avec les métriques de son run. |

Les empreintes correspondantes sont dans [Repetition-verification.json](Repetition-verification.json). Les chronos concernent les contrôles techniques.

## Reprise par un autre agent

- [Comparatif CPU sur UDP réservé](../../docs/experiments/cpu-support-68/CPU_SUPPORT_68.md). Reproduire avec le ZIP local et les commandes répertoriées. `cdist` est la voie rapide équivalente sur ce split. Les prototypes changent fortement la charge d’abstention bénigne. Les réplications sur ICMP et SYN restent ouvertes.
- [Provenance des 68 CSV](../../docs/experiments/capture-provenance/PROVENANCE.md). La prochaine preuve utile est un registre des sessions du distributeur. Les correspondances candidates ne renseignent aucun groupe de capture.
- [Expérience d’exposition appariée](https://github.com/keynepekar/u-shield/pull/32) et [revue à charge fixée](https://github.com/keynepekar/u-shield/pull/33). L’abstention envoie les cas en revue. Elle ne constitue pas une alerte. À budget de revue égal, compter les vraies alertes récupérées, les faux signalements et les cas sans verdict. Garder les tests réservés hors de toute sélection de paramètres.
