"""Predeclared synthetic controls for an offline oral demonstration, not a benchmark."""
import argparse
import csv
import hashlib
import json
import math
import platform
import random
import subprocess
from pathlib import Path

import numpy as np
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.frozen import FrozenEstimator
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ushield.data import Record, build_split, model_inputs
from ushield.opinion import opinion_from_probability
from ushield.support import NeighborSupport

SEEDS = list(range(42, 52))
SCENARIOS = {"far": (2., 2., 4.), "blindspot": (-1., -1., 4.), "overlap": (0., 0., 0.)}
POLICIES = ("no_rejection", "margin", "fixed_evidence", "support_sl")
LABELS = {"id": "Attaque connue", "far": "Inconnue éloignée",
          "blindspot": "Inconnue trompeuse", "overlap": "Inconnue indiscernable"}
POLICY_NAMES = {"no_rejection": "Témoin", "margin": "Confiance", "fixed_evidence": "SL fixe", "support_sl": "U-SHIELD"}
MODEL_NAMES = {"logistic": "Régression logistique", "forest": "Forêt aléatoire"}


def generate(seed, scenario):
    rng = random.Random(seed)
    rows = []
    for label, subtype, mean in ((0, "benign", (0., 0., 0.)), (1, "known", (2., 2., 0.))):
        for group in range(40):
            for index in range(5):
                rid = f"{subtype}-{group}-{index}"
                rows.append(Record(rid, tuple(rng.gauss(m, 1.) for m in mean), label,
                                   subtype, f"{subtype}-group-{group}", True))
    rng = random.Random(seed + 10000)
    for group in range(20):
        for index in range(5):
            rows.append(Record(f"held-{group}-{index}",
                               tuple(rng.gauss(m, 1.) for m in SCENARIOS[scenario]),
                               1, "held", f"held-group-{group}", True))
    return build_split(rows, feature_schema=["synthetic_x1", "synthetic_x2", "synthetic_x3"],
                       held_out_subtype="held", seed=seed,
                       generator={"name": "controlled_gaussians", "seed": seed,
                                  "scenario": scenario, "means": SCENARIOS[scenario],
                                  "standard_deviation": 1., "group_note": "artificial groups only"})


def threshold(scores, coverage=.9):
    if not 0 < coverage <= 1 or not scores or not all(math.isfinite(float(x)) for x in scores):
        raise ValueError("finite nonempty scores and coverage in (0,1] required")
    return float(sorted(scores)[math.ceil(len(scores) * coverage) - 1])


def metrics(truth, prediction, accepted):
    y, pred, accept = np.asarray(truth), np.asarray(prediction), np.asarray(accepted, dtype=bool)
    if not (len(y) == len(pred) == len(accept)) or not len(y):
        raise ValueError("nonempty aligned inputs required")
    if not set(y).issubset({0, 1}) or not set(pred).issubset({0, 1}):
        raise ValueError("binary truth and predictions required")
    attacks, benign = y == 1, y == 0
    counts = dict(total=len(y), accepted=int(accept.sum()),
                  accepted_errors=int(((pred != y) & accept).sum()),
                  attacks=int(attacks.sum()), benign=int(benign.sum()),
                  detected=int(((pred == 1) & attacks & accept).sum()),
                  missed=int(((pred == 0) & attacks & accept).sum()),
                  attack_abstentions=int((attacks & ~accept).sum()),
                  false_alerts=int(((pred == 1) & benign & accept).sum()))
    def rate(num, den):
        return counts[num] / counts[den] if counts[den] else None
    counts.update(coverage=rate("accepted", "total"), risk=rate("accepted_errors", "accepted"),
                  recall=rate("detected", "attacks"), missed_rate=rate("missed", "attacks"),
                  attack_abstention=rate("attack_abstentions", "attacks"),
                  fpr=rate("false_alerts", "benign"))
    counts["undefined_reasons"] = {k: "zero denominator" for k, v in counts.items() if v is None}
    return counts


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False, ensure_ascii=False) + "\n", encoding="utf-8")


def run(output):
    output.mkdir(parents=True, exist_ok=False)
    protocol = {"data_mode": "synthetic_smoke_test", "source": "original artificial Gaussian vectors",
                "seeds": SEEDS, "scenarios": SCENARIOS, "policies": POLICIES,
                "validation_coverage_target": .9, "attack_threshold": .5,
                "support_neighbors": 5, "evidence_max": 10, "prior_weight": 2,
                "paired_design": "same fitted scores and same decisions for all policies",
                "selection": "all scenarios and all seeds fixed before scoring; no test tuning",
                "control": "no_rejection is the same classifier with abstention disabled",
                "limitations": ["No network traffic, real attack simulation or CICIoT2023 performance.",
                                "Synthetic means intentionally construct successes and failures.",
                                "Groups are artificial; they are not real capture independence.",
                                "Standard deviations across seeds are simulation variability, not real-world confidence intervals.",
                                "Abstention is not attack detection or automatic protection."]}
    dump(output / "protocol.json", protocol)  # Freeze before any test scoring.
    results, predictions, curves = [], [], []
    for seed in SEEDS:
        splits, _ = generate(seed, "far")
        train_x, train_y = model_inputs(splits["train"])
        cal_x, cal_y = model_inputs(splits["calibration"])
        val_x, _ = model_inputs(splits["validation"])
        support = NeighborSupport(neighbors=5).fit(train_x)
        support.calibrate_scale(val_x)
        val_support = support.score(val_x)
        val_u = [opinion_from_probability(.5, 10*s).uncertainty for s in val_support]
        models = {"logistic": make_pipeline(StandardScaler(), LogisticRegression(random_state=seed)),
                  "forest": RandomForestClassifier(n_estimators=50, n_jobs=1, random_state=seed)}
        for name, model in models.items():
            model.fit(train_x, train_y)
            calibrated = CalibratedClassifierCV(FrozenEstimator(model), method="sigmoid", cv=2)
            calibrated.fit(cal_x, cal_y)
            val_p = calibrated.predict_proba(val_x)[:, 1]
            scores = {"no_rejection": [0.] * len(val_x), "margin": list(1-2*np.abs(val_p-.5)),
                      "fixed_evidence": [1/6] * len(val_x), "support_sl": val_u}
            thresholds = {policy: threshold(s) for policy, s in scores.items()}
            frozen = {"seed": seed, "model": name, "thresholds": thresholds,
                      "validation_actual_coverage": {p: float(np.mean(np.asarray(s) <= thresholds[p])) for p, s in scores.items()},
                      "support_scale": support.distance_scale, "fit_ids": [r.record_id for r in splits['train']],
                      "calibration_ids": [r.record_id for r in splits['calibration']],
                      "validation_ids": [r.record_id for r in splits['validation']]}
            dump(output / f"frozen-{seed}-{name}.json", frozen)
            for scenario in SCENARIOS:
                current, manifest = generate(seed, scenario)
                for p in ("train", "calibration", "validation", "id_test"):
                    assert current[p] == splits[p]
                dump(output / f"split-{seed}-{scenario}.json", manifest)
                benign = [r for r in current["id_test"] if r.label == 0]
                evaluations = {scenario: benign + current["ood_attack"]}
                if scenario == "far":
                    evaluations["id"] = current["id_test"]
                for evaluation, rows in evaluations.items():
                    x, y = model_inputs(rows)
                    probability = calibrated.predict_proba(x)[:, 1]
                    binary = (probability >= .5).astype(int)
                    sup = support.score(x)
                    opinions = [opinion_from_probability(float(p), 10*s) for p, s in zip(probability, sup)]
                    u = np.array([o.uncertainty for o in opinions])
                    test_scores = {"no_rejection": np.zeros(len(rows)), "margin": 1-2*np.abs(probability-.5),
                                   "fixed_evidence": np.full(len(rows), 1/6), "support_sl": u}
                    # Under this mapping, support-u and direct distance rejection have identical rankings.
                    distances = support.distances(x)
                    assert np.array_equal(np.argsort(u, kind='stable'), np.argsort(distances, kind='stable'))
                    for policy, score in test_scores.items():
                        accepted = score <= thresholds[policy]
                        results.append({"seed": seed, "model": name, "evaluation": evaluation,
                                        "policy": policy, **metrics(y, binary, accepted)})
                        for i, r in enumerate(rows):
                            predictions.append(dict(seed=seed, model=name, evaluation=evaluation, policy=policy,
                                record_id=r.record_id, truth=r.label, subtype=r.subtype,
                                probability=float(probability[i]), prediction=int(binary[i]),
                                uncertainty=float(u[i]), rejection_score=float(score[i]),
                                accepted=bool(accepted[i]), decision=("ATTACK" if binary[i] else "BENIGN") if accepted[i] else "ABSTAIN"))
                        if seed == SEEDS[0]:
                            # Descriptive curves only: none of these test cutoffs changes the frozen policy.
                            for cutoff in np.unique(score):
                                m = metrics(y, binary, score <= cutoff)
                                curves.append(dict(model=name, evaluation=evaluation, policy=policy,
                                                   coverage=m['coverage'], risk=m['risk']))
        print(f"completed seed {seed}", flush=True)
    dump(output / "metrics.json", results)
    dump(output / "descriptive_curves_seed42.json", curves)
    with (output / "predictions.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(predictions[0]))
        writer.writeheader(); writer.writerows(predictions)
    summary = []
    for model in MODEL_NAMES:
        for evaluation in LABELS:
            for policy in POLICIES:
                rows = [r for r in results if (r['model'],r['evaluation'],r['policy']) == (model,evaluation,policy)]
                entry = dict(model=model,evaluation=evaluation,policy=policy,repetitions=len(rows))
                for key in ('coverage','risk','recall','missed_rate','attack_abstention','fpr'):
                    values = [r[key] for r in rows if r[key] is not None]
                    entry[key+'_mean'] = float(np.mean(values)) if values else None
                    entry[key+'_std'] = float(np.std(values,ddof=1)) if len(values)>1 else None
                    entry[key+'_defined_repetitions'] = len(values)
                summary.append(entry)
    dump(output / "summary.json", summary)
    with (output / "summary.csv").open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=list(summary[0]));writer.writeheader();writer.writerows(summary)
    root = Path(__file__).resolve().parents[1]
    manifest = {**protocol, "git_commit": subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),
                "git_status": subprocess.check_output(['git','status','--porcelain'],cwd=root,text=True).strip(),
                "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "python": platform.python_version(), "sklearn": sklearn.__version__, "numpy": np.__version__,
                "prediction_rows": len(predictions), "metric_rows": len(results)}
    dump(output / "manifest.json", manifest)
    plot(output, summary, predictions, curves)
    report(output, summary)


def plot(output, summary, predictions, curves):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,
                         'axes.spines.right':False,'figure.facecolor':'white','savefig.facecolor':'white'})
    footer = 'DONNÉES SYNTHÉTIQUES • 10 graines fixées (42–51) • OFFLINE DATASET REPLAY • aucune performance réelle mesurée'
    def save(fig, name, title, note=footer):
        fig.suptitle(title, fontsize=19, fontweight='bold', y=.98)
        fig.text(.5,.015,note,ha='center',fontsize=10,color='#475569')
        fig.tight_layout(rect=(0,.06,1,.92))
        fig.savefig(output/(name+'.png'),dpi=200)
        fig.savefig(output/(name+'.svg'))
        plt.close(fig)
    colors={'no_rejection':'#64748b','margin':'#b45309','fixed_evidence':'#a855f7','support_sl':'#0369a1'}
    for model, model_name in MODEL_NAMES.items():
        fig,axs=plt.subplots(2,2,figsize=(14,9))
        for ax,evaluation in zip(axs.flat,LABELS):
            rows=[next(r for r in summary if (r['model'],r['evaluation'],r['policy'])==(model,evaluation,p)) for p in POLICIES]
            bottom=np.zeros(4)
            for field,label,color in [('recall_mean','Attaque détectée','#15803d'),('missed_rate_mean','Attaque manquée','#dc2626'),('attack_abstention_mean','Abstention','#0369a1')]:
                values=np.array([r[field]*100 for r in rows])
                ax.bar(range(4),values,bottom=bottom,color=color,label=label,width=.65)
                for i,v in enumerate(values):
                    if v>=8: ax.text(i,bottom[i]+v/2,f'{v:.0f} %',ha='center',va='center',color='white',fontweight='bold')
                bottom+=values
            ax.set(xticks=range(4),xticklabels=[POLICY_NAMES[p] for p in POLICIES],ylim=(0,100),ylabel='% des attaques',title=LABELS[evaluation])
        handles,names=axs[0,0].get_legend_handles_labels()
        fig.legend(handles,names,loc='upper center',bbox_to_anchor=(.5,.925),ncol=3,frameon=False)
        save(fig,'01_attaques_'+model,'Que deviennent les attaques ? — '+model_name)
        fig,axs=plt.subplots(2,2,figsize=(14,9))
        for ax,evaluation in zip(axs.flat,LABELS):
            for policy in ('margin','support_sl'):
                rows=[r for r in curves if (r['model'],r['evaluation'],r['policy'])==(model,evaluation,policy)]
                ax.plot([r['coverage']*100 for r in rows],[r['risk']*100 for r in rows],color=colors[policy],label=POLICY_NAMES[policy])
                r=next(r for r in summary if (r['model'],r['evaluation'],r['policy'])==(model,evaluation,policy))
                ax.errorbar(r['coverage_mean']*100,r['risk_mean']*100,xerr=r['coverage_std']*100,yerr=r['risk_std']*100,fmt='o',color=colors[policy],capsize=3)
            base=next(r for r in summary if (r['model'],r['evaluation'],r['policy'])==(model,evaluation,'no_rejection'))
            ax.scatter([100],[base['risk_mean']*100],marker='*',s=160,color=colors['no_rejection'],label='Témoin / SL fixe',zorder=5)
            ax.set(xlim=(0,103),ylim=(0,100),xlabel='Couverture : décisions conservées (%)',ylabel='Erreurs parmi les décisions (%)',title=LABELS[evaluation])
            ax.grid(alpha=.15);ax.legend(fontsize=9)
        save(fig,'02_risque_couverture_'+model,'Compromis erreurs / abstention — '+model_name,
             'SYNTHÉTIQUE • Courbes : graine 42, descriptives • Points : seuils gelés sur validation, moyenne ± écart-type de 10 graines')
    fig,axs=plt.subplots(1,3,figsize=(17,6))
    groups=['benign','known','far','blindspot','overlap']
    names=['Bénin','Attaque\nconnue','Inconnue\néloignée','Inconnue\ntrompeuse','Inconnue\nindiscernable']
    for ax,model,field,title in [(axs[0],'logistic','uncertainty','Incertitude U-SHIELD (commune aux deux modèles)'),
                                (axs[1],'logistic','probability','Probabilité d’attaque — régression logistique'),
                                (axs[2],'forest','probability','Probabilité d’attaque — forêt aléatoire')]:
        values=[]
        for group in groups:
            values.append([r[field] for r in predictions if r['model']==model and r['policy']=='no_rejection'
                           and ((group in ('benign','known') and r['evaluation']=='id' and r['subtype']==group)
                                or (r['evaluation']==group and r['subtype']=='held'))])
        ax.boxplot(values,tick_labels=names,showfliers=False,patch_artist=True,
                   boxprops={'facecolor':'#bae6fd','edgecolor':'#0369a1'},medianprops={'color':'#0f172a','linewidth':2})
        ax.set(title=title,ylim=(0,1.03));ax.tick_params(axis='x',labelsize=9);ax.grid(axis='y',alpha=.15)
    save(fig,'03_scores_et_limites','Confiance du classifieur et manque de support : deux signaux différents',
         footer+'\nBoîtes : médiane et quartiles ; moustaches 1,5 IQR ; valeurs extrêmes masquées. u n’est pas une probabilité d’erreur.')
    fig,axs=plt.subplots(1,2,figsize=(14,6))
    for ax,model in zip(axs,MODEL_NAMES):
        bottom=np.zeros(4)
        for kind,label,color in [('correct','Bénin accepté','#15803d'),('false_alert','Fausse alerte','#dc2626'),('abstain','Abstention','#0369a1')]:
            values=[]
            for policy in POLICIES:
                per_seed=[]
                for seed in SEEDS:
                    rows=[r for r in predictions if r['seed']==seed and r['model']==model
                          and r['evaluation']=='id' and r['policy']==policy and r['truth']==0]
                    count=sum((r['accepted'] and r['prediction']==0) if kind=='correct' else
                              (r['accepted'] and r['prediction']==1) if kind=='false_alert' else
                              not r['accepted'] for r in rows)
                    per_seed.append(count/len(rows)*100)
                values.append(float(np.mean(per_seed)))
            ax.bar(range(4),values,bottom=bottom,color=color,label=label,width=.65)
            for i,v in enumerate(values):
                if v>=5: ax.text(i,bottom[i]+v/2,f'{v:.1f} %',ha='center',va='center',color='white',fontweight='bold')
            bottom+=values
        ax.set(xticks=range(4),xticklabels=[POLICY_NAMES[p] for p in POLICIES],ylim=(0,100),ylabel='% du trafic bénin témoin',title=MODEL_NAMES[model])
    handles,names=axs[0].get_legend_handles_labels()
    fig.legend(handles,names,loc='upper center',bbox_to_anchor=(.5,.925),ncol=3,frameon=False)
    save(fig,'04_temoin_benin','Expérience témoin : que devient le trafic sans attaque ?')


def report(output, summary):
    lines=['# Résultats pour l’oral — expérience contrôlée synthétique',
           '', '**Ne pas présenter ces chiffres comme des performances CICIoT2023 ou des attaques réseau réelles.**',
           '', 'Témoin : même classifieur, mêmes scores et mêmes décisions binaires, abstention désactivée. '
           'Contrôles : rejet par marge de confiance et SL à quantité d’évidence fixe. '
           'Méthode étudiée : évidence dépendant du support de données d’apprentissage.',
           '', '10 graines prédéfinies (42–51), 2 modèles. Par graine : 400 lignes connues et 100 attaques inconnues artificielles. '
           'Les groupes synthétiques, IDs et empreintes de features sont disjoints entre partitions. '
           'Prétraitement/classifieur/support ajustés sur train, calibrateur sur calibration, échelle et seuils sur validation. '
           'Le test OOD réutilise les mêmes lignes bénignes que le test ID. Aucun réglage à partir des scores de test.',
           '', 'Scénarios fixés avant calcul : attaque connue ; inconnue éloignée mais encore détectable ; '
           'inconnue trompeuse située du côté bénin ; inconnue de même distribution que le bénin (limite informationnelle). '
           'Ce sont des constructions pédagogiques, pas des mécanismes réseau ICMP/SYN/UDP.',
           '', '## Résultats (moyennes de 10 répétitions)',
           '', '| Modèle | Cas | Politique | Couverture | Erreur acceptée | Détection attaques | Abstention attaques | FPR bénin |',
           '|---|---|---|---:|---:|---:|---:|---:|']
    for r in summary:
        fmt=lambda key: f"{r[key+'_mean']*100:.1f} %" if r[key+'_mean'] is not None else 'non défini'
        lines.append('| '+' | '.join([MODEL_NAMES[r['model']],LABELS[r['evaluation']],POLICY_NAMES[r['policy']],
                                     *(fmt(k) for k in ('coverage','risk','recall','attack_abstention','fpr'))])+' |')
    lines += ['', '## Lire les graphiques', '',
              '- 01 : séparation explicite entre attaques détectées, manquées et abstentions. Une abstention ne compte jamais comme détection.',
              '- 02 : risque parmi les décisions acceptées en fonction de la couverture. Les courbes (graine 42) sont descriptives, '
              'pas des seuils choisis sur le test. Les points sont les politiques gelées sur validation, moyenne ± écart-type sur 10 graines. '
              'Les dénominateurs changent entre ID et OOD : comparer les politiques à l’intérieur de chaque cas.',
              '- 03 : scores avant rejet. Une probabilité de classe élevée peut coexister avec un faible support. '
              'Une attaque indiscernable du bénin n’est pas résolue par l’abstention.',
              '- 04 : cohorte témoin bénigne : décisions correctes, fausses alertes et abstentions inutiles, '
              'sur le même test bénin réutilisé pour les comparaisons OOD.',
              '', '## Conclusions autorisées', '',
              'Le dispositif montre comment les décisions changent avec l’abstention dans les scénarios synthétiques définis. '
              'Il ne démontre pas une amélioration sur du trafic réel. Le support peut éviter des décisions erronées en refusant '
              'de répondre, mais il peut aussi rejeter des attaques que le témoin détectait correctement. '
              'Le contrôle SL fixe accepte toutes les égalités à son seuil et coïncide donc avec le témoin. '
              'L’incertitude SL est monotone en la distance dans ce mapping : le rejet par distance donnerait le même classement.',
              '', 'Les écarts-types reflètent la variabilité des simulations, pas un intervalle de confiance sur un réseau réel. '
              'Les observations répétées et le partage des bénins entre ID/OOD ne sont pas des mesures indépendantes.',
              '', 'Sources des nombres : metrics.json, summary.csv, predictions.csv. Protocole gelé : protocol.json. '
              'Seuils et couverture de validation : frozen-*.json. Appartenance aux splits : split-*.json. '
              'Code, environnement et empreinte du script : manifest.json.']
    (output/'RESULTATS_ORAL.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    run(parser.parse_args().output)
