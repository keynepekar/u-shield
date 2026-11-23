# U-SHIELD · démo et supports de répétition

## Ouvrir la démo

Télécharger [Replay CICIoT2023.html](Replay%20CICIoT2023.html) via le bouton de téléchargement du fichier GitHub, puis l’ouvrir dans un navigateur. Dans un clone Windows, le double-clic sur [Lancer le replay.cmd](Lancer%20le%20replay.cmd) ouvre le HTML.

Les présentations utilisées le jour J sont dans le [dossier Drive de l’équipe](https://drive.google.com/drive/u/0/folders/1OZ9oGsWQtUp2jaFryYg5NtnmwLh2dfvW). [Soutenance finale](https://docs.google.com/presentation/d/13khR_CzY5lfQVxydr4NDbZlG1XbNPJON/edit) · [Présentation intermédiaire](https://docs.google.com/presentation/d/1qRuzmQ98do-tCsLgJUor8naLjfNnBROH/edit)

## Problématique

**Quand un détecteur DDoS IoT rencontre un sous-type absent de son entraînement, l’abstention fondée sur le support d’entraînement concentre-t-elle les cas à revoir sans retenir trop d’alertes correctes ?**

On compare les verdicts binaires d’une même forêt à deux politiques d’abstention, marge et support. Les seuils sont réglés sur validation. Le test tient un sous-type entier à l’écart. L’expérience appariée réintroduit le sous-type dans un autre train de même taille et évalue les deux bras sur les mêmes lignes. Les mesures suivent les alertes correctes, les fausses alertes et les abstentions sur chaque classe.

**Réponse actuelle.** Le support indique quels enregistrements ressemblent moins au train. Le réglage exploré retient beaucoup d’alertes correctes sur ces sous-types réservés. Dans le grand test UDP, la forêt signale 41 997 attaques sur 42 000 et la règle SL conserve 13 alertes. Une analyse distincte classe les verdicts bénins émis par le classificateur. À 5 % de capacité, le support place une attaque manquée supplémentaire dans la file dans deux comparaisons sur 30. Un premier [contrôle des files d’abstention](../../docs/ADVISORY_REVIEW.md#premier-contrôle-sur-ciciot2023) couvre deux runs UDP. [Revue à capacité égale](https://github.com/keynepekar/u-shield/pull/33)

## Parcours de la démo

Taper **1 → 2 → 3 → 4** pour suivre le [conducteur à deux voix](Conducteur%20soutenance.md). Les quatre vues sont aussi accessibles au clic. Le [PNG de secours](Replay%20CICIoT2023.png) affiche la vue d’ensemble.

| Vue | Ce qu’elle affiche |
| --- | --- |
| **1. Overview** | Trois cas choisis du pilote public ICMP, un par carte. |
| **2. Explore** | Les verdicts et la distribution de u par groupe, de 25 lignes par groupe à l’ensemble des 5 961 lignes pour bénin, SYN et ICMP. |
| **3. Mixed test** | Les décisions de la forêt seule et de la même forêt avec rejet par support sur un lot équilibré, un lot majoritairement bénin ou les 5 961 lignes. Chaque ligne est comptée une fois. |
| **4. UDP result** | Un autre run, avec UDP réservé. Le tableau compare les alertes sur les 42 000 UDP du test OOD. Le triangle montre l’opinion de la forêt avec rejet par support pour une seule ligne UDP de ce test. |

Les vues ICMP utilisent les prédictions enregistrées de la forêt du pilote 16 CSV, seed 42, avec 16 000 lignes échantillonnées avant filtrage. Le replay affiche des lignes de caractéristiques et des agrégats, sans ordre temporel. Le navigateur sélectionne des agrégats mesurés, sans recalculer les prédictions. [Provenance et régénération](../Demo/README.md#option-données-réelles--ciciot2023)

## Vérifications du kit

[Empreintes et contrôles exécutés](Repetition-verification.json)

Pour régénérer le replay HTML depuis la racine du dépôt, exécuter `python "Présentation/Demo/demo.py" --public --render-only`. Le script affiche le chemin du fichier à copier dans ce dossier.

## Supports de répétition archivés

[PowerPoint de répétition en sept diapos](U-SHIELD%20-%20Soutenance.pptx) · [Deux diapos de résultats réutilisables](Resultats%20U-SHIELD.pptx). Le premier document conserve le GIF du triangle Subjective Logic.

## Reprise par un autre agent

- [Comparatif CPU sur UDP réservé](../../docs/experiments/cpu-support-68/CPU_SUPPORT_68.md). Reproduire avec le ZIP local et les commandes répertoriées. `cdist` est la voie rapide équivalente sur ce split. Les prototypes changent fortement la charge d’abstention bénigne. Les réplications sur ICMP et SYN restent ouvertes.
- [Provenance des 68 CSV](../../docs/experiments/capture-provenance/PROVENANCE.md). La prochaine preuve utile est un registre des sessions du distributeur. Les correspondances candidates ne renseignent aucun groupe de capture.
- [Expérience d’exposition appariée](https://github.com/keynepekar/u-shield/pull/32) et [revue à charge fixée](https://github.com/keynepekar/u-shield/pull/33). L’abstention envoie les cas en revue. Elle ne constitue pas une alerte. À budget de revue égal, compter les vraies alertes récupérées, les faux signalements et les cas sans verdict. Garder les tests réservés hors de toute sélection de paramètres.
