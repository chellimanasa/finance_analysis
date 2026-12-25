"""Run from backend. No personal database records are used."""

from pathlib import Path
from time import perf_counter
import json
import pandas as pd, numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import precision_recall_fscore_support, confusion_matrix
from app.ml.features import features
from app.ml.models import fit, scores, cutoff, TRAIN, START
from app.ml.explain import explain

out = Path("../research/experiment_results")
out.mkdir(parents=True, exist_ok=True)


def groups(file):
    return [
        (u, features(g), g)
        for u, g in pd.read_csv("datasets/" + file + ".csv").groupby("user", sort=True)
    ]


def run():
    data = groups("synthetic")
    dev, test = data[:4], data[4:]
    pooled = fit(pd.concat([x.iloc[:TRAIN] for _, x, _ in dev]))
    fixed = cutoff(
        np.concatenate([scores(pooled, x.iloc[TRAIN:START]) for _, x, _ in dev])
    )
    results = []
    explanations = []
    agreement = []
    raw = ["Amount", "Weekday", "Month sine", "Month cosine", "Category"]
    generic = fit(pd.concat([x[raw].iloc[:TRAIN] for _, x, _ in dev]))
    generic_cut = cutoff(
        np.concatenate([scores(generic, x[raw].iloc[TRAIN:START]) for _, x, _ in dev])
    )
    for mode, algo in [
        ("Generic", "Isolation Forest"),
        ("Pooled", "Isolation Forest"),
        ("Personal fixed", "Isolation Forest"),
        ("Adaptive", "Isolation Forest"),
        ("Adaptive", "LOF"),
        ("Adaptive", "One-Class SVM"),
    ]:
        truth = []
        pred = []
        elapsed = 0
        for u, x, g in test:
            model = pooled if mode == "Pooled" else fit(x.iloc[:TRAIN], algo)
            threshold = (
                fixed
                if mode != "Adaptive"
                else cutoff(scores(model, x.iloc[TRAIN:START]))
            )
            if mode == "Generic":
                model, threshold, x = generic, generic_cut, x[raw]
            future = x.iloc[START:]
            t = perf_counter()
            flags = scores(model, future) > threshold
            elapsed += perf_counter() - t
            truth.extend(g.label.iloc[START:])
            pred.extend(flags)
            if mode == "Adaptive" and algo == "Isolation Forest":
                a = explain(model, future[flags])
                b = explain(fit(x.iloc[:TRAIN], seed=71), future[flags])
                for p, q in zip(a, b):
                    explanations.append(
                        {f["feature"]: abs(f["impact"]) for f in p["factors"]}
                    )
                    agreement.append(
                        p["factors"][0]["feature"] == q["factors"][0]["feature"]
                    )
        tn, fp, fn, tp = map(int, confusion_matrix(truth, pred).ravel())
        p, r, f, _ = precision_recall_fscore_support(
            truth, pred, average="binary", zero_division=0
        )
        results.append(
            dict(
                mode=mode,
                model=algo,
                precision=round(p, 4),
                recall=round(r, 4),
                f1=round(f, 4),
                fpr=round(fp / (fp + tn), 4),
                ms=round(elapsed * 1000 / len(pred), 4),
                tn=tn,
                fp=fp,
                fn=fn,
                tp=tp,
            )
        )
    retail = []
    for u, x, g in groups("retail"):
        if len(x) <= START:
            continue
        model = fit(x.iloc[:TRAIN])
        flags = scores(model, x.iloc[START:]) > cutoff(
            scores(model, x.iloc[TRAIN:START])
        )
        retail.append(dict(user=int(u), n=len(flags), alerts=int(flags.sum())))
    importance = (
        pd.DataFrame(explanations).fillna(0).mean().sort_values(ascending=False)
    )
    report = dict(
        results=results,
        retail=retail,
        agreement=round(float(np.mean(agreement)), 4),
        alerts=len(agreement),
        importance=importance.to_dict(),
    )
    (out / "results.json").write_text(json.dumps(report, indent=2))
    table = pd.DataFrame(results)
    table.to_csv(out / "metrics.csv", index=False)
    table.index = table["mode"] + " / " + table.model
    table[["precision", "recall", "f1", "fpr"]].plot.barh(
        figsize=(10, 5),
        color=["#137568", "#6c56cb", "#438adc", "#f28b55"],
        xlim=(0, 1.15),
    )
    plt.tight_layout()
    plt.savefig(out / "comparison.png", dpi=160)
    plt.close()
    importance.head(10).sort_values().plot.barh(
        color="#137568", title="Mean absolute SHAP on personal forest alerts"
    )
    plt.tight_layout()
    plt.savefig(out / "importance.png", dpi=160)
    print(table.to_string(), retail, report["agreement"])


if __name__ == "__main__":
    run()
