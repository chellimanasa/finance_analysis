import numpy as np, pandas as pd
from pathlib import Path


def generate(seed=42):
    rng = np.random.default_rng(seed)
    rows = []
    categories = [
        "Food",
        "Transport",
        "Shopping",
        "Entertainment",
        "Health",
        "Groceries",
    ]
    merchants = ["Tiffin House", "Metro", "Myntra", "PVR", "Apollo", "Fresh Mart"]
    for user in range(12):
        income = 22000 + user * 8500
        weights = rng.dirichlet([6, 5, 3, 2, 2, 5])
        scale = (
            income / 50000 * rng.uniform(0.65, 1.45, 6) * [185, 95, 1400, 480, 700, 850]
        )
        day = pd.Timestamp("2025-01-01")
        for i in range(210):
            day += pd.Timedelta(days=int(rng.poisson(1.9 - user * 0.09)))
            c = rng.choice(6, p=weights)
            amount = scale[c] * rng.lognormal(0, 0.32)
            scenario = "routine"
            if i >= 90 and rng.random() < 0.095:
                scenario = rng.choice(
                    ["category spike", "tiny charge", "repeat burst"],
                    p=[0.55, 0.2, 0.25],
                )
                if scenario == "repeat burst":
                    day = rows[-1]["date"]
                    for _ in range(3):
                        rows.append(dict(rows[-1], scenario=scenario, label=1))
                    continue
                amount *= rng.uniform(4, 9) if scenario == "category spike" else 0.045
            rows.append(
                dict(
                    user=user,
                    income=income,
                    date=day,
                    amount=round(amount, 2),
                    category=categories[c],
                    merchant=merchants[c],
                    payment=rng.choice(["UPI", "Card", "Cash"]),
                    location="Hyderabad",
                    label=int(scenario != "routine"),
                    scenario=scenario,
                )
            )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    df = generate()
    df.to_csv("datasets/synthetic.csv", index=False)
    demo = df[df.user == 5][
        ["date", "amount", "category", "merchant", "payment", "location"]
    ]
    demo.to_csv("datasets/demo.csv", index=False)
    demo.head(2).to_csv("datasets/template.csv", index=False)
