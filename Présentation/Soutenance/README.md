# U-SHIELD · kit de soutenance du 23 novembre

## Problématique

**Quand un détecteur DDoS IoT rencontre un sous-type absent de son entraînement, l’abstention fondée sur le support d’entraînement concentre-t-elle les cas à revoir sans retenir trop d’alertes correctes ?**

On compare les verdicts binaires d’une même forêt à deux politiques d’abstention, marge et support. Les seuils sont réglés sur validation. Le test tient un sous-type entier à l’écart. L’expérience appariée réintroduit le sous-type dans un autre train de même taille et évalue les deux bras sur les mêmes lignes. Les mesures suivent les alertes correctes, les fausses alertes et les abstentions sur chaque classe.

**Réponse actuelle.** Le support indique quels enregistrements ressemblent moins au train. Le réglage exploré retient beaucoup d’alertes correctes sur ces sous-types réservés. Dans le grand test UDP, la forêt signale 41 997 attaques sur 42 000 et la règle SL conserve 13 alertes. Une analyse distincte classe les verdicts bénins émis par le classificateur. À 5 % de capacité, le support place une attaque manquée supplémentaire dans la file dans deux comparaisons sur 30. Un premier [contrôle des files d’abstention](../../docs/ADVISORY_REVIEW.md#premier-contrôle-sur-ciciot2023) couvre deux runs UDP. [Revue à capacité égale](https://github.com/keynepekar/u-shield/pull/33)

## Projeter et répéter

1. Projeter [le PowerPoint de soutenance](U-SHIELD%20-%20Soutenance.pptx). Les six premières slides suivent le conducteur. Le GIF du triangle est embarqué. La septième introduit la démo. Ensuite, Keyne et Arthur parlent directement sur le site. [Les deux slides de résultats](Resultats%20U-SHIELD.pptx) restent disponibles pour réutilisation.
2. Télécharger ce dossier pour la salle. Sur Windows, ouvrir [Lancer le replay.cmd](Lancer%20le%20replay.cmd) ou [le HTML autonome](Replay%20CICIoT2023.html). Taper **1 → 2 → 3 → 4** pour suivre le conducteur. Les quatre vues sont aussi accessibles au clic. Le [PNG de secours](Replay%20CICIoT2023.png) affiche la vue d’ensemble.
3. Suivre [le conducteur 7 + 5 + 5](Conducteur%20soutenance.md). Tester la projection et l’animation du triangle en mode diaporama sur le PC de la salle, puis faire la répétition parlée en binôme.

| Vue | Ce qu’elle affiche |
| --- | --- |
| **1. Overview** | Trois cas choisis du pilote public ICMP, un par carte. |
| **2. Explore** | Les verdicts et la distribution de u par groupe, de 25 lignes par groupe à l’ensemble des 5 961 lignes pour bénin, SYN et ICMP. |
| **3. Mixed test** | Les décisions de la forêt seule et de la même forêt avec rejet par support sur un lot équilibré, un lot majoritairement bénin ou les 5 961 lignes. Chaque ligne est comptée une fois. |
| **4. UDP result** | Un autre run, avec UDP réservé. Les barres donnent la part des 42 000 UDP signalés parmi les 43 999 lignes du test OOD. |

Les vues ICMP utilisent les prédictions enregistrées de la forêt du pilote 16 CSV, seed 42, avec 16 000 lignes échantillonnées avant filtrage. Le replay affiche des lignes de caractéristiques et des agrégats, sans ordre temporel. Le navigateur sélectionne des agrégats mesurés, sans recalculer les prédictions. [Provenance et régénération](../Demo/README.md#option-données-réelles--ciciot2023)

## Vérifications du kit

[Empreintes et contrôles exécutés](Repetition-verification.json)

Pour régénérer le replay HTML depuis la racine du dépôt, exécuter `python "Présentation/Demo/demo.py" --public --render-only`. Le script affiche le chemin du fichier à copier dans ce dossier.

## Reprise par un autre agent

- [Comparatif CPU sur UDP réservé](../../docs/experiments/cpu-support-68/CPU_SUPPORT_68.md). Reproduire avec le ZIP local et les commandes répertoriées. `cdist` est la voie rapide équivalente sur ce split. Les prototypes changent fortement la charge d’abstention bénigne. Les réplications sur ICMP et SYN restent ouvertes.
- [Provenance des 68 CSV](../../docs/experiments/capture-provenance/PROVENANCE.md). La prochaine preuve utile est un registre des sessions du distributeur. Les correspondances candidates ne renseignent aucun groupe de capture.
- [Expérience d’exposition appariée](https://github.com/keynepekar/u-shield/pull/32) et [revue à charge fixée](https://github.com/keynepekar/u-shield/pull/33). L’abstention envoie les cas en revue. Elle ne constitue pas une alerte. À budget de revue égal, compter les vraies alertes récupérées, les faux signalements et les cas sans verdict. Garder les tests réservés hors de toute sélection de paramètres.
