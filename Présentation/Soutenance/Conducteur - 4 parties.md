# Soutenance U-SHIELD · 23 novembre 2026

Le [PowerPoint détaillé](U-SHIELD%20-%20Soutenance%204%20parties.pptx) comporte neuf diapos pour les sept minutes d’oral, puis une annexe CPU pour les questions. Les notes donnent les transitions. Répéter en pointant une valeur ou une zone par diapo.

## Oral · 7 minutes

| Temps | Partie / écran | À montrer ou à dire |
| --- | --- | --- |
| 0:00–0:20 | 1 · Question | Poser la question de l’abstention sur un sous-type réservé. Montrer les trois sorties du détecteur. |
| 0:20–1:00 | 1 · Du checkpoint au projet final | « At midterm, the runnable pipeline worked on a synthetic fixture. We now have a public-data test that counts what rejection costs. » Pointer les 68 CSV. |
| 1:00–1:50 | 2 · Décision | Montrer le GIF. La forêt fournit le score et le verdict initial. Le voisinage mesure le support, qui peut retenir le verdict. |
| 1:50–2:40 | 2 · Split | Suivre train, calibration, validation, test. Pointer le sous-type qui ne passe par aucune étape de réglage. |
| 2:40–3:05 | 3 · Deux cas publics | Montrer les deux scores supérieurs à 99 %. Poser la question du coût de l’abstention à l’échelle du test. |
| 3:05–4:05 | 3 · Tableau UDP | Descendre de 41 997 à 13 sur 42 000. Pointer 604 bénins en abstention sur 1 999 et la couverture à 3,20 %. |
| 4:05–5:05 | 3 · Figure appariée | Montrer le gain d’alertes du bras exposé, puis les 87,8 % d’abstention bénigne pour SYN. Les barres d’étendue décrivent trois seeds. |
| 5:05–5:55 | 3 · File de revue | « Even if a reviewer recovered every correct alert in 1,000 slots, only 1,013 of 42,000 attacks would be flagged. » Ce total est une borne calculée à partir des labels. |
| 5:55–7:00 | 4 · Conclusion et limites | Donner le résultat en une phrase. Citer le split par fichier et l’indépendance des captures encore à établir. Présenter la politique à plafonds comme question ouverte si l’équipe souhaite prolonger le travail. |

## Démo · 5 minutes

Préparer sur le PC le venv CPU du projet. À la répétition, vérifier `python "Présentation/Demo/demo.py" --recalculate --render-only` avec le même exécutable Python que celui utilisé en salle. En démo, cette commande démarre le calcul et ouvre la page locale :

```powershell
python "Présentation/Demo/demo.py" --recalculate
```

1. **0:00–1:30** · Lancer le calcul. Dire « This is a live run on a synthetic fixture. » Montrer les 380 prédictions calculées sur les deux modèles. Pointer les cas synthétiques dans la page ouverte.
2. **1:30–3:30** · Passer au [replay public](Replay%20CICIoT2023.html). Dire « These are recorded predictions from CICIoT2023. » Suivre `0` puis `1` puis `4`. Pointer les masses et les verdicts.
3. **3:30–5:00** · Appuyer sur `5` pour le tableau UDP. Dire que ce tableau vient d’un autre run et montrer ses dénominateurs. Garder le PNG de secours et le PDF du diapo accessibles hors connexion.

## Questions · 5 minutes

- **Does uncertainty estimate the probability of error?** Here it is the uncommitted mass of the opinion. It grows as the distance from the training reference grows.
- **Why is a full review queue still insufficient?** At 1,000 slots its size caps the possible recovery, even when all selected records are withheld correct alerts.
- **Are the sources independent?** CSV files are disjoint across splits. We do not yet have capture-session IDs.
- **How fast is the support search?** The optional slide reports the test-scoring phase. The 9.55× result compares exact and compiled Euclidean support on the same UDP split.
