# Critères des essais CPU sur CICIoT2023

Version de travail fixée le 19 novembre 2026, avant les nouveaux runs publics.
Ces valeurs cadrent le pilote exploratoire. Si les ressources du PC
imposent un autre budget, noter la modification et le matériel avant de
lancer la série. Conserver cette version avec le compte rendu.
[Passation #23](https://github.com/keynepekar/u-shield/issues/23)

## Ordre et budget

| Palier | Comparaison | Plafond par processus du pilote |
| --- | --- | --- |
| 16 CSV | ICMP réservé, seed 42. Reproduire la référence et vérifier les commandes des trois classificateurs et des trois supports. | 20 min écoulées et 4 Gio de pic mémoire |
| 68 CSV | UDP réservé, seed 42, puis ICMP/SYN/UDP sur les seeds 42–44. | 60 min écoulées et 8 Gio de pic mémoire |

Utiliser 1 000 lignes par fichier, le split file-disjoint et un thread
natif. Les deux méthodes à prototypes utilisent 64 centres. Pour le
comparatif de supports, garder les mêmes modèles, splits, probabilités
et verdicts binaires. La cible de couverture en validation ID reste
de 90 %. Les commandes et l’environnement Windows sont dans le
[protocole CPU des prototypes](PROTOTYPE_SUPPORT.md).

Pour chaque processus, relever le temps écoulé, le pic du jeu de travail
sous Windows ou le pic RSS sous Linux. Consigner le CPU, la RAM, l’OS,
les versions du venv, le SHA du code et les digests des sources et du split.
`profile.json` donne les temps CPU du support et des modèles par phase.
Un dépassement de budget donne un résultat **hors budget** pour le bras
concerné et peut justifier d’interrompre ce bras.

## Lecture des résultats

- **Gain CPU.** Pour le scoring du support, viser
  `support_test(exact) / support_test(prototypes) ≥ 2` sur le palier 68 CSV.
  Faire trois répétitions appariées sur UDP seed 42, avec le même code,
  les mêmes entrées et le même PC. Rapporter les trois temps et leur médiane
  par méthode. Conserver aussi `support_fit` et `support_validation`.
- **Dégradation maximale exploratoire.** À seuils gelés sur validation,
  retenir un écart défavorable d’au plus **2 points de pourcentage** sur
  chacun des trois taux appariés par rapport aux voisins exacts : baisse du
  rappel sur toutes les attaques, hausse des fausses alertes sur tous les
  bénins, hausse des abstentions sur tous les bénins. Lire chaque seed,
  sous-type et partition (ID/OOD) avant toute agrégation. Un taux sans
  dénominateur rend ce critère indéterminé.
- **Coût de l’abstention.** Publier la couverture atteinte, les alertes
  correctes retenues, les attaques ayant reçu un verdict bénin, le risque
  généralisé et leurs dénominateurs. L’AUGRC et les points à couverture
  égale complètent les points de fonctionnement. [Rapport de rejet](MATCHED_COVERAGE.md)

Les seuils et réglages sont fixés avant le test selon le
[protocole de recherche](RESEARCH_PROTOCOL.md). Les critères ci-dessus
servent à qualifier les résultats de l’expérience. Les résultats OOD
restent descriptifs et sont exclus du choix du modèle, de la méthode de
support et des seuils. L’indépendance des captures reste à établir.

## À consigner par run

| Champ | Valeur |
| --- | --- |
| Sélection, sous-type, seed, empreinte de split | |
| Code, versions, OS, CPU, RAM | |
| Méthode, modèle, répétition, validation gelée | |
| Temps écoulé, pic mémoire, temps CPU par phase | |
| Comptes ID et OOD, écarts par rapport aux voisins exacts | |
| Vérification du split, état du budget, critères indéterminés | |

Dans le ticket, joindre les résultats agrégés et les commandes utilisées.
Conserver les CSV et les artefacts par ligne hors Git.
