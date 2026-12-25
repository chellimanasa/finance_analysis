import pandas as pd, numpy as np
from collections import defaultdict, deque


def features(df):
    """Use only preceding events, including preceding rows on the same day."""
    totals = defaultdict(float)
    counts = defaultdict(int)
    recent = deque()
    rows = []
    overall = 0.0
    for i, r in enumerate(df.itertuples()):
        day = pd.Timestamp(r.date)
        while recent and (day - recent[0]).days >= 7:
            recent.popleft()
        c = r.category
        mean = overall / i if i else r.amount
        typical = totals[c] / counts[c] if counts[c] else mean
        rows.append(
            {
                "Amount": r.amount,
                "Weekday": day.weekday(),
                "Month sine": np.sin(day.month * np.pi / 6),
                "Month cosine": np.cos(day.month * np.pi / 6),
                "Prior 7-day count": len(recent),
                "Prior mean": mean,
                "Category mean": typical,
                "Category ratio": r.amount / typical,
                "Prior category share": counts[c] / max(i, 1),
                "Category": c,
            }
        )
        recent.append(day)
        totals[c] += r.amount
        counts[c] += 1
        overall += r.amount
    return pd.DataFrame(rows)


def encode(x, columns=None):
    a = pd.get_dummies(x, columns=["Category"], dtype=float, prefix_sep=" = ")
    if columns is not None:
        a = a.reindex(columns=columns, fill_value=0.0)
    return a.astype(float)


def summary(df):
    if df.empty:
        return {}
    d = pd.to_datetime(df.date)

    def periods(freq):
        return (
            df.groupby(d.dt.to_period(freq).astype(str)).amount.sum().round(2).to_dict()
        )

    cats = (
        df.groupby("category")
        .amount.agg(["mean", "median", "count", "sum", "std"])
        .fillna(0)
        .round(2)
    )
    return dict(
        mean=round(df.amount.mean(), 2),
        std=round(df.amount.std(ddof=0), 2),
        per_week=round(7 * len(df) / ((d.max() - d.min()).days + 1), 2),
        categories=cats.to_dict("index"),
        monthly=periods("M"),
        weekly=periods("W"),
        history=df.groupby([d.dt.strftime("%Y-%m"), "category"])
        .amount.sum()
        .unstack(fill_value=0)
        .round(2)
        .to_dict("index"),
    )
