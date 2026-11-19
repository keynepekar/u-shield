# Comparer le support exact, MiniBatchKMeans et e-means

Le pilote peut utiliser trois références sur les mêmes partitions. La
référence exacte conserve la distance au cinquième voisin de train.
MiniBatchKMeans et e-means conservent uniquement les centroïdes et utilisent
la distance au plus proche. Ils emploient le même calcul de distance et
reçoivent les mêmes vecteurs train standardisés en float32. La comparaison
entre les deux méthodes à budget de centroïdes constant isole l’algorithme
d’apprentissage des prototypes. Le contraste avec le support exact inclut
le changement de cinquième voisin à plus proche centroïde.

Chaque méthode fixe son échelle et son seuil sur la validation ID à la
même cible de couverture de 90 %. Le comparateur exige les mêmes
identifiants de test, la même empreinte de split, les mêmes réglages de
classificateurs et les mêmes probabilités et verdicts binaires. Il vérifie
les métriques enregistrées et exporte les comptes de rejet par modèle et
partition, les temps CPU de support et la configuration effective.

## Ce que la littérature permet de tester

| Lecture | Application à U-SHIELD |
| --- | --- |
| [Sun et al., ICML 2022](https://proceedings.mlr.press/v162/sun22d.html) | La distance aux voisins peut classer des exemples atypiques. Leurs résultats dépendent de la représentation et portent sur des embeddings d’image. Conserver une référence exacte dans le même espace standardisé pour mesurer la perte à la compression. |
| [Sculley, WWW 2010](https://doi.org/10.1145/1772690.1772862) | MiniBatchKMeans fournit un témoin CPU qui apprend des centroïdes à partir de mini-lots. Relever le temps d’apprentissage et celui du scoring séparément. |
| [Bessa et al., préprint du 6 novembre 2026](https://arxiv.org/abs/2611.09501) et [Faiss](https://github.com/facebookresearch/faiss/blob/14392c952788ca1d6980361cf01d1c8736afc4db/contrib/e_means/README.md) | e-means met à jour les centroïdes avec des moyennes mobiles et réduit le nombre de passes sur leurs benchmarks. L’expérience utilise le vrai backend `NumpyEmeans` du paquet CPU. Mesurer le coût sur les petits lots du pilote et juger les décisions avec rappel et abstentions, en plus de la distance. |
| [Weiss, préprint du 13 novembre 2026](https://arxiv.org/abs/2611.18238) et [Faiss #5907](https://github.com/facebookresearch/faiss/issues/5907) | La réactivation par faible effectif peut déplacer le centre d’un petit groupe isolé. Tester un groupe connu rare et relever ses abstentions avec et sans réactivation. La variante proposée par Weiss est une piste distincte, à évaluer si cet effet apparaît sur les groupes pertinents. |

## Vérification sans le dataset

Activer un environnement Python 3.12. Le paquet utilisé pour e-means est
`faiss-cpu==1.16.0`, installé par l’extra. Le parcours a été exécuté sous
Linux x86-64 avec Python 3.12.14. PyPI fournit aussi une roue Windows x86-64
pour Python 3.12. Le venv de la démo Windows utilise Python 3.15. Créer un
venv 3.12 séparé pour cet essai. [Distribution PyPI](https://pypi.org/project/faiss-cpu/1.16.0/#files)

```text
python -m pip install -e ".[e-means]"
python examples/synthetic_pipeline.py --support exact --profile --output artifacts/support-exact-smoke
python examples/synthetic_pipeline.py --support minibatch-kmeans --prototypes 8 --profile --output artifacts/support-minibatch-smoke
python examples/synthetic_pipeline.py --support e-means --prototypes 8 --profile --output artifacts/support-emeans-smoke
python examples/compare_support.py artifacts/support-exact-smoke artifacts/support-minibatch-smoke artifacts/support-emeans-smoke --output artifacts/support-comparison-smoke.json
python examples/support_rare_control.py --with-emeans --output artifacts/support-rare-control.json
python -m unittest discover -s tests -v
```

`--em-disable-revival` pose `unused_threshold=0`. Par défaut, la recette
Faiss décide selon la dimension. Le manifeste enregistre la version, la
recette effective et le nombre de centres réactivés. Le test de groupe
rare emploie trois seeds avec des nuages gaussiens, une validation et un
test synthétiques distincts. Il sert à repérer un effet sur l’abstention
des exemples connus rares.

Contrôle exécuté sur CPU avec Faiss 1.16.0. Les cellules donnent le nombre
d’abstentions parmi les 12 points rares connus au test.

| Seed | Voisins exacts | MiniBatchKMeans | e-means par défaut | e-means sans réactivation |
| --- | ---: | ---: | ---: | ---: |
| 42 | 12 | 2 | 2 | 2 |
| 43 | 12 | 12 | 12 | 4 |
| 44 | 12 | 2 | 2 | 2 |

Le contrôle montre une sensibilité à la seed et à la réactivation. Chaque
bras utilise son propre seuil gelé à la même cible de validation. Il faut
lire ces comptes avec ceux du groupe commun et les couvertures réalisées,
disponibles dans le JSON. L’abstention de tout le groupe rare peut aussi
survenir avec la référence exacte. Ce tableau porte sur la fixture gaussienne.

## Passation au PC avec CICIoT2023

Le prétest GitHub Actions installe les dépendances CPU à partir du
[verrou Python 3.12](../requirements/windows-cpu-py312.txt) et vérifie les
empreintes des roues. Pour reproduire cet environnement dans PowerShell,
lancer depuis la racine du dépôt avec un nouveau venv.

```powershell
py -3.12 -m venv venv/cpu-312
$py = ".\venv\cpu-312\Scripts\python.exe"
& $py -m pip install --only-binary=:all: --require-hashes -r requirements/windows-cpu-py312.txt
$env:PYTHONPATH = (Resolve-Path src).Path
& $py -m unittest discover -s tests -v
```

Le 19 novembre 2026, `pip-audit` 2.10.1 a vérifié les versions résolues
des environnements Linux `experiment` (17 paquets) et Faiss (9 paquets)
et n’a signalé aucun avis connu. Ce contrôle porte sur les dépendances
Python répertoriées, avec les avis disponibles lors du lancement.

1. Récupérer la branche de la PR de support. Elle inclut le comparatif
   [classificateurs CPU](CPU_CLASSIFIERS.md). Reproduire d’abord le
   [pilote ICMP de référence](PUBLIC_PILOT.md) sur les sources vérifiées.
2. Depuis la racine du dépôt, créer de nouveaux chemins de sortie et
   lancer les trois bras avec la même version Python et scikit-learn.
   Garder les mêmes options de classificateurs pour les trois. Les lignes
   ci-dessous fonctionnent avec le venv activé. Sous PowerShell, on peut
   aussi remplacer `python` par `& $py` pour utiliser le venv ci-dessus.

```text
python examples/public_pilot.py --raw-root data/raw/icmp-reference --sources data/raw/icmp-reference/pilot_sources_observed.json --split file-disjoint --held-out ICMP --seed 42 --per-file 1000 --support exact --profile --output artifacts/icmp-42-exact
python examples/public_pilot.py --raw-root data/raw/icmp-reference --sources data/raw/icmp-reference/pilot_sources_observed.json --split file-disjoint --held-out ICMP --seed 42 --per-file 1000 --support minibatch-kmeans --prototypes 64 --profile --output artifacts/icmp-42-minibatch
python examples/public_pilot.py --raw-root data/raw/icmp-reference --sources data/raw/icmp-reference/pilot_sources_observed.json --split file-disjoint --held-out ICMP --seed 42 --per-file 1000 --support e-means --prototypes 64 --profile --output artifacts/icmp-42-emeans
python examples/review_pilot.py splits artifacts/icmp-42-exact artifacts/icmp-42-minibatch artifacts/icmp-42-emeans --raw-root data/raw/icmp-reference --sources data/raw/icmp-reference/pilot_sources_observed.json --output artifacts/icmp-42-support-check.json
python examples/compare_support.py artifacts/icmp-42-exact artifacts/icmp-42-minibatch artifacts/icmp-42-emeans --output artifacts/icmp-42-support-comparison.json
```

3. Refaire le même protocole sur le lot 68 fichiers après le contrôle du
   manifeste élargi. Priorité à UDP seed 42, puis compléter la matrice
   ICMP/SYN/UDP. Noter la RAM maximale et le temps global par processus
   avec le même outil de mesure. Pour le support, lire séparément
   `support_fit`, `support_validation` et `support_test`.
4. Avant les nouveaux runs, fixer le gain minimal intéressant et le
   recul toléré sur rappel, fausses alertes et abstentions bénignes. Un
   point de départ à discuter est un scoring du support deux fois plus
   rapide et au plus deux points de variation défavorable sur ces taux.
   Consigner les valeurs par seed et sous-type ainsi que les comptes des
   alertes correctes retenues. Le rejet peut déplacer des erreurs ou des
   alertes correctes vers les abstentions. La provenance reste file-disjoint
   exploratoire et l’indépendance des captures reste à vérifier.
