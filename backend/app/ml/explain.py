import shap, numpy as np
from .features import encode


def explain(bundle, x):
    if x.empty:
        return []
    model, cols = bundle
    a = encode(x, cols)
    tree = shap.TreeExplainer(model)
    values = -tree.shap_values(a.values)
    base = -float(np.ravel(tree.expected_value)[0])
    result = []
    for (_, row), v, (_, raw) in zip(a.iterrows(), values, x.iterrows()):
        factors = sorted(
            [
                dict(feature=k, value=float(row[k]), impact=float(t))
                for k, t in zip(cols, v)
            ],
            key=lambda item: -abs(item["impact"]),
        )
        leading = ", ".join(
            item["feature"] for item in [f for f in factors if f["impact"] > 0][:2]
        )
        message = f"{raw['Category']} spending was {raw['Category ratio']:.2f} times the prior average of {raw['Category mean']:,.2f} (overall average for a new category). "
        message += (
            f"The strongest factors pushing the model toward an alert were {leading}."
            if leading
            else "No individual factor increased the alert signal above the model baseline."
        )
        result.append(
            dict(base=base, end=base + float(v.sum()), factors=factors, message=message)
        )
    return result
