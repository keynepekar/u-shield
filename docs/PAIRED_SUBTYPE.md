# Comparer un sous-type appris et un sous-type réservé

L’expérience estime l’effet de remplacer une partie des attaques
d’entraînement par des enregistrements du sous-type cible, à budget de
train constant. Les deux conditions voient exactement les mêmes tests ID
et cible, la même calibration et la même validation. Le test cible
réutilise les bénins du test ID dans les deux conditions. [Issue #16](https://github.com/keynepekar/u-shield/issues/16)

## Constitution des deux conditions

1. Construire le split de référence en réservant le sous-type cible au
   complet. Le splitter retire les lignes connues ayant un vecteur
   identique à celui d’une ligne cible, y compris celles du futur lot
   d’exposition.
2. Mélanger les groupes cibles avec la seed. Affecter la moitié arrondie
   au supérieur au test commun. Réserver les autres groupes au lot
   d’exposition. Un groupe est un fichier dans le pilote CICIoT2023, ou
   une capture lorsque sa provenance a été vérifiée. Retirer du lot
   d’exposition les vecteurs identiques à ceux du test cible.
3. Dans la condition exposée, remplacer par tirage déterministe au plus
   un quart des attaques de train, arrondi à l’entier inférieur. Le lot
   disponible peut réduire ce nombre. Conserver exactement les mêmes
   bénins, le budget total de train et les comptes par classe. Le plan
   échoue si aucune substitution n’est possible ou si la cible dispose
   de moins de deux groupes.
4. Garder la calibration et la validation sans la cible. Au moment des
   futurs runs, chaque modèle dérivera ses seuils sur cette validation
   commune. Rapporter les écarts appariés par sous-type et seed, avec les
   dénominateurs. Inclure rappel, FPR bénin, risque, couverture, abstentions
   par classe, Brier et log-loss. Les résultats du test restent descriptifs.

Le contrôle vérifie les deux partitions de train, les comptes par classe,
l’identité des lignes communes, l’isolation des fichiers ou captures et les
collisions de vecteurs entre partitions. Un fichier CICIoT2023 est une unité
de séparation exploratoire. L’indépendance des captures reste à établir.

## Vérification synthétique

Depuis la racine du dépôt, dans l’environnement du quick start, créer le
dossier `artifacts` au besoin et choisir un nouveau fichier JSON.

```text
python -m ushield.data paired-fixture --seed 42 --output artifacts/paired-42.json
python -m unittest discover -s tests -p test_paired_split.py -v
```

La commande produit un `paired_split_plan` en mode `synthetic_smoke_test`,
avec les groupes cibles, le compte des collisions et les identifiants par
condition et partition. Les seeds 42 à 44 ont chacune réservé 12 attaques
cibles communes et remplacé 3 attaques de train sur 12. Deux exécutions
avec la seed 42 ont produit le même JSON octet pour octet. Les tests
simulent un identifiant de test modifié, un fichier partagé, des vecteurs
identiques et plusieurs violations du budget ou de l’isolation cible.

Le prochain lot de code doit relier ce plan aux exécutions et à la
comparaison appariée. Le premier essai public attend le split de référence
vérifié et les sources gelées des 68 CSV. Conserver les manifestes détaillés
hors Git et partager les comptes agrégés. [Ordre des lots](ROADMAP.md#ordre-des-prochains-batchs)
